# 明日方舟打图项目补充索引

2026-12-29　[返回打图优化研究](README.md)　[涤墨 920 的证据与决策复核](涤墨920与AI打图.md)　[实现和验证](../打图实验.md)

本轮收录 35 个能在仓库根目录核到许可证的 GitHub 项目，另列 3 个公开可读的项目。项目名指向主页，文件与许可证链接固定在本次检查的提交。前 26 个主条目围绕打关、模拟、识别和执行，后 9 个从集成战略、卫戍协议和合作玩法借方法。未重复上轮清单。当前仓库的远端 ArknightsCasterSimulator 未计入。

### 最值得先看的四个

- **同图研究**　[arknights-agent-lab](https://github.com/holmesfems/arknights-agent-lab) 有日服墨染书阁的试行表、条件轴、操作时刻表，以及鱼和旺财的专项分析。下节有我对原始表的核对结果。
- **自主决策**　[ark-autoplay](https://github.com/EricEricEr/ark-autoplay) 把作业转换、局面编码、动作选择、卡关建议和评测隔离放进同一个仓库。适合研究从历史局学什么。
- **改轴搜索**　[ark-cli](https://github.com/Acture/ark-cli) 的 Rust 规划部分可直接读到路线时间区间、费用约束、换人候选和覆盖搜索。它的运行方法有独立依赖，优先研究规划层。
- **实机证据**　[ArkEye](https://github.com/error-0x12/arkeye) 将按路线预计的敌人轨迹和被画面确认的目标分开。可以用来检验我们提出的 B22、B24 观察信号是否真的可见。

## 同一张图，先看日服墨染书阁

[作者的 920 分复盘](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/README.md)说明这是按参考录像逐步调整的混合职业 13 人阵容，含满潜助战。图名、敌人和印字机制与我们的涤墨 835（本地 `runs/2026-12-17-dimo-835/search_log.md`）直接相关。合约、编队、版本、费用规则、原点坐标与计时依据都需要另核。原文里的 870 分局部模型、900 分计划和 920 分记录不能混成一套配置。

| 核对材料 | 直接读到的内容 | 可迁移的做法 |
|---|---|---|
| [507 次试行明细](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/results/attempts.tsv) | 我逐行统计了 507 个唯一编号。最初 920 分有 405 次，中间 900 分有 41 次，再回 920 分有 61 次。两条标记确认通关的记录为 own56011 和 own60011 | 试行中改过规则、队伍操作与中止条件，不能用 2/507 估计固定轴胜率。保留阶段、轴版本、续接片段、最后事件和结算证据 |
| [920 分计划](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/results/plan920.json) 与 [最后一次时刻表](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/own60011_timeline.tsv) | 249 个步骤 ID 与 249 条记录按顺序全部匹配。其中含 100 个 until，另有 7 条 error 非空，分为 4 次未检测到生效、1 次条件超时、2 次按预算跳过。最后一行游戏时间估计为 359.46 秒，进度 56/57 | 作者称末尾由玩家手撤风笛、部署银灰后取胜，计划缺少这最后的交接。区分计划、尝试、回执、手动接管、结算。不能声称脚本独立完成 920 |
| [费用推算](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/flag_budget.py) 与 [条件测试](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/test_loop920.py) | 预估琴柳部署前的自然回费与撤退返费时，作者把不确定的额外收入分情况列出，实际落地再确认费用。计划里的 s25b_chil_cut 在约 19 秒查 17 费，时刻表实际为 18 费 | 对应涤墨的追加扣费与回费交接，预测用于排先后，实际触发以可观察费用为准。不要照搬 17 费 |
| [印字与潜行对照](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/STAGE.md) 与 [局部模型](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/battle_stage.py) | 日服 870 的局部研究隔离攻击和其他单位，对照印字位置、潜行、上浮和出口时间 | 用于设计单变量取证，先查敌人何时变成合法目标，再查漏掉的输出窗口。敌人编号不能直接对应我方实例 |
| [鱼与挟潮的关联](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/FISH30.md) | 作者追踪了一种连锁失守。另一只敌人对控场者出手，控场者阵亡导致控制消失，鱼才漏掉 | 在首漏报告里向前追溯控制来源、上一发攻击和接手人。这里只借因果分析方法，没有证据证明 W01 同样因断控失守 |
| [旺财与晚段分支](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/WANGCAI47.md) | 作者在 47/57 的状态试后段交接，记录了旺财漏得少但鱼漏得多的方案。提前放石也变了前缀 | 逐批记录救回与改坏。一旦更早的动作变动，回到该动作之前重新分叉。只改后段随机数的结果不能报作 F0 新局胜率 |

**一个值得对接的最小实验。** 给现有 W01 的回放诊断增加观察表，分列“首次暴露、第一发实际命中、上一名接手者是否存活、原定关键动作是否已受理、最后一次控制解除、漏怪”。再用 W04、V07 的同种子记录核对。对比的是现有正式引擎中的事件，日服材料只提供待查问题。

## 三条最有价值的源码路径

### 从作业学习，避免只学会重复旧轴

1. [作业转轨迹](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/datapipe/copilot_to_episode.py)保存来源和动作序列。我们的训练表可以同时保留原计划、观测触发及实际执行帧，避免把未执行的尾部动作当示范。
2. [共享编码与辅助任务](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/models/track_a/all_fields.py)把失败资料用于辅助目标。这与早期弧光 70,739 行检查点全部为失败的情况很契合。失败能够提供局面、缺口与失败类型，不必把失败动作当标准答案。
3. [稀疏决策](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/runtime/adaptive_decision.py)与[逐项调整名册的建议器](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/stage45/advisor.py)分别回答何时需要决定、改一个条件有何影响。可以把决策点限制在技能就绪、敌人暴露、锁敌和撤退窗口，底层继续每秒 30 帧。
4. [按关卡家族切分](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/evaluation/splits.py)适合防止同图不同难度相互泄漏。[DAgger 文件](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/training/dagger.py)在核对的提交中只有说明和待办，不能把失败纠偏循环算作已完成。

### 从打不过转到哪些动作值得重排

[路线时间区间](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/stage_space_time.rs)记录不受阻挡的敌人何时占据某格，[覆盖搜索](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/coverage_search.rs)组合候选和覆盖，[伤害缺口](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/battle_gap.rs)描述整局残余问题。[费用模型](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/deployment_dp.rs)明确给自然回费划了适用范围，[候选边界](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/candidate_bounds.rs)只把可证明的部分作为硬限制。我们可以从 W01 的 F3906 首漏与 F3965 预定开技倒排，但要保留提前换人、推迟出水和延长控制等候选，不能把旧轨迹的时间当作永久期限。

### 从固定胜例转到玩家能执行的条件

[ArkEye 的目标跟踪](https://github.com/error-0x12/arkeye/blob/0f9ed89d47a42a1462c1c86aa80cc54d3168e2ff/src/arkeye/timeline_tracking.py)给预计出场实例稳定编号，同时把未获得画面确认的实例标为预测。[逐帧输入的收尾证据](https://github.com/mtdxmtdx/arknights-operation-replicator/blob/fed170e5f59bfd5add63dd4589d3c0dbc3964d8d/docs/decisions/0003-pulse-settlement-evidence.md)举出了旧暂停画面被误认为动作后回执的情况。这两条可以合用。比如在弧光 F7450，先确认 B22 和 B24 的消失能否从画面辨认，再评估 F7536 撤退之前够不够操作。无法辨认时保留默认分支。


## 自主决策、作业搜索与补位

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [holmesfems/arknights-agent-lab](https://github.com/holmesfems/arknights-agent-lab) | [MIT](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/LICENSE) | [墨染书阁研究](https://github.com/holmesfems/arknights-agent-lab/blob/322ddc0bbc5f23971cd307cef5ac630e9b059e3c/experiments/2026-12-11_cc-bokusen-shokaku/README.md) | 同图优先。分开记录录像、局部模型、现场条件与人工收尾。 |
| [EricEricEr/ark-autoplay](https://github.com/EricEricEr/ark-autoplay) | [AGPL-3.0](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/LICENSE) | [策略网络](https://github.com/EricEricEr/ark-autoplay/blob/6af7cf41d5ca659bf818c9d72c67c0412e6abe81/core/src/ark_core/models/track_a/policy_v1.py) | 自主战术、配队与卡关诊断。公开的模型成绩依赖其阵容和测试关，不能外推到纯术高分合约。 |
| [22225555wwwww/dafeiyu-ak-v3](https://github.com/22225555wwwww/dafeiyu-ak-v3) | [MIT](https://github.com/22225555wwwww/dafeiyu-ak-v3/blob/c625e8ae0349bd1b2194ef60c4cabe91fb238b87/LICENSE) | [离线排阵](https://github.com/22225555wwwww/dafeiyu-ak-v3/blob/c625e8ae0349bd1b2194ef60c4cabe91fb238b87/ak_v3/engines/auto_planner.py) | 从射程、路线与干员池生成多套 MAA 候选。注意地图坐标从上向下，候选合法性和可通关性分开检查。 |
| [Acture/ark-cli](https://github.com/Acture/ark-cli) | [AGPL-3.0](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/LICENSE) | [替换与覆盖](https://github.com/Acture/ark-cli/blob/38817693c51e621b0b47956c0484a3ce04f27a36/src/ark_solver/src/planning/coverage_search.rs) | 已知作业下试练度、时机与换人。运行原版战斗功能依赖 Windows 本地 PC 客户端。 |
| [2174284695/ArkRoute](https://github.com/2174284695/ArkRoute) | [AGPL-3.0](https://github.com/2174284695/ArkRoute/blob/eb66ec7b0f514d552666f5de2ee25a7d5ea8fb0b/LICENSE) | [补位规则](https://github.com/2174284695/ArkRoute/blob/eb66ec7b0f514d552666f5de2ee25a7d5ea8fb0b/recovery_lab/recovery.py) | 找冷却结束但仍被作业顺序阻塞的人。每个补位建议单独估算，不会把它作为真实部署写回下一帧。 |
| [SJBot-Team/arknights-ak](https://github.com/SJBot-Team/arknights-ak) | [MIT](https://github.com/SJBot-Team/arknights-ak/blob/539388a9eb5470ef1c04f1e30ee7e9173438ffcc/LICENSE) | [模拟草稿](https://github.com/SJBot-Team/arknights-ak/blob/539388a9eb5470ef1c04f1e30ee7e9173438ffcc/sim/draft/ak_sim/README.md) | 与本仓库最接近的研究组织方式之一，有 H12-4 场景、出手、弹道与逐步核对。所链目录标为 draft。 |

## 关卡模拟、路线与数值

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [arkpedia/arkpedia-stage-simulator](https://github.com/arkpedia/arkpedia-stage-simulator) | [GPL-3.0](https://github.com/arkpedia/arkpedia-stage-simulator/blob/6376248a1e8e4ec004fe3d1d6004bb01846bd72e/LICENSE) | [0-1 出兵核验](https://github.com/arkpedia/arkpedia-stage-simulator/blob/6376248a1e8e4ec004fe3d1d6004bb01846bd72e/docs/validation/0-1-timing.md) | 普通关与活动关模拟。将名义延迟和实际动作队列分开，另有 TR-15 固定编队回放。 |
| [ArknightsDevs/Arknights-Universal-Engine](https://github.com/ArknightsDevs/Arknights-Universal-Engine) | [GPL-3.0](https://github.com/ArknightsDevs/Arknights-Universal-Engine/blob/95da3811552bcdc798942f862c5428fc09d9e567/LICENSE) | [状态快照](https://github.com/ArknightsDevs/Arknights-Universal-Engine/blob/95da3811552bcdc798942f862c5428fc09d9e567/packages/sim/src/snapshot.js) | 在浏览器和 Node 共享确定性模拟，适合研究快照版本与恢复。通用引擎不保证任意一张图的机制完整。 |
| [wfrfred/ArkBattle](https://github.com/wfrfred/ArkBattle) | [GPL-3.0](https://github.com/wfrfred/ArkBattle/blob/b60ee46247737e64655f70360cc571344332221e/LICENSE) | [单帧推进](https://github.com/wfrfred/ArkBattle/blob/b60ee46247737e64655f70360cc571344332221e/packages/battle/src/core/battle/step.ts) | 不可变状态与显式随机状态，研究何时能共享旧状态。当前主要围绕卫戍协议开发。 |
| [winny727/ArknightsMapViewer](https://github.com/winny727/ArknightsMapViewer) | [GPL-3.0](https://github.com/winny727/ArknightsMapViewer/blob/6eb19685673834dcadcd3ebe1846ee3315e730b7/LICENSE) | [时间线查看](https://github.com/winny727/ArknightsMapViewer/blob/6eb19685673834dcadcd3ebe1846ee3315e730b7/ArknightsMapViewer/View/TimelineSimulator.cs) | 地图文件与敌人路线的人工核对。外部查看器不作为战斗真值。 |
| [Ray144165154/arkdps](https://github.com/Ray144165154/arkdps) | [MIT](https://github.com/Ray144165154/arkdps/blob/6fd5404df2a97dce3f08340b5059684a933a89da/LICENSE) | [攻击参数合成](https://github.com/Ray144165154/arkdps/blob/6fd5404df2a97dce3f08340b5059684a933a89da/arkdps/combat.py) | 按数据组合攻击力、间隔和技能项，适合排查静态伤害上下界，不含整局索敌结论。 |
| [SYadda/Arknights_Enemy_Defence_Analyse](https://github.com/SYadda/Arknights_Enemy_Defence_Analyse) | [MIT](https://github.com/SYadda/Arknights_Enemy_Defence_Analyse/blob/fa52cdf5eecaec75c1ebeb8a1e46d2ddd0a399c2/LICENSE) | [防御与法抗统计](https://github.com/SYadda/Arknights_Enemy_Defence_Analyse/blob/fa52cdf5eecaec75c1ebeb8a1e46d2ddd0a399c2/a.ipynb) | 按合约零级敌情做统计的旧案例，适合做读图摘要，实际合约增减仍须重算。 |

## 画面取证、帧轴工具与作业表达

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [error-0x12/arkeye](https://github.com/error-0x12/arkeye) | [MIT](https://github.com/error-0x12/arkeye/blob/0f9ed89d47a42a1462c1c86aa80cc54d3168e2ff/LICENSE) | [路线与画面跟踪](https://github.com/error-0x12/arkeye/blob/0f9ed89d47a42a1462c1c86aa80cc54d3168e2ff/src/arkeye/timeline_tracking.py) | 把按出兵表预测和实际检测分列。作者将其定位为实验原型。 |
| [ZeroAd-06/ArknightsCostBarRuler](https://github.com/ZeroAd-06/ArknightsCostBarRuler) | [MIT](https://github.com/ZeroAd-06/ArknightsCostBarRuler/blob/70d3826298927ba15d6145b0bd92dca8b62fa603/LICENSE) | [费用条识别](https://github.com/ZeroAd-06/ArknightsCostBarRuler/blob/70d3826298927ba15d6145b0bd92dca8b62fa603/crates/ruler-core/src/analysis/scanner/cost_bar.rs) | 以费用条变化估算时钟，适合核对画面时间。特殊回费要另校准。 |
| [xinxue-sekai/Cost-bar-Plus](https://github.com/xinxue-sekai/Cost-bar-Plus) | [MIT](https://github.com/xinxue-sekai/Cost-bar-Plus/blob/f164617a72e724fe10f868f36ee3cf15e4f387d0/LICENSE) | [读数回归测试](https://github.com/xinxue-sekai/Cost-bar-Plus/blob/f164617a72e724fe10f868f36ee3cf15e4f387d0/tests/BattleTests.cs) | 在上游尺子上加入地图校准、落点记录和下一手提示，满费时标注估算。与上游有继承关系。 |
| [CloudTracey/arknights-frame-assistant](https://github.com/CloudTracey/arknights-frame-assistant) | [GPL-3.0](https://github.com/CloudTracey/arknights-frame-assistant/blob/ab3e910e184fd479dd25b8d28e61a164b471bc19/LICENSE) | [过帧时序测试](https://github.com/CloudTracey/arknights-frame-assistant/blob/ab3e910e184fd479dd25b8d28e61a164b471bc19/test/archive/finished_test_frame_skip_timing.md) | 高精度输入和暂停时序的测试清单，适合检查操作抖动。 |
| [mtdxmtdx/arknights-operation-replicator](https://github.com/mtdxmtdx/arknights-operation-replicator) | [AGPL-3.0](https://github.com/mtdxmtdx/arknights-operation-replicator/blob/fed170e5f59bfd5add63dd4589d3c0dbc3964d8d/LICENSE) | [帧轴格式](https://github.com/mtdxmtdx/arknights-operation-replicator/blob/fed170e5f59bfd5add63dd4589d3c0dbc3964d8d/crates/repl-core/src/afc_axis.rs) | 以绝对帧配置部署、技能、撤退等动作。与依据敌人位置临场改变的条件轴用途不同。 |
| [kkdykksk/arknights-battle-vision](https://github.com/kkdykksk/arknights-battle-vision) | [MIT](https://github.com/kkdykksk/arknights-battle-vision/blob/ed769d9e1c5601e87d925e8320d7f4bb692bcd27/LICENSE) | [截图分析](https://github.com/kkdykksk/arknights-battle-vision/blob/ed769d9e1c5601e87d925e8320d7f4bb692bcd27/plugins/arknights-battle-vision/docs/prompt-design.md) | 把费用、生命和击杀等局部区域裁切后交给模型，减少看错小字的机会。演示图为合成样例。 |
| [adrzhou/PRTS-PlayW](https://github.com/adrzhou/PRTS-PlayW) | [GPL-3.0](https://github.com/adrzhou/PRTS-PlayW/blob/6d15c56eee1a7cd08cca162c23e838978b4ef71f/LICENSE) | [作业编辑](https://github.com/adrzhou/PRTS-PlayW/blob/6d15c56eee1a7cd08cca162c23e838978b4ef71f/app.R) | 早期 R Shiny 方案，适合参考地图标注和站位编辑。 |
| [adrzhou/PRTS-V](https://github.com/adrzhou/PRTS-V) | [GPL-3.0](https://github.com/adrzhou/PRTS-V/blob/f399b323814e50f7bdd2e02e699aac51e4f83d3f/LICENSE) | [叠加提示](https://github.com/adrzhou/PRTS-V/blob/f399b323814e50f7bdd2e02e699aac51e4f83d3f/visualizer.py) | 早期作业可视化，含 NL-EX-8 示例，适合研究怎样把动作指向对应格。 |
| [JelawatIHPC/ArkBattleRecordClipper](https://github.com/JelawatIHPC/ArkBattleRecordClipper) | [MIT](https://github.com/JelawatIHPC/ArkBattleRecordClipper/blob/d9dc62db22e3d38ff708b77b4acee83882a1edca/LICENSE) | [录像状态检测](https://github.com/JelawatIHPC/ArkBattleRecordClipper/blob/d9dc62db22e3d38ff708b77b4acee83882a1edca/src/detector.cpp) | 剪辑作战记录，可借鉴录像分段。二次变速后的时间戳不能直接用于原始帧取证。 |

## 已有作业的筛选、执行与失败复盘

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [Xenes-cyber/Maa-Agent](https://github.com/Xenes-cyber/Maa-Agent) | [AGPL-3.0](https://github.com/Xenes-cyber/Maa-Agent/blob/6929b1654606582a9f2dc27eae32e3458e21060c/LICENSE) | [从失败到下一次演习](https://github.com/Xenes-cyber/Maa-Agent/blob/6929b1654606582a9f2dc27eae32e3458e21060c/docs/battle-analysis.md) | 按任务号关联日志、战斗帧与后续改动。适合统一失败原因和复验记录。 |
| [OriginiumLab/MAA-PRTS](https://github.com/OriginiumLab/MAA-PRTS) | [MIT](https://github.com/OriginiumLab/MAA-PRTS/blob/505a6e4984de87ee1650123e9883a722243f262f/LICENSE) | [练度与作业匹配](https://github.com/OriginiumLab/MAA-PRTS/blob/505a6e4984de87ee1650123e9883a722243f262f/backend/core/copilot.py) | 在已有作业里找缺人少或练度接近的解法，作为候选起点。 |
| [913688905/arknights-copilot-kit](https://github.com/913688905/arknights-copilot-kit) | [MIT](https://github.com/913688905/arknights-copilot-kit/blob/79673b7dc5e661e176e4b1ae8e3eeaa0ba28ba46/LICENSE) | [失败诊断](https://github.com/913688905/arknights-copilot-kit/blob/79673b7dc5e661e176e4b1ae8e3eeaa0ba28ba46/scripts/maa_diag.ps1) | 主要通过 MAA 作业调度、日志诊断与重试处理缺人和练度问题。 |
| [Yui-Hirasawa-HTT/arknights-mainline-pilot](https://github.com/Yui-Hirasawa-HTT/arknights-mainline-pilot) | [AGPL-3.0](https://github.com/Yui-Hirasawa-HTT/arknights-mainline-pilot/blob/69f32d63f071c8f7e27cfb3c900a7d690f45933c/LICENSE) | [主线状态机](https://github.com/Yui-Hirasawa-HTT/arknights-mainline-pilot/blob/69f32d63f071c8f7e27cfb3c900a7d690f45933c/mainline_pilot/runner.py) | 识别进度、选择路线、调度已知作业。作者明确跳过 H 关。 |
| [zasx77771/arknights-paradox-copilot](https://github.com/zasx77771/arknights-paradox-copilot) | [AGPL-3.0](https://github.com/zasx77771/arknights-paradox-copilot/blob/afe953e93f0f2e3b61172b8698e7180ad4a2d430/LICENSE) | [悖论模拟计划](https://github.com/zasx77771/arknights-paradox-copilot/blob/afe953e93f0f2e3b61172b8698e7180ad4a2d430/arktools/domain/paradox_plan.py) | 按未完成关卡、角色身份和指定技能找现有作业，结算后核对。 |

## 集成战略的单关试法与多关决策

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [seeastar/arkrogue](https://github.com/seeastar/arkrogue) | [AGPL-3.0](https://github.com/seeastar/arkrogue/blob/8bbdf94c28a5918db9978b21e94c2214f9c8a630/LICENSE) | [独立作战轴](https://github.com/seeastar/arkrogue/blob/8bbdf94c28a5918db9978b21e94c2214f9c8a630/docs/development/battle-axis.md) | 冻结单关条件、复盘低配打法。有客户端和构建版本要求，源码版与早期便携版的能力不同。 |
| [Rhitta122/Ceobe-Bento-Public](https://github.com/Rhitta122/Ceobe-Bento-Public) | [AGPL-3.0](https://github.com/Rhitta122/Ceobe-Bento-Public/blob/c63982a2548c3a887d8c35d3d020c276df669eb4/LICENSE) | [战斗经验记录](https://github.com/Rhitta122/Ceobe-Bento-Public/blob/c63982a2548c3a887d8c35d3d020c276df669eb4/app/Desktop/BattleExperience.cs) | 把阵容和某一波的处理结果沉淀为下一次可查的经验。 |
| [YLFF/celestial-fulcrum](https://github.com/YLFF/celestial-fulcrum) | [GPL-3.0](https://github.com/YLFF/celestial-fulcrum/blob/699eadf47aeabcc350a1a47b3526874d369bea2e/LICENSE) | [资源状态筛选](https://github.com/YLFF/celestial-fulcrum/blob/699eadf47aeabcc350a1a47b3526874d369bea2e/fulcrum/route_frontier.py) | 保留未来条件相同但资源各有优势的状态。可用于设计多种费用、技能和场位的候选档案。 |

## 卫戍协议与合作玩法的方法参考

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [CarlosDJY/garrison-rl](https://github.com/CarlosDJY/garrison-rl) | [GPL-3.0](https://github.com/CarlosDJY/garrison-rl/blob/06d6bf9f77c7627ab1f5c7956242f3696c0669f6/LICENSE) | [学习选阵](https://github.com/CarlosDJY/garrison-rl/blob/06d6bf9f77c7627ab1f5c7956242f3696c0669f6/python/garrison_rl/sp_layout.py) | 以模拟战斗对候选布局打分，再用模型近似。可借鉴用高成本模拟生成训练标签。 |
| [JayziLi/siracusa-ai](https://github.com/JayziLi/siracusa-ai) | [GPL-3.0](https://github.com/JayziLi/siracusa-ai/blob/e2fac1ba31b8ca6428cb7bc213f12292f289c4b4/LICENSE) | [战斗性能对照](https://github.com/JayziLi/siracusa-ai/blob/e2fac1ba31b8ca6428cb7bc213f12292f289c4b4/engine/src/bin/battle_bench.rs) | 叙拉古路线的模型、战斗模拟与记录。比较计算开销时标记是否开启逐帧摘要。 |
| [CuteFu/arknights-stronghold-protocol-toolkit](https://github.com/CuteFu/arknights-stronghold-protocol-toolkit) | [MIT](https://github.com/CuteFu/arknights-stronghold-protocol-toolkit/blob/d17c0b97db286bca698f8974d66bdc1c4efded66/LICENSE) | [波次观测](https://github.com/CuteFu/arknights-stronghold-protocol-toolkit/blob/d17c0b97db286bca698f8974d66bdc1c4efded66/combat_analysis.py) | 从画面做局部测量并输出分波摘要，适合研究让模型依据哪些证据复盘。 |
| [sganggs/Stronghold-Protocol](https://github.com/sganggs/Stronghold-Protocol) | [GPL-3.0](https://github.com/sganggs/Stronghold-Protocol/blob/8c3c6696019b86a3c2340ff0382a557762913ea2/LICENSE) | [性能对照页](https://github.com/sganggs/Stronghold-Protocol/blob/8c3c6696019b86a3c2340ff0382a557762913ea2/public/dev/battle-perf.js) | 卫戍协议模拟器。将真实战斗场景用作性能样本，与其他派生项目有共同来源。 |
| [GLZ-gaoxiaoling/Stronghold-Protocol](https://github.com/GLZ-gaoxiaoling/Stronghold-Protocol) | [GPL-3.0](https://github.com/GLZ-gaoxiaoling/Stronghold-Protocol/blob/20af7b0af9263471d7220fedab32c238743f372c/LICENSE) | [合约属性修正](https://github.com/GLZ-gaoxiaoling/Stronghold-Protocol/blob/20af7b0af9263471d7220fedab32c238743f372c/server/sim/content/contracts.js) | 前一个仓库的分支，在卫戍玩法附加起源行动主题的自制合约，不能当作原版危机合约关卡。 |
| [ArknightsDevs/Icebreaker-Games](https://github.com/ArknightsDevs/Icebreaker-Games) | [AGPL-3.0](https://github.com/ArknightsDevs/Icebreaker-Games/blob/ee0a3175ea13e83d5be28844387bc17fb60ccda1/LICENSE) | [合作分配](https://github.com/ArknightsDevs/Icebreaker-Games/blob/ee0a3175ea13e83d5be28844387bc17fb60ccda1/docs/spec/room.md) | AUE 上的双人合作项目，适合参考共享干员的分工与冲突处理。 |

## 另外三个可读项目，未计入开源数量

| 仓库 | 许可证 | 建议先读 | 对打图的价值和限制 |
|---|---|---|---|
| [dragonwang71/arknights-strategy-workflow](https://github.com/dragonwang71/arknights-strategy-workflow) | 未见 | [调帧提案](https://github.com/dragonwang71/arknights-strategy-workflow/blob/3939550e6b7ca0629f634f3521350e9e61cfdf14/strategy_workflow/timing.py) | 从已有策略的失败证据生成下一批时机提案。公开的是部分代码和示例，完整执行应用保留在作者本地。 |
| [wsylndg07/ark_sim](https://github.com/wsylndg07/ark_sim) | 未见 | [差分回放测试](https://github.com/wsylndg07/ark_sim/blob/70063f627f77dcb4ce246b728daecef67a5914db/crates/ark_behaviors/tests/differential_replays.rs) | Rust 的 30 Hz 无头模拟器，带 Python 接口与 MAA 导出。性能数字只见作者自报。 |
| [Hydrogina/Arknights-crisis-v2-rune-map](https://github.com/Hydrogina/Arknights-crisis-v2-rune-map) | 未见 | [合约指标图](https://github.com/Hydrogina/Arknights-crisis-v2-rune-map/blob/db1d3e4d8bcf963bc79b28b198d7b7c59dc7ab0e/crisis_v2_season_2_1.py) | 读取旧季指标关系并构建页面，适合研究前置、选择与展示。未见涤墨和弧光新版词条实现。 |

## 核查说明

- 按项目主页、固定版本目录和所链文件核对用途。共查看 38 个仓库的目录，35 个在根目录有 LICENSE 文件，涵盖 MIT、GPL-3.0 与 AGPL-3.0。表格列出许可证大类，版本细节、特殊声明、第三方依赖、数据、模型权重及游戏素材范围需另查对应文件。最后三项没有查到根目录 LICENSE。它们单列为阅读线索。
- 项目数量按仓库计，不代表相互独立的算法数量。例如费用尺有衍生版本，部分执行器均依赖 MAA，卫戍协议也有多个派生项目。上一轮已列的 MAA 协议、WardTrapXFog 模拟器与 AlphaArk 条件模型等不重复计数。
- 对日服记录做了行数、唯一编号、各阶段分布、确认标记、计划与时刻表步骤顺序核对。没有独立获取胜利录像，也没有验证所有词条或自行复现实机通过。作者展示的模拟成绩、兼容范围和可用性不等同于本项目验收。
- 本次仅查阅公开文本、直接核对代码和结构化记录，未运行任何外部仓库的代码，未操作游戏或更改正式仿真入口。
