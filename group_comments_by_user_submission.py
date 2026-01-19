#!/usr/bin/env python3
"""
按用户和 submission 整合评论的脚本
第一级：用户（author）
第二级：submission（该用户参与的所有 submission）
第三级：该用户在该 submission 下的所有评论（按时间排序）

读取 RC_2019-04_extracted.jsonl，按 author -> submission -> comments 三级结构组织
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

def group_comments_by_user_submission(input_file, output_file):
    """
    按用户和 submission 整合评论
    
    数据结构：
    - 第一级：用户（author）
    - 第二级：submission（该用户参与的所有 submission）
    - 第三级：该用户在该 submission 下的所有评论（按时间排序）
    
    Args:
        input_file: 输入文件路径（JSONL格式，评论数据）
        output_file: 输出文件路径（JSONL格式，每个用户一行）
    """
    # 使用嵌套字典存储：user -> submission -> comments
    # user_submissions[author][submission_id] = [comments]
    user_submissions = defaultdict(lambda: defaultdict(list))
    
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
                    
                    # 获取作者（跳过 [deleted] 用户）
                    author = data.get('author')
                    if author is None or author == '[deleted]':
                        deleted_author_count += 1
                        continue
                    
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
                    
                    # 添加到对应用户和 submission 的列表
                    user_submissions[author][submission_id].append(data)
                    processed_count += 1
                    
                    # 每处理10000条记录显示进度
                    if processed_count % 10000 == 0:
                        print(f"已处理 {processed_count} 条评论，发现 {len(user_submissions)} 个用户...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    continue
        
        print(f"\n读取完成，共 {processed_count} 条评论，{len(user_submissions)} 个用户")
        print("正在按时间排序并写入文件...")
        
        # 对每个用户的数据进行整理并写入文件
        with open(output_file, 'w', encoding='utf-8') as outfile:
            for user_idx, (author, submissions_dict) in enumerate(user_submissions.items(), 1):
                # 整理该用户的所有 submission
                submissions_list = []
                
                for submission_id, comments in submissions_dict.items():
                    # 按 created_utc 排序（处理 None 值）
                    comments_sorted = sorted(
                        comments,
                        key=lambda x: x.get('created_utc') if x.get('created_utc') is not None else 0
                    )
                    
                    # 获取第一个评论的 subreddit 信息（所有评论应该属于同一个 subreddit）
                    subreddit = comments_sorted[0].get('subreddit') if comments_sorted else None
                    subreddit_id = comments_sorted[0].get('subreddit_id') if comments_sorted else None
                    
                    # 构建 submission 对象
                    submission_data = {
                        'submission_id': submission_id,
                        'link_id': f't3_{submission_id}',  # 完整的 link_id
                        'subreddit': subreddit,
                        'subreddit_id': subreddit_id,
                        'comment_count': len(comments_sorted),
                        'comments': comments_sorted
                    }
                    
                    submissions_list.append(submission_data)
                
                # 按最早评论时间对 submission 进行排序
                submissions_list.sort(
                    key=lambda x: min(
                        (c.get('created_utc') if c.get('created_utc') is not None else float('inf'))
                        for c in x['comments']
                    ) if x['comments'] else float('inf')
                )
                
                # 构建用户对象
                user_data = {
                    'author': author,
                    'submission_count': len(submissions_list),
                    'total_comments': sum(len(s['comments']) for s in submissions_list),
                    'submissions': submissions_list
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
    print(f"成功处理: {processed_count} 条评论")
    print(f"用户数量: {len(user_submissions)}")
    print(f"删除用户评论数: {deleted_author_count}")
    if error_count > 0:
        print(f"错误记录: {error_count} 条")
    
    # 显示一些统计信息
    user_submission_counts = [len(subs) for subs in user_submissions.values()]
    user_comment_counts = [sum(len(comments) for comments in subs.values()) for subs in user_submissions.values()]
    
    if user_submission_counts:
        print(f"\n统计信息:")
        print(f"  每个用户平均参与的 submission 数: {sum(user_submission_counts) / len(user_submission_counts):.2f}")
        print(f"  每个用户平均评论数: {sum(user_comment_counts) / len(user_comment_counts):.2f}")
        print(f"  最多参与的 submission 数: {max(user_submission_counts)}")
        print(f"  最多评论数: {max(user_comment_counts) if user_comment_counts else 0}")


if __name__ == '__main__':
    # 默认输入和输出文件
    default_input = 'outputs/RC_2019-04_extracted.jsonl'
    default_output = 'outputs/RC_2019-04_grouped_by_user_submission.jsonl'
    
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
    
    group_comments_by_user_submission(input_file, output_file)
