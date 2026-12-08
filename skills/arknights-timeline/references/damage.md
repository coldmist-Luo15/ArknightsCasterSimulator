# 逐帧回放的总伤、DPS 和召唤物

选人、比较模组或定位伤害缺口时，先定敌人实例、有效法抗和防御、护盾、词条、地段与期限，再选投入计算的配置。在相同版本、练度、站位、目标和窗口上比较。选择顺序至少覆盖初动、短窗爆发、全技能和下一轮回转。按需要报 5 秒、10 秒、完整技能及两轮间的持续输出，其中实际破阶段、出圈和敌方抬手优先用本图帧数。平均每秒伤害用伤害除以窗口秒数，窗口以 30 帧每秒计算，以 V079 的实际命中为准。暖机、技能空窗和追击时间要计入对应分母。

- 优先从受击事件取得实际生命差，死亡最多计目标死前剩余生命。只有结算伤害包时标成“伤害包合计”，注明可能包含溢出。护盾、损伤积累和真正元素扣血各自核对。若回调同时在事件与汇总表中出现，按一次受击记。
- 对关键波次列最低可用伤害、常见范围、影响下限的随机事件、预计能再打几发、差多少才斩杀。需要给期望时使用事件概率和可证明的实际命中，或按同条件合格样本计算均值、分位数和过线比例，注明样本量和种子设置。发生索敌、阻挡、闪避变化时继续沿同一局推进。队友因减抗、延迟、引招多打的量用有无对照，队伍总伤去重。
- 召唤物从实装版本的卡片和预制体读生命、攻防抗、间隔、阻挡、费用和部署占位、生成落点、存续、升级和离场条件。对浮游、分身与中继先读对象职责，再按本体、召唤物命中、附着或光环、由召唤物触发的本体伤害分别归因。团战给同一个敌人记实伤，并同时保留分身、仆役、狼或浮游单元的伤害来源。两个狼群光环重叠时按实际发生的一笔计。
- 历史录像用当场版本与词条解释伤害。脚本尚不能执行的事件或无法确认来源的扣血记录为待核，用最小对照找缺口。压力测试和真实关卡分别标记。

## 已有入口和复跑示例

### 查这一轮实际打了谁

对一份正式整局回放给出起止帧，先看哪些伤害包真的落在需要的敌人身上。以下命令可直接从普通 0-4 的技能内示例开始。

```sh
python -m tools.run_caster_model --request skills/arknights-timeline/assets/0-4-request.json --output replay.json
python skills/arknights-timeline/scripts/summarize_replay_damage.py replay.json --start 330 --end 700 --by-target
```

`receivers` 列每个实际受击实例的 `hits`、正伤害包数、首末命中帧和伤害包合计。点燃爆炸的主目标在 `target`，实际吃到溅射的对象在 `receiver`，所以一次发射可以打到多个对象。省略 `--group` 时逐个列出带所选伤害字段的事件种类，沿执行路径选择一种结算口径，合计前先查有无重复记录。混队时按回放里实有的来源字段加 `--source 字段=干员ID`，输出会列同类事件里缺来源字段的包数，可再用分角色专属事件核对。只有唯一出伤者或已能证明事件由谁产生时，才把整组数归给该人。未出现受击包时，还要查部署是否成功、实际发射对象、在途弹以及引擎采用的规则。

从仓库根目录运行。先用正式入口生成回放。取数脚本使用半开区间 [start, end)，最后一个计入的帧为 end−1。可加 `--target w0-f0-a3-n0` 只看对应的受击实例。默认单位为 Q32.32；全息入口以生命点记录的 `damage` 用 `--damage-unit hp`。脚本输出命中数、字段合计和对应窗口的每秒值。零次事件时结合入口支持范围和实际触发条件解释，溢出和未归属的实际生命差另沿接收者时间线核对。

```sh
python -m tools.run_caster_model --request examples/4-2-necras-s3-withdraw.json --output necras-replay.json
python skills/arknights-timeline/scripts/summarize_replay_damage.py necras-replay.json --start 1750 --end 3550 --group owner=necras_hit,necras_s3_hit --group servants=servant_hit,servant_skill_hit
```

要核对某次追加伤害，用 `--target` 选择回放里的敌人实例，按首末命中限定帧窗，并通过 `--group` 单独统计相应事件。

死芒 S1 的 `servant_blast` 以仆役为中心，由本体攻击力出伤。推荐作为“召唤触发”单列，以免误认成仆役普攻。S3 仆役可用 `servant_spawn`、`dragon_upgrade`、`servant_leave` 追踪等级和在场区间。拉普兰德 S3 区分本体的 `owner_projectile_hit`、常态浮游 `ordinary_funnel_hit` 与狼的 `wolf_attached_hit`、`wolf_aura_hit`。澄闪区分 `ordinary_hit`、`ordinary_funnel_hit`、`drone_hit` 和 `drone_explosion_hit`。谬因中继器的收益按改变传播路径后本体多命中了多少次计算。各入口可能还有其他事件命名，先核对该回放的实际字段和执行状态。

统一单体靶参数保存在 `mechanics/caster-damage-baseline.json`。评估实战时按敌人实例与形态统计实际生命减少，排除过量伤害和多次归属。
