#!/usr/bin/env python3
"""
增强用户-submission评论数据，包含上下文评论
对于每个用户的每个submission，除了该用户的评论外，还包含：
1. 该用户评论的父评论（parent comment）
2. 回复该用户评论的其他评论

输入：
- RC_2019-04_grouped_by_user_submission.jsonl (按用户分组的评论)
- RC_2019-04_grouped_by_submission.jsonl (按submission分组的评论，用于查找上下文)
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

def extract_comment_id(parent_id):
    """
    从 parent_id 中提取 comment id
    parent_id 格式: t1_xxxxx (comment) 或 t3_xxxxx (submission)
    """
    if not parent_id:
        return None
    if parent_id.startswith('t1_'):
        return parent_id[3:]  # 去掉 't1_' 前缀
    return None  # t3_ 开头的是 submission，不是 comment

def build_comment_indexes(submissions_file):
    """
    从按submission分组的文件中构建评论索引
    返回: 
    - comment_index: {comment_id: comment_data} - 通过ID查找评论
    - submission_comments_dict: {link_id: [comments]} - 按submission分组的评论
    - parent_to_replies: {parent_id: [reply_comments]} - 通过parent_id查找回复
    """
    print("正在构建评论索引...")
    comment_index = {}
    submission_comments_dict = {}
    parent_to_replies = defaultdict(list)
    submission_count = 0
    total_comments = 0
    
    try:
        with open(submissions_file, 'r', encoding='utf-8') as infile:
            for line in infile:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    submission_data = json.loads(line)
                    link_id = submission_data.get('link_id')
                    comments = submission_data.get('comments', [])
                    
                    if not link_id or not comments:
                        continue
                    
                    # 存储该submission的所有评论
                    submission_comments_dict[link_id] = comments
                    
                    # 构建评论索引和parent到reply的映射
                    for comment in comments:
                        comment_id = comment.get('id')
                        if comment_id:
                            comment_index[comment_id] = comment
                            total_comments += 1
                        
                        # 构建parent到reply的映射
                        parent_id = comment.get('parent_id')
                        if parent_id:
                            parent_to_replies[parent_id].append(comment)
                    
                    submission_count += 1
                    
                    if submission_count % 1000 == 0:
                        print(f"  已处理 {submission_count} 个 submission，索引 {total_comments} 条评论...", file=sys.stderr)
                except json.JSONDecodeError:
                    continue
    
    except FileNotFoundError:
        print(f"错误: 找不到submission文件: {submissions_file}", file=sys.stderr)
        return None, None, None
    
    print(f"评论索引构建完成，共 {submission_count} 个 submission，{total_comments} 条评论")
    return comment_index, submission_comments_dict, parent_to_replies

def enrich_user_submission(user_data, comment_index, parent_to_replies):
    """
    增强单个用户的submission数据，添加上下文评论
    
    Args:
        user_data: 用户数据（包含submissions列表）
        comment_index: 评论索引字典
        parent_to_replies: parent_id到回复评论的映射
    """
    author = user_data.get('author')
    enriched_submissions = []
    
    for submission in user_data.get('submissions', []):
        user_comments = submission.get('comments', [])
        submission_id = submission.get('submission_id')
        link_id = submission.get('link_id')
        
        # 收集所有相关的评论ID（用于去重）
        related_comment_ids = set()
        
        # 1. 该用户的所有评论
        for comment in user_comments:
            comment_id = comment.get('id')
            if comment_id:
                related_comment_ids.add(comment_id)
        
        # 2. 找到该用户评论的父评论
        parent_comments = []
        for comment in user_comments:
            parent_id = comment.get('parent_id')
            if not parent_id:
                continue
            
            # 如果是回复submission（t3_开头），跳过
            if parent_id.startswith('t3_'):
                continue
            
            # 提取父评论ID
            parent_comment_id = extract_comment_id(parent_id)
            if parent_comment_id and parent_comment_id not in related_comment_ids:
                parent_comment = comment_index.get(parent_comment_id)
                if parent_comment:
                    parent_comments.append(parent_comment)
                    related_comment_ids.add(parent_comment_id)
        
        # 3. 找到回复该用户评论的其他评论（使用parent_to_replies索引）
        reply_comments = []
        user_comment_ids = {c.get('id') for c in user_comments if c.get('id')}
        
        # 对于该用户的每个评论，查找回复
        for user_comment in user_comments:
            comment_id = user_comment.get('id')
            if not comment_id:
                continue
            
            # 查找parent_id指向该评论的所有回复
            parent_id = f't1_{comment_id}'
            replies = parent_to_replies.get(parent_id, [])
            
            for reply in replies:
                reply_id = reply.get('id')
                # 确保回复属于同一个submission
                # 注意：如果该用户回复了自己的评论，这个回复已经在user_comments中，会被去重
                if (reply_id and 
                    reply_id not in related_comment_ids and
                    reply.get('link_id') == link_id):
                    reply_comments.append(reply)
                    related_comment_ids.add(reply_id)
        
        # 合并所有评论并按时间排序
        all_comments = user_comments + parent_comments + reply_comments
        all_comments_sorted = sorted(
            all_comments,
            key=lambda x: x.get('created_utc') if x.get('created_utc') is not None else 0
        )
        
        # 标记评论类型（优先级：user > parent > reply）
        user_comment_ids_set = {c.get('id') for c in user_comments if c.get('id')}
        parent_comment_ids_set = {c.get('id') for c in parent_comments if c.get('id')}
        reply_comment_ids_set = {c.get('id') for c in reply_comments if c.get('id')}
        
        for comment in all_comments_sorted:
            comment_id = comment.get('id')
            if comment_id in user_comment_ids_set:
                comment['comment_type'] = 'user'
            elif comment_id in parent_comment_ids_set:
                comment['comment_type'] = 'parent'
            elif comment_id in reply_comment_ids_set:
                comment['comment_type'] = 'reply'
            else:
                comment['comment_type'] = 'unknown'  # 不应该出现
        
        # 构建增强后的submission数据
        enriched_submission = {
            'submission_id': submission_id,
            'link_id': submission.get('link_id'),
            'subreddit': submission.get('subreddit'),
            'subreddit_id': submission.get('subreddit_id'),
            'user_comment_count': len(user_comments),
            'parent_comment_count': len(parent_comments),
            'reply_comment_count': len(reply_comments),
            'total_comment_count': len(all_comments_sorted),
            'comments': all_comments_sorted
        }
        
        enriched_submissions.append(enriched_submission)
    
    # 构建增强后的用户数据
    enriched_user_data = {
        'author': author,
        'submission_count': len(enriched_submissions),
        'total_user_comments': user_data.get('total_comments', 0),
        'submissions': enriched_submissions
    }
    
    return enriched_user_data

def enrich_comments(input_file, submissions_file, output_file):
    """
    增强用户-submission评论数据
    
    Args:
        input_file: 输入文件（按用户分组的评论数据）
        submissions_file: 按submission分组的评论数据文件（用于查找上下文）
        output_file: 输出文件
    """
    # 构建评论索引
    comment_index, submission_comments_dict, parent_to_replies = build_comment_indexes(submissions_file)
    if comment_index is None:
        sys.exit(1)
    
    print("\n正在处理用户数据并添加上下文...")
    
    processed_count = 0
    error_count = 0
    
    try:
        with open(input_file, 'r', encoding='utf-8') as infile, \
             open(output_file, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    user_data = json.loads(line)
                    
                    # 增强该用户的数据
                    enriched_data = enrich_user_submission(user_data, comment_index, parent_to_replies)
                    
                    # 写入输出文件
                    outfile.write(json.dumps(enriched_data, ensure_ascii=False) + '\n')
                    processed_count += 1
                    
                    if processed_count % 100 == 0:
                        print(f"已处理 {processed_count} 个用户...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    import traceback
                    traceback.print_exc()
                    continue
    
    except FileNotFoundError:
        print(f"错误: 找不到输入文件: {input_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print(f"\n处理完成!")
    print(f"成功处理: {processed_count} 个用户")
    if error_count > 0:
        print(f"错误记录: {error_count} 条")

if __name__ == '__main__':
    # 默认文件路径
    default_input = 'outputs/RC_2019-04_grouped_by_user_submission.jsonl'
    default_submissions = 'outputs/RC_2019-04_grouped_by_submission.jsonl'
    default_output = 'outputs/RC_2019-04_enriched_by_user_submission.jsonl'
    
    # 从命令行参数获取文件路径
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    else:
        input_file = default_input
    
    if len(sys.argv) >= 3:
        submissions_file = sys.argv[2]
    else:
        submissions_file = default_submissions
    
    if len(sys.argv) >= 4:
        output_file = sys.argv[3]
    else:
        output_file = default_output
    
    # 检查输入文件是否存在
    if not Path(input_file).exists():
        print(f"错误: 输入文件不存在: {input_file}", file=sys.stderr)
        print(f"用法: {sys.argv[0]} [用户分组文件] [submission分组文件] [输出文件]", file=sys.stderr)
        sys.exit(1)
    
    if not Path(submissions_file).exists():
        print(f"错误: submission文件不存在: {submissions_file}", file=sys.stderr)
        sys.exit(1)
    
    # 确保输出目录存在
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"输入文件: {input_file}")
    print(f"Submission文件: {submissions_file}")
    print(f"输出文件: {output_file}")
    print("开始处理...\n")
    
    enrich_comments(input_file, submissions_file, output_file)
