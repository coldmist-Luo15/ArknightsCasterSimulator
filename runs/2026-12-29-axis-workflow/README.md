# 换一张图，AI 能找出下一手吗

**工程复核 · 2026-12-29**　[整局实验用法](../../docs/打图实验.md) · [事前计划和逐项证据](search_log.md) · [异客原轴](side.json) · [异客改向轴](side-down.json) · [一对完整回放](side-review/README.md)

第一步让 AI 把问题说清楚。什么操作先被拒，哪只敌人先漏，原来的动作为什么赶不上？第二步让模拟器只改一手，比较同一批局里的实际命中、后续任务和结算。最后再换种子。这里检验这三步能否换图使用。所有数字都来自本地计算，未采集实机。

## 1-9 的首兵为什么能从满血进门变成被击杀

复用库里的 [异客三技能 Y 模组样例](../../examples/1-9-passenger-s3-y.json)，仅移除局部用的 `end_frame=1661`，保留编队、D9 向右、F631 部署、F1532 开技。原样例本身只要求局部计算。整局扩展后首兵 F750 满血 1650 进门。开技还要 782 帧，优先找它经过时谁能用普攻击中。

[提案记录](results/side-plan.json)从原始路线和已部署本体的普通攻击范围推得，D9 改为向下可多接触首兵 119 帧。这个数字只用来选实验。转向会影响减速、后续路线和选靶，是否有效须从 F0 另算。

|同一对种子，战斗 95527224、地图 2091554820|[向右](side-review/baseline.md)|[向下](side-review/candidate.md)|
|---|---|---|
|F631|部署|只改方向，时点相同|
|首兵|到 F750 都未受伤|F663 抬手，F676 离手，F681 命中减速，余 324.52 血。F732 再抬手，F745 离手，F750 击杀|
|后续|F2394 生命归零，击杀 1，漏 8|F1532 仍开原技能。F4597 结算，击杀 35，漏 0，拒绝 0，剩 8 命|

两局的 F750 对应不同事件。首击减速已经改变后续状态。开发报告题名里的“F750 前”按 `by:750` 执行，**包含当帧**。现行提案已明确这一点。[原轴完整数据](side-review/baseline.replay.json.gz)和[候选完整数据](side-review/candidate.replay.json.gz)可核对具体事件。

|检查|开发|冻结后复验|
|---|---:|---:|
|种子对|4|100|
|原轴净胜|0|0|
|转向净胜|4|100|
|同局救回 / 改坏|4 / 0|100 / 0|
|待核 / 异常|0 / 0|0 / 0|

[冻结开发原件](results/side-development.json.gz) · [独立复验原件](results/side-confirm.json.gz) · [复验汇总](results/side-confirm.md)。核对过开发摘要、两条请求、[排除表](excluded.json)和抽样基数。独立复验不使用快照、筛选和提前剪枝。两个种子列各有 100 个不同值，但**每条轴各自的结算、击杀帧、漏怪、条件和拒绝记录只有一种**。这组结果能复核模拟器中的判断，不能解释为 100 种不同战况或实机胜率。

两轴均为 V079，原生观察完整，战斗计时跳过剧情展示。改向轴另有 `resume_control_on_authored_route`，样本内 F3009 对 `w0-f1-a16-n1` 按预设路线恢复受控后的移动。若要实机抽检，先查首兵两次命中与该处归路。

## 0-4 的三种受控错误

原请求均取自 [0-4 爱丽丝与夜烟](../../examples/0-4-iris-haze-s2.json)。每次仅人为制造一类问题，工具只读取有问题的请求。三组均从 0/4 净胜恢复至 4/4，说明能识别和处理这些错误。它们不能用于估计陌生关卡的提升幅度。

|原请求|从战场发现的差异|单手修正和副作用|
|---|---|---|
|[爱丽丝方向反转](turn.json)|D6 向右在 F524–758 多 235 帧接触|[转回向右](results/turn-candidate.json)。有两组受保护的旧击杀任务各 4 局晚于旧期限，结算前全部补杀。需另看延迟期间承伤。|
|[夜烟过早开技](skill.json)|F1040 开技被拒|[从 F1040 起读技力](results/skill-candidate.json)。样本 F1781 就绪、F1782 成功，保留 F3650 第二次开技。|
|[爱丽丝过晚部署](deploy.json)|F980 才部署，错过首兵|[等可落地再部署](results/deploy-candidate.json)。F361 可用，F362 落地。另一轮提前夜烟到 F211 导致 F510 爱丽丝被拒，从此限制自动提案不跨其他人的部署顺序。|

三份原始对照分别见[方向](results/turn-development.json.gz)、[技力](results/skill-development.json.gz)、[部署](results/deploy-development.json.gz)。[原样通过](results/clean-plan.json)时保留原轴。[有技力但缺沉睡目标](results/target-plan.json)不会套等技力规则。[对称射程](results/symmetric-plan.json)不会提无效转向。[首片段外设为 F950](results/clock-plan.json)与原图 F0 不同，先标待核。专项执行器缺少相应信号时，也不会猜测效果。

## 站得太远，怎么转都够不到

加入两个**人工错位**检验是否会考虑下一批。把异客起点改为 [G2→](far-side.json)，爱丽丝改为 [B3→](far-turn.json)。两组各 4 对，原轴都是满血首漏。保持时点、费用顺序和所有其他操作。两人原格四向都没有碰到目标，又没有能提前接手的动作，才继续搜索部署格。

|方法和输入|提议|实算结果|
|---|---|---|
|[异客只看首兵接触](results/far-side-contact-only.json.gz)|B7→，首兵 119 帧|F750 击杀首兵，F3772 拾荒者余 320.69 进门，最终 33 杀、2 漏、剩 6 命。耐久通过，净胜 0/4。|
|[同一原局也看接下来两项任务](results/far-side-plan.json)|D9↓，首兵仍 119 帧，下一漏敌 249 帧|[净胜 4/4](results/far-side-development.json.gz)。下一兵 F919 击杀。原本 F1164 清的猎狗延至 F1353，最终 35 杀、零漏。|
|[同一规则用在 0-4](results/far-turn-plan.json)|D6→，不抢夜烟 C6，首虫 235 帧|[净胜 4/4](results/far-turn-development.json.gz)。下一只漏敌 F744 死，旧击杀任务 F1386 延至 F1566。24 杀，六手均执行。|

备选格先排除禁格、当前占位和操作、条件已引用的格子。原格边缘裁切掉的攻击范围，换格后按原始表重新展开。只看原局干员实际在场、目标可见的时间。对首敌接触数相同的候选，看随后最先漏和最先击杀的目标，先比覆盖数量，再比最短接触和总接触帧数。**后续轨迹只用于离线提出假设**。实际交轴仍只有先前约定的格子和时点。

这次的 D9↓ 和前面的异客转向最终得到同一份请求，不另计为第二组独立验收。受控错位都是开发回归。卡涅利安的对称基础射程仍不参与这类推断。

## 如何复核

**本页是早期工程归档。** 这些记录使用引擎 `aec2c53a4f11`，校验器遇到后续引擎会主动停止。要复查当前交付的程序，请按[最终版整局复查](../2026-12-29-axis-solver/README.md#怎样复查)操作。复核本页时，将早期 `dist/20261229-axis-workflow/arkskill-handoff.zip` 解压到独立目录，再把本仓库的 `runs/2026-12-29-axis-workflow` 和 `runs/2026-12-29-dimo-decisions` 两个目录按原相对路径复制进去。下文的仓库根目录指该副本。早期交接包 SHA-256 为 `2c2fd820811a7f62aecf1f445887218bec913954c9e17869cdbda19469a4638f`，属于本地交付文件。已在此副本核查 8 份跨图报告、两条完整回放，以及 11 份涤墨开发报告中的 932 个组合。

Windows 便携包按 F5 跑原轴，勾选「同时验证」再点「找下一手」即可。停止时保留候选，不统计不完整的对照。

以下命令在仓库根目录执行，各输出均选择尚未使用的路径。第一条仅核查原始报告和配对，无需重新计算战斗。接下来两条分别验证原地转向和换格。最后两条基于开发归档重放同一组复验和一对胜败局。已经看过这些种子，重放不算新增样本。

```powershell
python runs/2026-12-29-axis-workflow/verify_reports.py
python -m tools.axis_plan --request examples/axis-plan-1-9.json --trials 4 --base 6139 --workers 3 --evaluate --output-dir first
python -m tools.axis_plan --request runs/2026-12-29-axis-workflow/far-side.json --trials 4 --base 6139 --workers 3 --evaluate --output-dir relocate
python -m tools.axis_experiment --confirm-from runs/2026-12-29-axis-workflow/results/side-development.json.gz --candidate rotate --exclude-report runs/2026-12-29-axis-workflow/excluded.json --trials 100 --base 918052 --workers 6 --output repeated.json
python -m tools.axis_review runs/2026-12-29-axis-workflow/results/side-confirm.json.gz --candidate rotate --case rescued --output-dir repeated-review
```

## 性能与发布检查

[改前记录](motion-reference.json)与[当前记录](performance.json)使用相同的 CV-EX-7 程序输入。两份完整回放的序列化摘要分别一致。F5204 用时 34.818 → 6.073 秒，F5910 用时 241.982 → 29.717 秒。热风口在脉冲处按需计算位置和光环，弹道查询可以复用同一条确定轨迹。两段属于局部验收，不能把倍数外推至其他地图。

另一项固定同一局的九轴程序夹具，八条候选在分歧前复用状态。单进程交替各三次，从头计算中位 5.894 秒，复用后 4.068 秒，少用 31.0% 时间。排除快照等运行信息后，逐局结果摘要相同。确认组仍全部从 F0 计算。维护者可在有历史输入的工作区运行以下脚本。

```powershell
$env:PYTHONHASHSEED='1'
python runs/2026-12-29-axis-workflow/verify_speed.py --output benchmark.json
```

[最终回归明细](regression.json)按模块隔离执行，110 个模块共 883 项通过。仓库外解压的接续包还通过 14 项提案和 Tk 窗口测试。Windows 便携包、离线命令行及源码使用一致的引擎版本。Windows 上勾选「同时验证」可以直接比较，同组中止时保留原轴和提案，参见 [X11、X13、X15](search_log.md)。[弧光的换手增益回算](../../docs/打图优化研究/换手增益.md)只使用既有记录。
