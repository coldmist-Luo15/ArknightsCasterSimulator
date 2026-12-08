# 整局回放与时机验证

## 先从败因决定下一次试什么

失败先用 `tools.diagnose_replay`。按费用、技力、伤害、生存、射程、索敌归类，追到第一个改变结局的对象与帧。对照可输出时间、已经命中的对象和剩余血量，差一次命中可以调帧，缺一整轮输出应换交汇格或接手人。每一手都要检查其对下一批的影响。[按目标核算](damage.md#查这一轮实际打了谁)

## 机制修正后先恢复旧轴的战术结果

同种子复跑到结算，核对首处分歧、关键目标最终吃了几轮攻击、最后一次有效命中是否早于撤换。找回战术结果后再调整其他技能。原始请求、版本、确定性输入和场景限制分别记录。

## 低概率轴先挑哪个地方改

用相同地图种子与战斗种子配对基准和候选，分别统计救回、改坏、未结算及到达瓶颈的局数。先看失败种子能实际走到的决策点。条件分支只读玩家当帧能看到的信号，给每个分支留默认动作。选定方案后换独立种子完整跑。

```sh
python skills/arknights-timeline/scripts/compare_axes.py baseline.json candidate.json --trials 32 --sample-seed 101 --output development.json
```

## 选择就绪或延后

用 `tools.run_caster_timing --pick-ready` 实测费用刚够、技力就绪、目标进圈和延后开技。前一手变化后重算后一手的合法区间。对照输入是否受理、实际目标和后手，优先保住原胜例。需要等候时记录画面信号与提前按的代价。

```sh
python -m tools.run_caster_timing request.json --pick-ready --output decisions.json --candidate-output candidate.json
```

## 两手联动与千局验收

用 `--scan-nodes` 检查逐节点早晚窗口，再用前手偏移、`--follow-frame`、`--gap-range` 验证两手间隔。实际落点间隔与请求中两项输入的间隔分别记录。同帧整组保留输入顺序。确定性窄窗可保留，连续跨屏或概率敏感节点优先找可见信号和较宽区间。最后用独立种子复核完整轴；低概率方案报告实际分子、分母和未结算数。

```sh
python -m tools.run_caster_timing request.json --scan-nodes --trials 32 --sample-seed 123 --sample-map-seed --output windows.json
```

## 在关键操作处比较候选

候选之间固定地图、编队、词条和其余按键。调召唤物、仇恨、中继或方向时记录目标是否真正改变，比较同一发或同一敌人的结果。比较多种候选后选定一条代表请求从 F0 独立复跑，再用[费用尺与人工表](output.md)交付。
