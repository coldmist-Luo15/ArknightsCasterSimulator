# ArknightsCasterSimulator 0.2.3

《明日方舟》术师队逐帧模拟器。输入关卡、编队、站位和操作，按每秒 30 个逻辑帧推进，输出实际受理的按键、选靶、伤害、控制、费用、技力和终局。原有干员采用国服 Android V079，莫菲丝采用 V080。

## 首次安装

Windows x64 用户下载单文件面板即可逐帧调轴。可批量导入关卡 JSON、用关卡库切图、增删干员和修改技能模组。选中一帧即可查看地图、费用和可执行操作，编辑结果可直接保存。[下载调轴面板](https://github.com/coldmist-Luo15/ArknightsCasterSimulator/releases/latest/download/arkskill-axis-panel.exe) · [面板用法与地图 JSON](docs/调轴面板.md)

使用 CLI 或接续开发时，解压源码包，在含 `arkengine/`、`mechanics/` 的目录运行。核心功能只需 Python 3.14 标准库，关卡和干员参数随包提供。在同一目录打开 Codex 可使用项目规则和三个 Skill。[下载离线接续包](https://github.com/coldmist-Luo15/ArknightsCasterSimulator/releases/latest/download/arkskill-handoff.zip)

```sh
python -m tools.run_caster_model --simulator-version
python -m tools.run_caster_model --loadout-options --output loadouts.json
python -m tools.run_caster_model --request skills/arknights-timeline/assets/0-4-request.json --output replay.json
python -m tools.diagnose_replay --replay replay.json --format markdown
```

## 功能

| 用途 | 入口与结果 |
| --- | --- |
| 读图、配队和站位 | `stage_brief.py` 读取地块、路线、波次和词条。`tools.predict_prior` 按技能用途、普攻与技能射程给出候选。 |
| 整局回放 | `tools.run_caster_model` 处理部署、撤退、开技、召唤物与装置。已接入的合约支持互斥检查、计分和词条生效。 |
| 失败诊断 | `tools.diagnose_replay` 汇总漏敌余血、首末命中、操作受阻、阵亡来源和逐人有效伤害，可输出 Markdown 或 JSON。 |
| 随机种子与剪枝 | `tools.eval_seeds` 支持地图与战斗种子、前缀快照、多进程和回放摘要校验。`tools.train_pruner` 支持回归、保护窗、独立影子核验与滚动训练。 |
| 排轴与输出 | `tools.run_caster_timing` 比较操作就绪帧与连续容错区间，`tools.optimize_timeline` 用配对种子精调。排轴 Skill 可导出人工表和费用尺文件。 |
| 模型训练与伤害核算 | `tools.extract_prior_dataset` 接受已核实站位或胜例，`tools.train_prior` 按地图留一验证。统一伤害基准可查 10 秒和 30 秒窗口。 |

## 用自己的请求

用随包示例作起点，将修改后的请求另存为 JSON。保留关卡 ID、版本、词条、编队、操作和种子，便于在另一台机器复现。

```sh
python skills/arknights-timeline/scripts/stage_brief.py main_00-04 --plan --output map.json
python -m tools.predict_prior --stage main_00-04 --model mechanics/prior_model.json --top-k 5 --output prior.json
python -m tools.eval_seeds --request skills/arknights-timeline/assets/0-4-request.json --seeds 4 --workers 2 --replay-digest --output batch.json
```

查看 `stop`、`stage_victory_projected`、`combat_scope`、`combat_unresolved` 和 `applied_rules`，确认本次关卡与编队的实际支持范围。新增关卡可在维护端导出参数，运行端用 `ARKNIGHTS_STAGE_DATA` 指向相应文件。

[项目规则](AGENTS.md) · [技能与机制维护](docs/机制与版本.md) · [术师手札](mechanics/caster_playbook.md) · [攻略 Skill](skills/arknights-cc-solver/SKILL.md) · [排轴 Skill](skills/arknights-timeline/SKILL.md) · [站位 Skill](skills/arknights-placement-prior/SKILL.md)
