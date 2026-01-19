#!/usr/bin/env python3
"""
按 submission 整合评论并按时间排序的脚本
读取 RC_2019-04_extracted.jsonl，按 link_id（submission）分组，每个 submission 下的评论按 created_utc 排序
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

def extract_submission_id(link_id):
    """
    从 link_id 中提取 submission id
    link_id 格式: t3_xxxxx，其中 xxxxx 是 submission id
    """
    if not link_id:
        return None
    if link_id.startswith('t3_'):
        return link_id[3:]  # 去掉 't3_' 前缀
    return link_id

def group_comments_by_submission(input_file, output_file):
    """
    按 submission 整合评论并按时间排序
    
    Args:
        input_file: 输入文件路径（JSONL格式，评论数据）
        output_file: 输出文件路径（JSONL格式，每个 submission 一行）
    """
    # 使用字典存储每个 submission 的评论列表
    submission_comments = defaultdict(list)
    
    processed_count = 0
    error_count = 0
    deleted_author_count = 0
    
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
                    
                    # 获取 link_id（submission id）
                    link_id = data.get('link_id')
                    if not link_id:
                        error_count += 1
                        continue
                    
                    # 提取 submission id
                    submission_id = extract_submission_id(link_id)
                    if not submission_id:
                        error_count += 1
                        continue
                    
                    # 跳过 [deleted] 用户的评论（可选，根据需求）
                    author = data.get('author')
                    if author is None or author == '[deleted]':
                        deleted_author_count += 1
                        # 可以选择跳过或保留，这里选择保留但标记
                        # continue
                    
                    # 添加到对应 submission 的列表
                    submission_comments[submission_id].append(data)
                    processed_count += 1
                    
                    # 每处理10000条记录显示进度
                    if processed_count % 10000 == 0:
                        print(f"已处理 {processed_count} 条评论，发现 {len(submission_comments)} 个 submission...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    continue
        
        print(f"\n读取完成，共 {processed_count} 条评论，{len(submission_comments)} 个 submission")
        print("正在按时间排序并写入文件...")
        
        # 对每个 submission 的评论按时间排序并写入文件
        with open(output_file, 'w', encoding='utf-8') as outfile:
            for sub_idx, (submission_id, comments) in enumerate(submission_comments.items(), 1):
                # 按 created_utc 排序（处理 None 值）
                comments_sorted = sorted(
                    comments,
                    key=lambda x: x.get('created_utc') if x.get('created_utc') is not None else 0
                )
                
                # 获取第一个评论的 subreddit 信息（所有评论应该属于同一个 subreddit）
                subreddit = comments_sorted[0].get('subreddit') if comments_sorted else None
                subreddit_id = comments_sorted[0].get('subreddit_id') if comments_sorted else None
                
                # 构建输出对象
                submission_data = {
                    'submission_id': submission_id,
                    'link_id': f't3_{submission_id}',  # 完整的 link_id
                    'subreddit': subreddit,
                    'subreddit_id': subreddit_id,
                    'comment_count': len(comments_sorted),
                    'comments': comments_sorted
                }
                
                # 写入文件（JSON Lines格式）
                outfile.write(json.dumps(submission_data, ensure_ascii=False) + '\n')
                
                # 每处理1000个 submission 显示进度
                if sub_idx % 1000 == 0:
                    print(f"已处理 {sub_idx}/{len(submission_comments)} 个 submission...", file=sys.stderr)
    
    except FileNotFoundError:
        print(f"错误: 找不到输入文件: {input_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print(f"\n处理完成!")
    print(f"成功处理: {processed_count} 条评论")
    print(f"Submission 数量: {len(submission_comments)}")
    print(f"删除用户评论数: {deleted_author_count}")
    if error_count > 0:
        print(f"错误记录: {error_count} 条")
    
    # 显示一些统计信息
    comment_counts = [len(comments) for comments in submission_comments.values()]
    if comment_counts:
        print(f"\n统计信息:")
        print(f"  每个 submission 的平均评论数: {sum(comment_counts) / len(comment_counts):.2f}")
        print(f"  最多评论数: {max(comment_counts)}")
        print(f"  最少评论数: {min(comment_counts)}")


if __name__ == '__main__':
    # 默认输入和输出文件
    default_input = 'outputs/RC_2019-04_extracted.jsonl'
    default_output = 'outputs/RC_2019-04_grouped_by_submission.jsonl'
    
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
    
    group_comments_by_submission(input_file, output_file)
