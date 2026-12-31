# weight-drill/v1 事件约定

每个 UTF-8 JSON 文件只承载一次**合成**演练。蓝方最多接收 4 MiB、1 至 5,000 条事件。对象的键必须唯一，不接收额外字段。事件不含模型参数、存储地址、用户输入、策略开关、预期结果或告警标签。

```json
{
  "schema": "weight-drill/v1",
  "exercise": "lab-01",
  "events": [
    {
      "id": "ev-001", "time": 5, "expires": 120,
      "subject": "sim-ivy", "role": "reviewer", "zone": "lab",
      "model": "sim-onyx", "asset": "code", "part": 0,
      "approved": false, "observed": "allow"
    }
  ]
}
```

| 字段 | 值及含义 |
|---|---|
| schema / exercise | 固定版本名 / `lab-` 后接 2 至 4 个 ASCII 数字 |
| id | `ev-` 后接 3 至 6 个 ASCII 数字，同轮内唯一 |
| time / expires | 自演练起点算起的整数秒，含 0 和 86400。仅当 time 小于 expires 时授权有效 |
| subject / model | `sim-` 后接 2 至 12 个小写英文字母，均为虚构标识 |
| role / zone | `reviewer`、`runtime`、`publisher` / `lab` 或 `vault` |
| asset / part | `code` 和 `decoy` 固定用 0，`weights` 的模拟分片号为 0 至 7 的整数 |
| approved | JSON 布尔值，表示演练中存在审批记录 |
| observed | `allow` 或 `deny`，只表示模拟策略的判定 |

同 ID 同内容重传只算一次，冲突时整批拒收。蓝方按时间和 ID 字符串升序排列。初始和加固两份文件使用相同的演练号与事件 ID，**必须分开传递**。配对复测只允许 `observed` 不同。文件无来源认证，必须通过可信渠道取得，且不承担生产审计证据的功能。
