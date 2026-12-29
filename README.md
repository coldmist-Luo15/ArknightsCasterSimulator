# ArknightsCasterSimulator 0.2.3

《明日方舟》术师队逐帧模拟器。输入关卡、编队、站位和操作，按每秒 30 个逻辑帧推进，输出实际受理的按键、选靶、伤害、控制、费用、技力和终局。原有干员采用国服 Android V079，莫菲丝采用 V080。

## 首次安装

Windows x64 调轴面板支持帧数轴和条件轴，按 F5 批量模拟整局、统计通过数和首漏。每次开跑默认重抽战斗与地图种子。可导入独立 `.arkmap` 或原有请求 JSON。制图步骤见 [AI 提示词](prompts/生成调轴地图.md)。[已发布的面板版本](https://github.com/coldmist-Luo15/ArknightsCasterSimulator/releases/latest/download/arkskill-axis-panel.exe) · [面板用法与地图 JSON](docs/调轴面板.md)

**按 F6 打开[自动打图](docs/自动打图.md)**。可以只给关卡挑术师、按已有编队修轴，也可以把旧轴作为首版重新选人。开发中看实际受理帧和未守住的敌人。全守后可加一组补测保护原来的好局，定稿再用独立新局核查。模拟器结果仍需实机抽检。

本地便携包在 `dist/20261229-axis-solver/arkskill-axis-panel-portable.zip`。解压后可打开 `1-9-异客练习.json`，按 F6 选择「按当前编队修轴」。要从空队开始，选择「从内置图组队」并填写 `main_01-07`。线上发布版可能尚未包含这些更新。从源码运行 `python -m tools.build_axis_panel` 时默认输出到 `dist/`。

本轮另有 `dist/20261229-axis-solver/arkskill-caster-examples.zip`。解压后打开 `术师整局对照.html`，逐局对比 15 张已验收地图，或把 `操作轴` 中的请求导入面板，用 F5 复现同图的 `验收种子`。这批实例单独保存，自动起排不会读取它们。研究仓库里的报告位于 `runs/2026-12-29-axis-solver/README.md`。

使用 CLI 或接续开发时，解压源码包，在含 `arkengine/`、`mechanics/` 的目录运行。核心功能只需 Python 3.14 标准库，关卡和干员参数随包提供。在同一目录打开 Codex 可使用项目规则和三个 Skill。[下载离线接续包](https://github.com/coldmist-Luo15/ArknightsCasterSimulator/releases/latest/download/arkskill-handoff.zip)

```sh
python -m tools.run_caster_model --simulator-version
python -m tools.run_caster_model --loadout-options --output loadouts.json
python -m tools.run_caster_model --request skills/arknights-timeline/assets/0-4-request.json --output replay.json
python -m tools.diagnose_replay --replay replay.json --format markdown
```

[项目能力总览](docs/项目能力总览.md)列出了可计算的版本、关卡与干员机制。要检查一项改动救回和改坏了哪些局，见[整局实验](docs/打图实验.md)。完整仓库另附 `docs/打图优化研究/` 的方法对照与 `runs/2026-12-29-axis-solver/` 的逐图复验证据。离线计算不依赖这些研究档案。

## 功能

| 用途 | 入口与结果 |
| --- | --- |
| 读图、配队和站位 | `stage_brief.py` 读取地块、路线、波次和词条。`tools.predict_prior` 按技能用途、普攻与技能射程给出候选。 |
| 整局回放 | `tools.run_caster_model` 处理部署、撤退、开技、召唤物与装置。已接入的合约支持互斥检查、计分和词条生效。 |
| 失败诊断 | `tools.diagnose_replay` 汇总漏敌余血、首末命中、操作受阻、阵亡来源和逐人有效伤害，可输出 Markdown 或 JSON。 |
| [自动打图](docs/自动打图.md) | 按 F6 或运行 `tools.axis_solve`，按同组双种子比较选人、换位、接弹、开技和返场。可导入旧失败局、检查晚按、冻结后另取独立新局。 |
| [找下一手](docs/打图实验.md#只有一条原轴) | 在整局模拟窗口选择「找下一手」，或运行 `tools.axis_plan`。从代表局定位方向、部署费、技力窗口和可替代的站位，生成单手候选。勾选「同时验证」或用 `--evaluate` 比较同组整局。 |
| [同局对照与打图实验](docs/打图实验.md) | `tools.axis_compare` 核对原轴和候选的双种子，`tools.axis_experiment` 比较保护目标、实际效果、下一批与终局，`tools.axis_signal` 检查观察信号是否值得用来切换方案。 |
| 随机种子与剪枝 | `tools.eval_seeds` 支持地图与战斗种子、前缀快照、多进程和回放摘要校验。`tools.train_pruner` 支持回归、保护窗、独立影子核验与滚动训练。 |
| 排轴与输出 | `tools.run_caster_timing` 比较操作就绪帧与连续容错区间，`tools.optimize_timeline` 用配对种子精调。排轴 Skill 可导出人工表和费用尺文件。 |
| 模型训练与伤害核算 | `tools.extract_prior_dataset` 接受已核实站位或胜例，`tools.train_prior` 按地图留一验证。统一伤害基准可查 10 秒和 30 秒窗口。 |

## 用自己的请求

用随包示例作起点，将修改后的请求另存为 JSON。保留关卡 ID、版本、词条、编队、操作和种子，便于在另一台机器复现。

```sh
python skills/arknights-timeline/scripts/stage_brief.py main_00-04 --plan --output map.json
python -m tools.predict_prior --stage main_00-04 --model mechanics/prior_model.json --top-k 5 --output prior.json
python -m tools.eval_seeds --request skills/arknights-timeline/assets/0-4-request.json --seeds 4 --workers 2 --replay-digest --output batch.json
python -m tools.axis_plan --request examples/axis-plan-1-9.json --trials 4 --base 6139 --workers 3 --evaluate --output-dir first
```

查看 `stop`、`stage_victory_projected`、`combat_scope`、`combat_unresolved` 和 `applied_rules`，确认本次关卡与编队的实际支持范围。新增关卡可在维护端导出参数，运行端用 `ARKNIGHTS_STAGE_DATA` 指向相应文件。

[项目规则](AGENTS.md) · [技能与机制维护](docs/机制与版本.md) · [术师手札](mechanics/caster_playbook.md) · [攻略 Skill](skills/arknights-cc-solver/SKILL.md) · [排轴 Skill](skills/arknights-timeline/SKILL.md) · [站位 Skill](skills/arknights-placement-prior/SKILL.md)
