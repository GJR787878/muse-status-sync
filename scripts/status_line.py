#!/usr/bin/env python3
"""生成一行 [STATUS] 状态事件 v1.1。无外部依赖。

新增可选字段 ts=<unix秒> seq=<递增序号>，追加在 note 之后，
旧版 hub 正则仍可匹配前半段（向后兼容）。

用法:
  python3 status_line.py --person yier --state working --quota 95 --note v12修复
  python3 status_line.py --person yier --state idle --note 心跳 --seq-file ~/.status-sync-yier.seq
"""
import argparse, os, re, sys, time

def next_seq(path):
    try:
        n=int(open(path).read().strip() or 0)
    except Exception:
        n=0
    n+=1
    try:
        with open(path,"w") as f: f.write(str(n))
    except Exception:
        pass
    return n

def main():
    ap=argparse.ArgumentParser(description="生成 [STATUS] 状态行")
    ap.add_argument("--person",required=True)
    ap.add_argument("--state",required=True,choices=["working","idle","error"])
    ap.add_argument("--quota",default="unknown")
    ap.add_argument("--note",default="")
    ap.add_argument("--seq",type=int,default=None,help="显式序号；省略且给了 --seq-file 时自动递增")
    ap.add_argument("--seq-file",default=None,help="序号持久化文件，保证跨会话递增")
    ap.add_argument("--no-ts",action="store_true",help="不附带 ts（旧格式）")
    a=ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+",a.person): sys.exit("person 只能包含字母、数字、下划线、连字符")
    if a.quota!="unknown":
        try: q=int(a.quota)
        except ValueError: sys.exit("quota 必须是 0-100 整数或 unknown")
        if not 0<=q<=100: sys.exit("quota 必须是 0-100 整数或 unknown")
        a.quota=str(q)
    note=re.sub(r"\s+","_",a.note.strip()) or "-"
    line=f"[STATUS] person={a.person} state={a.state} quota={a.quota} note={note}"
    if not a.no_ts: line+=f" ts={int(time.time())}"
    seq=a.seq if a.seq is not None else (next_seq(os.path.expanduser(a.seq_file)) if a.seq_file else None)
    if seq is not None: line+=f" seq={seq}"
    print(line)

if __name__=="__main__": main()
