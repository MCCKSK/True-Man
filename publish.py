# -*- coding: utf-8 -*-
r"""
打包整理脚本
1. 调用 pyinstaller 打包 main.py
2. 删除 build 文件夹和 main.spec
3. 从 temp/NONJ.config 第一行提取版本号
4. 把 temp 目录打包加密成 temp.dat，放进 dist/main
5. 重命名 exe 和文件夹，移动到桌面，删除 dist
成功则直接关闭黑窗；出错则暂停并显示原因。
"""

import os
import sys
import shutil
import struct
import subprocess
from pathlib import Path

PYINSTALLER = Path(r"C:\Users\123\AppData\Local\Programs\Python\Python315\Scripts\pyinstaller.exe")
DESKTOP = Path(r"C:\Users\123\Desktop")

PACK_KEY = b"TrueMan2024PackKey"
PACK_MAGIC = b"TM24"


def log(msg):
    print(msg, flush=True)


def pack_directory(src_dir: Path, out_file: Path) -> int:
    """把 src_dir 下所有文件加密打包成一个 out_file。返回文件数量。"""
    files = []
    for p in src_dir.rglob("*"):
        if p.is_file():
            files.append(p)

    file_entries = []
    for fp in sorted(files):
        rel = "temp/" + fp.relative_to(src_dir).as_posix()
        data = fp.read_bytes()
        key_stream = (PACK_KEY * ((len(data) // len(PACK_KEY)) + 1))[:len(data)]
        encrypted = bytes(a ^ b for a, b in zip(data, key_stream))
        rel_bytes = rel.encode("utf-8")
        file_entries.append((rel_bytes, encrypted))

    with open(out_file, "wb") as f:
        f.write(PACK_MAGIC)
        f.write(struct.pack("<I", len(file_entries)))
        for rel_bytes, encrypted in file_entries:
            f.write(struct.pack("<H", len(rel_bytes)))
            f.write(rel_bytes)
            f.write(struct.pack("<I", len(encrypted)))
            f.write(encrypted)

    return len(file_entries)


def main():
    base = Path(__file__).resolve().parent
    os.chdir(base)
    log("=" * 48)
    log("  开始打包并整理结果")
    log(f"  工作目录: {base}")
    log("=" * 48)

    log("[1/6] 执行 pyinstaller 打包 ...")
    if not PYINSTALLER.exists():
        log(f"[错误] 找不到 pyinstaller：{PYINSTALLER}")
        return 1
    if not (base / "main.py").exists():
        log(f"[错误] 找不到 {base / 'main.py'}")
        return 1
    if not (base / "icon.ico").exists():
        log("[警告] 当前目录没有 icon.ico，pyinstaller 可能会报错")

    cmd = [str(PYINSTALLER), "main.py", "-w", "-i", "icon.ico"]
    log(f"      {' '.join(cmd)}")
    try:
        ret = subprocess.run(cmd, cwd=str(base)).returncode
    except OSError as e:
        log(f"[错误] 调用 pyinstaller 失败：{e}")
        return 1

    if ret != 0:
        log(f"[错误] pyinstaller 打包失败，返回码 {ret}，已中止")
        return 1
    log("      打包完成")

    log("[2/6] 清理 build 文件夹和 main.spec ...")
    build_dir = base / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir)
        log("      已删除 build 文件夹")
    spec_file = base / "main.spec"
    if spec_file.exists():
        spec_file.unlink()
        log("      已删除 main.spec")

    log("[3/6] 读取版本号 ...")
    temp_src = base / "temp"
    config = temp_src / "NONJ.config"
    if not config.exists():
        log(f"[错误] 找不到 {config}")
        return 1
    try:
        with open(config, "r", encoding="utf-8-sig") as f:
            ver = f.readline().strip()
    except UnicodeDecodeError:
        with open(config, "r", encoding="gbk") as f:
            ver = f.readline().strip()
    if not ver:
        log(f"[错误] 无法从 {config} 读取版本号")
        return 1
    log(f"      版本号：{ver}")
    target_name = f"TrueMan-v{ver}"

    log("[4/6] 打包加密 temp 目录为 temp.dat ...")
    dist_dir = base / "dist"
    src_main = dist_dir / "main"
    if not src_main.exists():
        log(f"[错误] 找不到 {src_main}")
        return 1
    if not temp_src.exists():
        log(f"[错误] 找不到 {temp_src}")
        return 1

    temp_dat = src_main / "temp.dat"
    file_count = pack_directory(temp_src, temp_dat)
    dat_size_kb = temp_dat.stat().st_size // 1024
    log(f"      已打包 {file_count} 个文件 -> temp.dat ({dat_size_kb} KB)")

    temp_dst = src_main / "temp"
    if temp_dst.exists():
        shutil.rmtree(temp_dst)

    log(f"[5/6] 将 main.exe 重命名为 {target_name}.exe ...")
    exe_src = src_main / "main.exe"
    if not exe_src.exists():
        log(f"[错误] 找不到 {exe_src}")
        return 1
    exe_dst = src_main / f"{target_name}.exe"
    if exe_dst.exists():
        exe_dst.unlink()
    try:
        exe_src.rename(exe_dst)
    except OSError as e:
        log(f"[错误] 重命名 main.exe 失败：{e}")
        return 1
    log(f"      已重命名为 {exe_dst.name}")

    dst_main = dist_dir / target_name
    if dst_main.exists():
        shutil.rmtree(dst_main)
    src_main.rename(dst_main)
    log(f"      重命名 dist\\main -> {target_name}")

    log(f"[6/6] 移动到 {DESKTOP} 并清理 ...")
    dst_desktop = DESKTOP / target_name
    if dst_desktop.exists():
        shutil.rmtree(dst_desktop)
    shutil.move(str(dst_main), str(dst_desktop))
    log("      移动完成")

    if dist_dir.exists():
        shutil.rmtree(dist_dir)
        log("      已删除 dist 文件夹")

    log("")
    log("=" * 48)
    log("  全部完成！")
    log(f"  输出位置：{dst_desktop}")
    log(f"  可执行文件：{dst_desktop / (target_name + '.exe')}")
    log(f"  打包资源：{dst_desktop / 'temp.dat'}")
    log("=" * 48)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:
        print(f"\n[未捕获异常] {e}", file=sys.stderr)
        code = 1

    if code != 0:
        try:
            input("\n程序出错，按回车键退出...")
        except EOFError:
            pass
    sys.exit(code)