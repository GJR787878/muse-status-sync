#!/usr/bin/env python3
"""worker 自检：距上次上报是否到期该补报心跳。无外部依赖。

用法:
  python3 heartbeat_check.py --state-file ~/.status-sync-yier.json --state idle
状态文件 JSON: {"state":"idle","last_ts":<unix>,"seq":<n>}
输出 JSON: {"due":bool,"age_sec":n,"interval_sec":n}
间隔: working 600s(10分钟) / idle 1500s(25分钟) / error 600s。
退出码 0=到期该补报，1=未到期，2=无记录（应立即补报）。
"""
import argparse, json, os, sys, time
INTERVAL={"working":600,"idle":1500,"error":600}
ap=argparse.ArgumentParser()
ap.add_argument("--state-file",required=True)
ap.add_argument("--state",default=None,help="当前状态；省略用文件里的")
a=ap.parse_args()
try:
    d=json.load(open(os.path.expanduser(a.state_file)))
except Exception:
    print(json.dumps({"due":True,"reason":"no_record"})); sys.exit(2)
state=a.state or d.get("state","idle")
age=int(time.time()-float(d.get("last_ts",0)))
iv=INTERVAL.get(state,1500)
due=age>=iv
print(json.dumps({"due":due,"state":state,"age_sec":age,"interval_sec":iv}))
sys.exit(0 if due else 1)
