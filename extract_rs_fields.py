#!/usr/bin/env python3
"""
从RS_2019-04文件中提取指定字段的脚本
提取字段: id, author, created_utc, subreddit, subreddit_id, selftext, title, num_comments, score, distinguished, edited, domain
"""

import json
import sys
from pathlib import Path

def extract_fields(input_file, output_file):
    """
    从输入文件中提取指定字段并写入输出文件
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径
    """
    # 需要提取的字段列表
    fields_to_extract = [
        'id',
        'author',
        'created_utc',
        'subreddit',
        'subreddit_id',
        'selftext',
        'title',
        'num_comments',
        'score',
        'distinguished',
        'edited',
        'domain'
    ]
    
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
                    # 解析JSON
                    data = json.loads(line)
                    
                    # 提取指定字段
                    extracted = {}
                    for field in fields_to_extract:
                        extracted[field] = data.get(field)
                    
                    # 写入输出文件（JSON Lines格式）
                    outfile.write(json.dumps(extracted, ensure_ascii=False) + '\n')
                    processed_count += 1
                    
                    # 每处理10000条记录显示进度
                    if processed_count % 10000 == 0:
                        print(f"已处理 {processed_count} 条记录...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    error_count += 1
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    continue
    
    except FileNotFoundError:
        print(f"错误: 找不到输入文件: {input_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    
    print(f"\n处理完成!")
    print(f"成功处理: {processed_count} 条记录")
    if error_count > 0:
        print(f"错误记录: {error_count} 条")


if __name__ == '__main__':
    # 默认输入和输出文件
    default_input = 'data/RS_2019-04'
    default_output = 'outputs/RS_2019-04_extracted.jsonl'
    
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
    
    extract_fields(input_file, output_file)
