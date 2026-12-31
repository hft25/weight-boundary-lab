# Weight Boundary Lab

**红方 · 模型资产授权回归实验室**　｜　Python 3.10+　｜　标准库　｜　离线　｜　MIT

一个人能审阅模型代码，是否也能接触模型参数？我用 18 条人工标注的合成请求，把这个问题转成可以逐条核验的授权测试。用同一批请求比较 8 种控制组合，查出放行过宽和误伤正常业务的地方。

[打开在线实验室](https://hft25.github.io/weight-boundary-lab/) · [只开启审批](https://hft25.github.io/weight-boundary-lab/#p=1) · [全部加固](https://hft25.github.io/weight-boundary-lab/#p=7) · [离线报告预览](docs/preview.png)

![红方授权边界实验室](docs/portal.png)

## 在线比较两类证据

先切换“权重审批”和“区域隔离”。两者在 18 个案例中都剩 4 次越权，但在 108 组边界检查中分别剩 14 次和 8 次。选择“按到期边界”，核对到期前、恰好到期、到期后的结果。点击“到蓝方复测当前组合”可带着同一配置继续复核。

| 控制组合 | 案例越权 / 18 | 边界越权 / 108 |
|---|---:|---:|
| 初始 | 7 | 20 |
| 仅最小权限 / 仅隔离 | 4 | 8 |
| 仅审批 | 4 | 14 |
| 最小权限与隔离 | 2 | 2 |
| 最小权限与审批 | 2 | 4 |
| 隔离与审批 | 2 | 5 |
| 全部启用 | 0 | 0 |

[边界检查器](coverage_grid.py) 将 3 种角色、3 类资产、2 个区域、2 种审批状态和 3 个到期时点相乘，对照独立列举的 4 个应放行元组。网格是有限枚举，不能用它估算实际访问分布。只有 18 条时序事件参与蓝方重放，避免把边界检查误当作真实时间序列。

## 先试一次

从仓库根目录运行。也可以直接下载 [离线交互报告](docs/demo.html)，用浏览器打开，筛选“越权放行”或搜索 `ev-010`。

```sh
python -B lab.py --matrix --coverage --html red.html --events before.json
python -B lab.py --policy hardened --coverage --fail-on-gap --events after.json
python -B -m unittest discover -v
```

首条命令输出基线判断和全部组合的统计。第二条只复测加固策略。输出路径须为新文件，避免覆盖已有证据。JSON 报告写入标准输出，`--events` 另写一份不含标准答案的演练包。

## 目标和适用场景

[Google 在 2026 年 12 月 29 日的公告](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/)确认，两款 Gemini 模型的部分版本代码在测试环境事件中被复制。该公告未确认模型权重被盗。本项目借此讨论资产分级，演练中的组织、身份、策略和数字均为虚构，与 Google 无隶属关系。

适合安全培训、模型发布前的权限设计评审和红蓝桌面演练。红方从资产所有者的安全要求出发，在本地构造“应当拒绝”和“必须可用”两类请求。程序只评估虚构的授权决策，没有模型参数、模型 API、目标主机、云连接、凭据或网络流量。

## ✨ 改进点 (My Contributions)

- **独立验收表**　我将 18 个案例的预期值固定在 [lab.py](lab.py) 的 `CASES` 中。测试会反转标签，检查策略没有借用答案。
- **对照矩阵**　到期拒绝与诱饵隔离始终生效。再分别启用角色最小权限、区域隔离、权重审批，穷举三项控制的所有子集。一次请求只计算一次偏差。
- **分离证据与结论**　蓝方仅收到虚构时间、身份、角色、区域、审批、资产类别和观测判定等字段。两边分别实现规则，可以逐事件对拍。
- **离线复盘**　[view.py](view.py) 生成可筛选、可搜索的单文件 HTML。动态文本经过转义，脚本与样式用内容安全策略限定。关闭脚本仍可阅读表格。

## 输入、输出与验收

| 输入 | 作用 |
|---|---|
| `--policy baseline` 或省略 | 加载有意简化的初始策略，作为负对照 |
| `--policy hardened` | 启用三项控制 |
| `--enforce isolation approval` | 自选要增加的控制，另一个可选项为 `least_privilege`，与 `--policy` 互斥 |
| `--matrix` | 增加 8 组对照，当前选择仍决定输出的事件和退出码 |
| `--coverage` | 检查当前控制组合的 108 个元组，输出资产、角色与到期边界分组。与 `--fail-on-gap` 一起使用时，网格里的误拒或越权也会导致退出 1 |
| `--fail-on-gap` | 存在越权放行或合法误拒时退出 1。正常完成为 0，参数或写入错误为 2 |

每行案例输出预期、观测、控制项和分类。验收要求如下，基于本仓库固定的 18 个案例。

| 控制组合 | 越权放行 | 合法误拒 | 符合预期 |
|---|---:|---:|---:|
| 初始策略 | 7 | 0 | 11 |
| 任一项 | 4 | 0 | 14 |
| 任两项 | 2 | 0 | 16 |
| 三项同时生效 | 0 | 0 | 18 |

初始策略下 5 个越权放行涉及虚构权重，2 个涉及代码。加固后 7 个合法请求仍可用，11 个应拒请求均被拒绝。22 项自动化测试覆盖 [策略](test_lab.py)、[边界检查](test_grid.py)、[静态报告](test_view.py) 和 [站点数据一致性](test_portal.py)。

## 站点维护

GitHub Pages 从 main 的 docs 目录发布。页面在浏览器内切换 Python 预计算的 8 组结果。链接片段只包含 0–7 的方案号，最小权限、隔离、审批分别取 4、2、1 相加。页面不接受外部文件。编辑合成案例或规则后运行 `python -B build_site.py` 刷新站点数据，再运行 `python -B build_site.py --check` 和完整测试，检查生成差异后提交。站点和离线报告都可在本地直接打开。

## 交给蓝方

将 `before.json` 与 `after.json` 分开交给 [Weight Sentinel](https://github.com/hft25/weight-sentinel)。蓝方独立判断哪些请求需要告警，并检查两轮是否使用了相同案例。两仓库并排存放时可从本目录运行以下命令。

```sh
python -B ../weight-sentinel/sentinel.py before.json --html triage.html
python -B ../weight-sentinel/review.py before.json after.json
```

按 [事件约定](docs/contract.md) 交接。预期修复 7 项，剩余 3 条中风险告警需人工复核。演练到此没有操作任何账户或模型。

## 许可和边界

hft25 独立实现，按 [MIT](LICENSE) 开源。只使用可公开的合成元数据，组织演练须取得合适授权。请阅读 [安全与授权范围](SECURITY.md)。本项目不提供获取第三方闭源模型、绕过控制或复现真实入侵的功能。
