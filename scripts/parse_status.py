#!/usr/bin/env python3
"""解析 [STATUS] 状态行 v1.1，输出 JSON。hub 侧用。无外部依赖。

兼容旧格式（无 ts/seq 时输出 null）。可选 --stale-after 分钟：
附带 age_sec 与 stale 布尔，方便 hub 超时自检。
"""
import argparse, json, re, sys, time

PATTERN=re.compile(r"\[STATUS\] person=(?P<person>\S+) state=(?P<state>working|idle|error) quota=(?P<quota>\d+|unknown) note=(?P<note>\S*)(?: ts=(?P<ts>\d+))?(?: seq=(?P<seq>\d+))?")

def parse(line, stale_after=None, now=None):
    m=PATTERN.search(line)
    if not m: return None
    quota=None if m.group("quota")=="unknown" else int(m.group("quota"))
    if quota is not None and not 0<=quota<=100: return None
    ts=int(m.group("ts")) if m.group("ts") else None
    r={"person":m.group("person"),"state":m.group("state"),"quota":quota,
       "note":m.group("note"),"ts":ts,
       "seq":int(m.group("seq")) if m.group("seq") else None}
    if ts is not None:
        r["age_sec"]=int((now or time.time())-ts)
        if stale_after is not None: r["stale"]=r["age_sec"]>stale_after*60
    return r

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("lines",nargs="*")
    ap.add_argument("--stale-after",type=float,default=None,help="分钟；超过判定 stale")
    a=ap.parse_args()
    lines=a.lines or sys.stdin.read().splitlines()
    ok=True
    for line in lines:
        if not line.strip(): continue
        r=parse(line,stale_after=a.stale_after)
        if r is None:
            print(json.dumps({"error":"unparsable","line":line},ensure_ascii=False)); ok=False
        else:
            print(json.dumps(r,ensure_ascii=False))
    sys.exit(0 if ok else 1)

if __name__=="__main__": main()
