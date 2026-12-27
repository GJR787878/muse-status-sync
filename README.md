# Muse 状态同步（status-sync）

把多个 Muse 账号的工作状态和额度，自动同步到中央 3D 办公室。

每个 worker Muse 在接到任务、完工、失败时，通过 peer 消息向 hub Muse 上报一行固定格式的状态事件；hub 落库并更新 3D 办公室后端（状态灯红/绿、额度环）。每 3 分钟发一次心跳（v1.2），避免办公室误判停滞。

## 架构

```
┌─────────────┐   [STATUS] 事件行    ┌──────────────┐   set_status   ┌────────────────┐
│ worker Muse │ ───────────────────▶ │  hub Muse    │ ─────────────▶ │ 动态办公室后端  │
│ (skill 规则) │   peer 消息          │ (HUB.md 协议) │                │ 状态灯 + 额度环 │
└─────────────┘                      └──────────────┘                └────────────────┘
       ▲                                    │
       └────────────── 派活（hub 预标红）────┘
```

- **中央状态**在 hub 的动态办公室后端，hub 用 `set_status` 更新。
- **worker** 只负责上报事件，不直接写后端。
- **hub** 派活即预标红，收到事件落库，超时未回报标记 stale 并询问。

## 安装

每个 worker 账号：

1. 把本仓库的 `skill/` 目录复制到 `~/workspace/custom-skills/status-sync/`
   （即 `~/workspace/custom-skills/status-sync/SKILL.md`）。
2. 在该账号的 Muse 里确认 skill 可被发现（新会话生效）。
3. 按下面「配置」填好自己的 person key 和 hub 名称。
4. hub 账号额外阅读 `HUB.md`，按协议处理事件。

## 配置

每个 worker 在自己的记忆/配置里固定两个值：

| 配置 | 说明 | 示例 |
|---|---|---|
| `person` | 本人在办公室 CONFIG 里的 key，全局唯一 | `yier`、`h`、`lulu` |
| `hub` | hub Muse 的名字（peer 消息发给它） | `噜噜` |

person key 必须与办公室 CONFIG 里 `people[].id` 一致，hub 靠它落库。

## 协议

上报格式固定一行，便于 hub 解析：

```
[STATUS] person=<key> state=working|idle|error quota=<0-100|unknown> note=<简述> ts=<unix秒> seq=<递增序号>
```

- `state`：`working` 红灯 / `idle` 绿灯 / `error` 异常（hub 侧按约定显示）。
- `quota`：周额度**剩余**百分比 0–100，查不到写 `unknown`（hub 保留旧值）。
- `note`：一句话简述，不含空格或用下划线连接，避免解析歧义；不要包含敏感信息。

事件时机：

| 时机 | 上报 |
|---|---|
| 接到 hub 任务 | 立即 `working`，note 写任务简述 |
| 长任务进行中 | 每 3 分钟 `working` 心跳 |
| 完工 | `idle`，note 写完成内容 |
| 失败/卡住 | `error`，note 写卡点 |
| 额度明显变化 | 附带在下一次上报的 quota 里 |
| 无任务（idle） | 每 3 分钟 `idle` 心跳 |
| 重连/恢复/超时自检发现过期 | 立即补报当前状态 |

完整 worker 规则见 `skill/SKILL.md`，hub 规则见 `HUB.md`。

## 准确度设计

四重保障：

1. **事件驱动**：接活/完工/失败立即上报，状态变化延迟≈一条消息。
2. **心跳兜底**：每 3 分钟心跳（working/idle 一律），证明还活着。
3. **超时检测**：超过 2 个心跳间隔无上报标记 stale 并询问；seq 去重判序、ts 算新鲜度、hub 回 ACK、重连补报。
4. **hub 派活预标红**：hub 派活瞬间先标 working，即使 worker 上报延迟，办公室也不假绿。

已知局限：

- 靠 agent 自觉执行 skill 规则，没有系统级事件钩子，漏报只能靠超时检测发现。
- 额度只有周百分比（订阅查询工具提供），不是实时 token 数；`unknown` 时保留旧值。
- peer 消息本身有延迟，状态是「准实时」而非强一致。
- worker 账号离线/额度耗尽时无法上报，靠 hub 超时 stale 兜底。

## 文件清单

```
status-sync/
├── README.md          本文件
├── HUB.md             hub 侧协议
├── skill/
│   └── SKILL.md       worker 侧规则（复制到 ~/workspace/custom-skills/status-sync/）
└── scripts/
    ├── status_line.py 生成状态行
    └── parse_status.py 解析状态行（hub 侧用）
```

脚本无外部依赖，Python 3 即可：

```bash
python3 scripts/status_line.py --person yier --state working --quota 95 --note v12修复
# [STATUS] person=yier state=working quota=95 note=v12修复

echo '[STATUS] person=yier state=idle quota=unknown note=done' | python3 scripts/parse_status.py
# {"person": "yier", "state": "idle", "quota": null, "note": "done"}
```


## v1.1 变更（办公室停滞修复）

根因：旧版 idle 不发心跳，办公室时间戳长期不动被误判停滞；协议无 ts/seq，hub 无法去重判序与算新鲜度；无 ACK，worker 不知是否落库；心跳靠 agent 记忆无定时触发。

修复：心跳（v1.2 统一 3 分钟）、ts+seq、hub ACK 与 stale 判定（2 个间隔）、重连补报、办公室显示更新时间且轮询 ≤30 秒。


## v1.2 额度现查

每次上报 [STATUS] 前先运行 subscription-status status 查真实周额度剩余百分比填入 quota，心跳也带最新额度，不沿用旧值；查不到才写 unknown。
