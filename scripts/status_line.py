#!/usr/bin/env python3
"""生成一行 [STATUS] 状态事件。无外部依赖。

用法:
  python3 status_line.py --person yier --state working --quota 95 --note v12修复
  python3 status_line.py --person h --state idle --note done        # quota 省略 = unknown
"""
import argparse
import re
import sys


def main():
    ap = argparse.ArgumentParser(description="生成 [STATUS] 状态行")
    ap.add_argument("--person", required=True, help="办公室 CONFIG 里的 person key")
    ap.add_argument("--state", required=True, choices=["working", "idle", "error"])
    ap.add_argument("--quota", default="unknown", help="周额度剩余百分比 0-100，或 unknown")
    ap.add_argument("--note", default="", help="一句话简述（空格会被替换为下划线）")
    args = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.person):
        sys.exit("person 只能包含字母、数字、下划线、连字符")
    if args.quota != "unknown":
        try:
            q = int(args.quota)
        except ValueError:
            sys.exit("quota 必须是 0-100 整数或 unknown")
        if not 0 <= q <= 100:
            sys.exit("quota 必须是 0-100 整数或 unknown")
        args.quota = str(q)
    note = re.sub(r"\s+", "_", args.note.strip())
    print(f"[STATUS] person={args.person} state={args.state} quota={args.quota} note={note}")


if __name__ == "__main__":
    main()
