# 七术师 H5-1 排轴工作目录

先用[安装与复跑说明](../../docs/h5-1-replay.md)确认正式整局入口、V079 数据和固定胜例。本目录的 `inputs/` 保留原始操作、已展开的代表局和配对样本。`out/` 存放本设备的新试验结果，重复执行相同命令会补跑尚未写入的方案与种子对。

```powershell
./.venv/Scripts/python.exe workbench/h5-1-seven/run_policy.py --trials 64 --sample-seed 282658 hold-grant mature-windup
./.venv/Scripts/python.exe workbench/h5-1-seven/run_policy.py --seed-pair 1628992184 818739297 hold-grant central-guard
```

| 方案 | 改动位置 |
|---|---|
| `hold-grant` | `protected_bait.py`。保留首炮引炮和南炮麻痹接力 |
| `mature-windup` | `protected_delayed_eligibility.py`。用首炮走位安排艾雅法拉部署和撤退 |
| `central-guard` | `protected_central_guard.py`。中央炮已起手且未带麻痹时，莫斯提马开技触发真言补层 |
| `central-guard-aim` | 同时使用后两项条件 |

开发对照可以从靠近改动的关键帧分叉。试出新胜局时，脚本展开实发操作，并从 F0 通过正式入口复跑以核对所有事件。样本不会因单个干员被击倒而提前结束。估计改动的通关概率要换用未参与开发的抽样编号。

第三轮狼群以 F9031 为参考。莫斯提马提前退场时，拉普兰德可能少几格技力。排轴会保留已经就绪的原操作，否则等她在场、技能已亮且仍有可见敌人时补按一次。手动复刻时，按键未生效就看技能图标，亮起后补按。此版默认批次文件以 `compare-wolf-ready-` 开头，旧批次保留原结果。自己指定 `--output` 时，为改过的规则选一个新文件。

继续攻克时先看中央炮和南炮能否连续渡过。前一炮改变仇恨或延迟后，要核对下一炮的索敌、真言授层和各输出技能是否就绪。末段需要在 `marcille-63-request.json` 对应的战况中，为剩 2042 血的 A2 找到有效补刀窗口。

## 中盘狼群应变

沿七术师 22 分的应变轴，在 **F6642（3:41.40）** 看中央炮的位置。拉普兰德三技能已亮，炮机在画面中、仍靠近 **B 行**且还没走过**第 5/6 列分界**时，等到 **F6718（3:43.93）** 再开第二轮狼群。程序用炮机中心的零基坐标 `row < 1.65`、`col < 4.55` 判断。其余局面保留参考时点。第三轮从 F9031 起看技能是否亮。延后分支的两个胜例都在 **F9077** 亮技即开。

约 F7045 只有一只狼黏炮是预警。等狼实际换靶，再看炮机血量与抬炮。若炮机仍在真言场内、向 D9/E9 抬炮、尚未标红圈且没有麻痹可用于这次打断，就按已亮技的莫斯提马触发真言授层。F8400 前后先看两人是否仍在场，F9250 再看中央炮是否已清。

| 独立配对样本 | 原条件轴 | 延后第二轮 |
|---|---:|---:|
| F8400 真言和莫斯提马仍在场 | 33/96 | 51/96 |
| F8800 真言和莫斯提马仍在场 | 20/96 | 51/96 |
| F9250 前击破中央炮 | 9/96 | 24/96 |
| 至少 50 杀 | 40/96 | 51/96 |
| 整局 64/64 | 0/96 | 1/96 |

延后分支触发 52 局，31 局击破数提高，10 局降低，55 局持平。原条件轴已含首炮引炮、中央炮打断和第三轮狼群就绪重试。在已清中央炮的 24 局中，22 局仍先漏南路 A1。把第三轮再延到 F9120 的 40 对探索样本中，3 局各多击破一敌、3 局少击破，两组均 0 胜。逻各斯回 C6 的试验没有触发部署条件。整局通关率仍低于 5%。

[独立 96 对逐局数据](out/wolf-middle-291129.jsonl) · [24 对开发对照](out/wolf-middle-291116.jsonl) · [末段探索](out/wolf-south-291129.jsonl) · [F12022 胜例操作表](out/wolf-hold-example/操作轴.md) · [费用尺](out/wolf-hold-example/costbarruler.json)

```powershell
./.venv/Scripts/python.exe workbench/h5-1-seven/run_policy.py --trials 96 --sample-seed 291129 --workers 8 --output workbench/h5-1-seven/out/wolf-middle-291129.jsonl wolf-control wolf-hold-long
./.venv/Scripts/python.exe -m tools.run_caster_model --request workbench/h5-1-seven/out/wolf-hold-example/request.json --output h5-1-wolf-hold.json
```
