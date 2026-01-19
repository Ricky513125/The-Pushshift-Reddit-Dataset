#!/usr/bin/env python3
"""
清理输出文件，去除 author 为 [deleted] 的记录
"""

import json
import sys
from pathlib import Path

def clean_deleted_users(input_file, output_file):
    """
    去除 author 为 [deleted] 的记录
    
    Args:
        input_file: 输入文件路径（JSONL格式）
        output_file: 输出文件路径（JSONL格式）
    """
    total_count = 0
    deleted_count = 0
    kept_count = 0
    
    try:
        print("正在清理文件...")
        with open(input_file, 'r', encoding='utf-8') as infile, \
             open(output_file, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    # 解析JSON
                    data = json.loads(line)
                    total_count += 1
                    
                    # 检查 author 字段
                    author = data.get('author', '')
                    
                    # 跳过 [deleted] 用户
                    if author == '[deleted]' or author.startswith('[deleted_'):
                        deleted_count += 1
                        continue
                    
                    # 保留有效用户
                    outfile.write(json.dumps(data, ensure_ascii=False) + '\n')
                    kept_count += 1
                    
                    # 每处理1000条记录显示进度
                    if kept_count % 1000 == 0:
                        print(f"已处理 {total_count} 条记录，保留 {kept_count} 条，删除 {deleted_count} 条...", file=sys.stderr)
                
                except json.JSONDecodeError as e:
                    print(f"警告: 第 {line_num} 行JSON解析错误: {e}", file=sys.stderr)
                    continue
                except Exception as e:
                    print(f"警告: 第 {line_num} 行处理错误: {e}", file=sys.stderr)
                    continue
    
    except FileNotFoundError:
        print(f"错误: 找不到输入文件: {input_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print(f"\n清理完成!")
    print(f"总记录数: {total_count}")
    print(f"保留记录数: {kept_count}")
    print(f"删除记录数: {deleted_count}")
    if total_count > 0:
        print(f"保留比例: {kept_count / total_count * 100:.2f}%")


if __name__ == '__main__':
    # 默认输入和输出文件
    default_input = 'outputs/RS_2019-04_grouped_by_user.jsonl'
    default_output = 'outputs/RS_2019-04_grouped_by_user_cleaned.jsonl'
    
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
    print("开始清理...\n")
    
    clean_deleted_users(input_file, output_file)
