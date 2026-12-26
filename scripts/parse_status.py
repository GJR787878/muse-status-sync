#!/usr/bin/env python3
"""解析 [STATUS] 状态行，输出 JSON。无外部依赖。hub 侧用。

用法:
  echo '[STATUS] person=yier state=working quota=95 note=v12修复' | python3 parse_status.py
  python3 parse_status.py '[STATUS] person=h state=idle quota=unknown note=done'

quota=unknown 时输出 null（hub 保留旧值）。解析失败退出码 1。
"""
import json
import re
import sys

PATTERN = re.compile(
    r"\[STATUS\] person=(?P<person>\S+) state=(?P<state>working|idle|error) "
    r"quota=(?P<quota>\d+|unknown) note=(?P<note>\S*)"
)


def parse(line):
    m = PATTERN.search(line)
    if not m:
        return None
    quota = None if m.group("quota") == "unknown" else int(m.group("quota"))
    if quota is not None and not 0 <= quota <= 100:
        return None
    return {
        "person": m.group("person"),
        "state": m.group("state"),
        "quota": quota,
        "note": m.group("note"),
    }


def main():
    lines = sys.argv[1:] or sys.stdin.read().splitlines()
    ok = True
    for line in lines:
        if not line.strip():
            continue
        result = parse(line)
        if result is None:
            print(json.dumps({"error": "unparsable", "line": line}, ensure_ascii=False))
            ok = False
        else:
            print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
