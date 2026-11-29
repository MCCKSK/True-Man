import os
import re

MAIN_FILE = "main.py"
OUT_FILE = "片段.txt"

def read_lines():
    with open(MAIN_FILE, "r", encoding="utf-8") as f:
        return f.readlines()

def list_functions(lines):
    funcs = []
    for i, ln in enumerate(lines):
        m = re.match(r"^\s*(def |class )(\w+)", ln)
        if m:
            funcs.append((i, m.group(2)))
    return funcs

def func_block_range(lines, start_idx):
    end = start_idx + 1
    while end < len(lines):
        if re.match(r"^\s*(def |class )", lines[end]) and end > start_idx:
            break
        end += 1
    return start_idx, end

def merge(blocks):
    if not blocks:
        return []
    blocks.sort()
    out = []
    for s, e in blocks:
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out

def find_blocks_by_keywords(lines, keywords):
    hit = []
    for i, ln in enumerate(lines):
        for kw in keywords:
            if kw and kw in ln:
                hit.append(i)
                break
    return merge([func_block_range(lines, i) for i in hit])

def collect_called_functions(lines, blocks, max_depth=2):
    funcs = list_functions(lines)
    name_to_start = {name: start for start, name in funcs}
    seen = set()
    current = list(blocks)
    for _ in range(max_depth):
        new_blocks = []
        for s, e in current:
            body = "".join(lines[s:e])
            for name, start in name_to_start.items():
                if name in seen:
                    continue
                if re.search(r"\b" + re.escape(name) + r"\s*\(", body):
                    seen.add(name)
                    new_blocks.append(func_block_range(lines, start))
        if not new_blocks:
            break
        current = merge(new_blocks)
        blocks = merge(blocks + new_blocks)
    return blocks

def main():
    if not os.path.exists(MAIN_FILE):
        print("找不到 main.py，请确认 cut.py 和 main.py 在同一个文件夹。")
        input("按回车退出...")
        return
    lines = read_lines()
    print("=" * 50)
    print("代码片段截取工具（支持多个关键词）")
    print("=" * 50)
    print("输入关键词，多个词用空格隔开，任意一个命中就截取。")
    print("例如：语音 speak 音量")
    print("直接回车，会列出所有函数名。")
    print("=" * 50)
    raw = input("请输入：").strip()

    if raw == "":
        funcs = list_functions(lines)
        for i, (ln, name) in enumerate(funcs):
            print(f"{i + 1}. 第 {ln + 1} 行  {name}")
        try:
            idx = int(input("输入序号截取对应函数：").strip()) - 1
            if 0 <= idx < len(funcs):
                blocks = [func_block_range(lines, funcs[idx][0])]
            else:
                blocks = []
        except Exception:
            blocks = []
    else:
        keywords = [x for x in raw.split() if x]
        blocks = find_blocks_by_keywords(lines, keywords)

    if not blocks:
        print("没有找到相关内容。换几个词再试，或者直接回车看函数列表。")
        input("按回车退出...")
        return

    blocks = collect_called_functions(lines, blocks, max_depth=2)

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for s, e in blocks:
            f.write(f"# 第 {s + 1} 行 到 第 {e} 行\n")
            f.write("".join(lines[s:e]))
            f.write("\n\n")
    print(f"已生成 {OUT_FILE}，共截取 {len(blocks)} 段代码。")
    print("请上传这个文件，不要上传 main.py。")
    input("按回车退出...")

if __name__ == "__main__":
    main()