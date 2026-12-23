import os
import sys
from collections import defaultdict


REPLACEMENTS = {
    '（': '(',
    '）': ')',
    '；': ';',
    '：': ':',
    '。': '.',
    '，': ',',
    '？': '?',
    '【': '[',
    '】': ']',
    '！': '!',
}

TEXT_EXTENSIONS = {
    '.txt', '.md', '.cpp', '.h', '.c', '.py', '.java', '.js',
    '.html', '.css', '.json', '.xml', '.yaml', '.yml', '.sh', '.go',
    '.rb', '.php', '.swift', '.kt', '.vue', '.ts', '.jsx', '.tsx',
    '.rs', '.toml', '.cc', '.hpp',
}

SKIP_DIRS = {
    'build', 'target', 'dist', '.git', '.vscode', '__pycache__', 'node_modules',
    '.idea', '.vs', '.DS_Store', 'coverage',
}


def replace_chinese_punctuation(file_path, total_char_counts):
    """
    替换文件中的中文标点为英文半角标点，并统计字符修改数量。
    返回修改数量和处理状态消息。
    """
    file_modified_count = 0
    status_message = ""

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        new_content = original_content

        for chinese_char, english_char in REPLACEMENTS.items():
            count_before = new_content.count(chinese_char)
            if count_before > 0:
                new_content = new_content.replace(chinese_char, english_char)
                total_char_counts[chinese_char] += count_before
                file_modified_count += count_before

        if file_modified_count > 0:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            status_message = f"Successfully replaced {file_modified_count} chars"
        else:
            status_message = "No replacements needed"

    except UnicodeDecodeError:
        status_message = "skip (not UTF-8 decode or binary file)"
    except Exception as e:
        status_message = f"failure (ERROR: {e})"

    return file_modified_count, status_message


def generate_tree_structure(root_dir, modified_files_info):
    """根据修改文件信息生成一个标准的树形结构字典。"""
    tree = {}

    for file_path, info in modified_files_info.items():
        relative_path = os.path.relpath(file_path, root_dir)
        parts = relative_path.split(os.sep)

        current_level = tree
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                current_level[part] = info
            else:
                if part not in current_level:
                    current_level[part] = {}
                current_level = current_level[part]
    return tree


def print_tree(tree, indent="", is_last=True, file_prefix='📄', dir_prefix='📁'):
    """递归打印树形结构。"""
    keys = sorted(tree.keys())
    for i, key in enumerate(keys):
        is_current_last = (i == len(keys) - 1)
        branch_symbol = "└── " if is_current_last else "├── "

        value = tree[key]
        if isinstance(value, dict):
            print(f"{indent}{branch_symbol}{dir_prefix} {key}/")
            next_indent = indent + ("    " if is_current_last else "│   ")
            print_tree(value, next_indent, False, file_prefix, dir_prefix)
        else:
            modified_count, status_message = value
            if modified_count > 0:
                print(f"{indent}{branch_symbol}📝 {key}: {status_message} (tot {modified_count} chars)")
            else:
                print(f"{indent}{branch_symbol}📄 {key}: {status_message}")


def collect_target_files(targets, script_abs_path):
    """收集需要处理的文本文件路径; 支持传入指定文件或目录, 不传时默认遍历当前目录。"""
    result = []
    scan_roots = targets if targets else ['.']

    for target in scan_roots:
        if not os.path.exists(target):
            continue
        if os.path.isfile(target):
            abs_p = os.path.abspath(target)
            if abs_p == script_abs_path:
                continue
            _, ext = os.path.splitext(target)
            if ext.lower() in TEXT_EXTENSIONS:
                result.append(target)
        elif os.path.isdir(target):
            for root, dirs, files in os.walk(target):
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in SKIP_DIRS]
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    if os.path.abspath(file_path) == script_abs_path:
                        continue
                    _, ext = os.path.splitext(file_name)
                    if ext.lower() in TEXT_EXTENSIONS:
                        result.append(file_path)
    return result


def main():
    script_abs_path = os.path.abspath(__file__)
    current_root_dir = os.getcwd()
    targets = sys.argv[1:]

    relevant_files_info = {}
    total_char_replacement_summary = defaultdict(int)

    print("⭕️ start ⭕️")
    print(" " * 20)

    for file_path in collect_target_files(targets, script_abs_path):
        modified_count, status = replace_chinese_punctuation(file_path, total_char_replacement_summary)
        if modified_count > 0 or "skip (not UTF-8 decode or binary file)" in status:
            relevant_files_info[file_path] = (modified_count, status)

    print("✅️ details ✅️")

    if not relevant_files_info:
        print("Not Found Files Replaceable")
    else:
        tree_structure = generate_tree_structure(current_root_dir, relevant_files_info)
        print_tree(tree_structure)

    print(" " * 20)
    print("--- Tot Counts ---")

    if total_char_replacement_summary:
        ordered_chars = ['（', '）', '；', '：', '。', '，', '？', '【', '】', '！']
        for char in ordered_chars:
            if char in total_char_replacement_summary:
                count = total_char_replacement_summary[char]
                print(f"'{char}' -> '{REPLACEMENTS[char]}' tot {count} chars")
    else:
        print("No CN chars to be replaced")

    print(" " * 20)
    print("⭕️ finish ⭕️")


if __name__ == "__main__":
    main()
