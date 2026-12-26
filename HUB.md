# Hub 侧协议

hub 是中央状态的唯一写入者：动态办公室后端在 hub 侧，hub 用 `set_status` 更新状态灯和额度环。worker 只上报事件行。

## 事件格式

```
[STATUS] person=<key> state=working|idle|error quota=<0-100|unknown> note=<简述>
```

解析可用 `scripts/parse_status.py`，或等价正则：
`\[STATUS\] person=(\S+) state=(working|idle|error) quota=(\d+|unknown) note=(\S*)`

## 处理规则

1. **派活预标红**：向 worker 派任务的瞬间，先把该 person 标为 `working`（note 写任务简述），不等 worker 上报。避免上报延迟造成假绿。
2. **收到 STATUS 事件即落库**：按 person 更新 state；`quota` 为数字时更新额度，`unknown` 时保留旧值；note 存为最近动态。
3. **完工标绿**：收到 `idle` 标绿灯；收到 `error` 按约定显示异常并跟进卡点。
4. **心跳与超时**：`working` 状态下预期每 15 分钟有心跳；**30 分钟无心跳**标记 `stale`（状态未知），并向该 worker 发消息询问当前状态。收到回复后按事件落库、解除 stale。
5. **额度只在上报时更新**：不主动轮询 worker 额度；额度环显示的是最近一次上报值，note/时间戳标明新鲜度。
6. **person key 校验**：事件里的 person 必须在办公室 CONFIG 的 people 列表里；未知 key 记录日志并向发送方确认配置，不落库到错误的人。

## 状态机

```
        派活(预标红) / working 事件
  idle ─────────────────────────────▶ working
   ▲                                    │  │
   │ idle 事件                          │  │ error 事件
   │                                    ▼  ▼
   └────────────── idle 事件 ──────── error
                                        │
  working ──30min 无心跳──▶ stale ──询问回复──▶ working/idle/error
```

## 准确度保障（四重）

1. 事件驱动：接活/完工/失败立即上报。
2. 心跳兜底：长任务 15 分钟心跳。
3. 超时检测：30 分钟无心跳 stale + 询问。
4. 派活预标红：hub 派活瞬间标红，不依赖 worker 上报速度。

## 已知局限

- 靠 agent 自觉执行 skill，无系统事件钩子；漏报靠超时发现。
- 额度只有周百分比，非实时 token；unknown 时显示旧值。
- peer 消息有延迟，准实时而非强一致。
- worker 离线/额度耗尽无法上报，靠 stale 兜底。
