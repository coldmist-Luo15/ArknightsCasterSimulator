# 换设备和读新图

## 准备模拟器和技能

使用含 `arkengine/`、`tools/run_caster_model.py`、`skills/arknights-timeline/` 的 ArknightsCasterSimulator 工作副本。可复制当前版本的源码，或按仓库 README 克隆后把本次交付的技能目录放进 `skills/`。跨设备复现实验时一并带上请求、策略代码及其版本。把完整的 `arknights-timeline` 文件夹再复制到 Codex 的技能目录（`CODEX_HOME/skills`，未设置时为用户主目录的 `.codex/skills`）。在 Codex 中打开模拟器仓库即可使用 `$arknights-timeline`。本文的命令均使用仓库内那份技能。两份应来自同一版。

准备 Python 3.14，在仓库根目录运行 `python -m tools.run_caster_model --loadout-options --output loadouts.json`。普通运行使用随工具分发的干员机制与关卡参数，任选技能、模组和种子均可离线计算。跨设备可携带由 `python -m tools.build_simulator` 生成的轻量版，排轴脚本另随技能目录携带。

新关卡由玩家指定地图和资料版本。维护端将该图的路线、敌人、装置和数值导出为独立关卡参数，运行端通过 `ARKNIGHTS_STAGE_DATA` 指向该文件。导入命令见[项目说明](../../../README.md#首次安装)。

## 在普通图走通读图、部署与结算

```sh
python skills/arknights-timeline/scripts/stage_brief.py 0-4
python skills/arknights-timeline/scripts/stage_brief.py main_00-04 --output map.json
python -m tools.run_caster_model --request skills/arknights-timeline/assets/0-4-request.json --output replay.json
```

第一条读取匹配的关卡，第二条导出地块、路线、波次、敌人、预置与词条。第三条按请求独立计算到结算。以回放中的目标计数、剩余生命和 `applied_rules` 核对范围。

## 从原表到当前对局

- `scripts/stage_brief.py` 用与正式入口相同的 `PinnedTables.read` 查 `excel/stage_table.json` 和 `excel/crisis_v2_table.json` 的全息赛季。可传代号、名称或准确 ID。普通 CV-EX-5 与突袭共享 levelId，应保留各自 stage_id 与难度。普通图与全息图也应按各自的 ID 区分。
- `level_file` 是相对 `PinnedTables.read` 的原始关卡文件。需要核对细节时直接读它。基础敌人行在 `levels/enemydata/enemy_database.json`，依 enemyDbRefs 的 ID、等级、overwrittenData 和选中词条还原本关属性。`tiles` 用格网值作索引；原始 `mapData.map[0]` 在最上，工具输出 `rows_from_game_row_zero[0]` 在最下。routes / extraRoutes、停留和分支影响站位；逐段 preDelay 依附调度事件，实际出现时间查回放。不要把所有隐藏组、随机备选或预览动作相加当作总敌数。
- 全息词条取对应赛季、关卡行与互斥组。工具列出的 `recal_options` 是候选列表。已接入的全息图用 `recal_rune_ids` 传入正式入口，再查结果的 `rune_selection` 和 `score`。同分可有多套效果，保留具体 ID。其他全息图能读表时也须单独验证执行入口。
- 初次开一张高难图，用所选难度和编队实际部署并追到第一个关键攻击、装置或阶段切换，核对效果改变了状态。再跑整局。若入口拒绝或只返回开局，带上诊断走[新图机制接入](map-integration.md)。需要从预制体补参数时参看[包体取证](package-analysis.md)。
