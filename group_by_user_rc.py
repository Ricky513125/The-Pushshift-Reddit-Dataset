#!/usr/bin/env python3
"""
按用户整合提交并按时间排序的脚本
读取 RS_2019-04_extracted.jsonl，按 author 分组，每个用户的提交按 created_utc 排序
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

def group_by_user(input_file, output_file):
    """
    按用户整合提交并按时间排序
    
    Args:
        input_file: 输入文件路径（JSONL格式）
        output_file: 输出文件路径（JSONL格式，每个用户一行）
    """
    # 使用字典存储每个用户的提交列表
    user_submissions = defaultdict(list)
    
    processed_count = 0
    error_count = 0
    deleted_count = 0  # 用于统计删除的用户数
    
    try:
        print("正在读取文件并分组...")
        with open(input_file, 'r', encoding='utf-8') as infile:
            for line_num, line in enumerate(infile, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    # 解析JSON
                    data = json.loads(line)
                    
                    # 获取作者（处理 [deleted] 和 null 的情况）
                    author = data.get('author')
                    if author is None or author == '[deleted]':
                        # 对于删除的用户，使用特殊标识（基于ID确保唯一性）
                        # post_id = data.get('id', 'unknown')
                        # author = f"[deleted_{post_id}]"
                        continue
                    
                    # 添加到对应用户的列表
                    user_submissions[author].append(data)
                    processed_count += 1
                    
                    # 每处理10000条记录显示进度
                    if processed_count % 10000 == 0:
                        print(f"已处理 {processed_count} 条记录，发现 {len(user_submissions)} 个用户...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    continue
        
        print(f"\n读取完成，共 {processed_count} 条记录，{len(user_submissions)} 个用户")
        print("正在按时间排序并写入文件...")
        
        # 对每个用户的提交按时间排序并写入文件
        with open(output_file, 'w', encoding='utf-8') as outfile:
            for user_idx, (author, submissions) in enumerate(user_submissions.items(), 1):
                # 跳过 [deleted] 用户
                if author.startswith('[deleted_'):
                    deleted_count += 1
                    continue
                
                # 按 created_utc 排序（处理 None 值）
                submissions_sorted = sorted(
                    submissions,
                    key=lambda x: x.get('created_utc') if x.get('created_utc') is not None else 0
                )
                
                # 构建输出对象
                user_data = {
                    'author': author,
                    'submission_count': len(submissions_sorted),
                    'submissions': submissions_sorted
                }
                
                # 写入文件（JSON Lines格式）
                outfile.write(json.dumps(user_data, ensure_ascii=False) + '\n')
                
                # 每处理1000个用户显示进度
                if user_idx % 1000 == 0:
                    print(f"已处理 {user_idx}/{len(user_submissions)} 个用户...", file=sys.stderr)
    
    except FileNotFoundError:
        print(f"错误: 找不到输入文件: {input_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print(f"\n处理完成!")
    print(f"成功处理: {processed_count} 条记录")
    print(f"总用户数: {len(user_submissions)}")
    print(f"有效用户数: {len(user_submissions) - deleted_count}")
    print(f"已删除用户数: {deleted_count}")
    if error_count > 0:
        print(f"错误记录: {error_count} 条")
    
    # 显示一些统计信息
    submission_counts = [len(subs) for subs in user_submissions.values()]
    if submission_counts:
        print(f"\n统计信息:")
        print(f"  每个用户的平均提交数: {sum(submission_counts) / len(submission_counts):.2f}")
        print(f"  最多提交数: {max(submission_counts)}")
        print(f"  最少提交数: {min(submission_counts)}")


if __name__ == '__main__':
    # 默认输入和输出文件
    default_input = 'outputs/RC_2019-04_extracted.jsonl'
    default_output = 'outputs/RC_2019-04_grouped_by_user.jsonl'
    
    # 从命令行参数获取文件路径
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    else:
        input_file = default_input
    
    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
    else:
        output_file = default_output
    
    # 检查输入文件是否存在
    if not Path(input_file).exists():
        print(f"错误: 输入文件不存在: {input_file}", file=sys.stderr)
        print(f"用法: {sys.argv[0]} [输入文件] [输出文件]", file=sys.stderr)
        sys.exit(1)
    
    # 确保输出目录存在
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"输入文件: {input_file}")
    print(f"输出文件: {output_file}")
    print("开始处理...\n")
    
    group_by_user(input_file, output_file)
