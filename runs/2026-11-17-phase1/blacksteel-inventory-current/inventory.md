# 不义之财配置候选盘点

仅盘点原始配置，不代表弹雨正式范围、依赖闭合或游戏行为已验证。

快照 commit：`7e560050b03c34661db1d322d008733072352b2a`。

## 敌人及等级记录

| ID | 名称 | 原始 level |
| --- | --- | --- |
| `enemy_1352_eslime` | 辐能源石虫 | 0 |
| `enemy_1352_eslime_2` | 辐能源石虫·α | 0 |
| `enemy_1353_esabr` | 匪帮混混 | 0 |
| `enemy_1353_esabr_2` | 匪帮混混头目 | 0 |
| `enemy_1354_eghost` | 匪帮窃贼 | 0 |
| `enemy_1354_eghost_2` | 匪帮窃贼头目 | 0 |
| `enemy_1355_mrfly` | 护障 | 0 |
| `enemy_1355_mrfly_2` | 护障·P | 0 |
| `enemy_1356_egun` | 匪帮射手 | 0 |
| `enemy_1356_egun_2` | 匪帮射手头目 | 0 |
| `enemy_1357_erob` | 匪帮斧手 | 0 |
| `enemy_1357_erob_2` | 匪帮斧手头目 | 0 |
| `enemy_1358_esheld` | 匪帮防御者 | 0 |
| `enemy_1358_esheld_2` | 匪帮防御者头目 | 0 |
| `enemy_1359_ekulsr` | 匪帮轰击者 | 0 |
| `enemy_1359_ekulsr_2` | 匪帮轰击者头目 | 0 |
| `enemy_1546_cliff` | “桥夹”克里夫 | 0, 1 |

原始包装字段、技能和 blackboard 完整保存在 inventory.json；没有应用继承。

## 废热喷口

- ID：`trap_124_eradio`。
- 技能：`sktok_eradio`。
- 技能配置变体数量：{'sktok_eradio': 4}
- 地图实际技能行、方向、放置和技能覆盖未知，未选择任何默认值。

## 状态模板候选

下面按名称定位，再递归记录值与模板键完全相等的字段；这不是语义已验证的依赖闭包。

- `empty`
- `enemy_cliff_blink`
- `enemy_cliff_debuff_reduce`
- `enemy_cliff_def`
- `enemy_cliff_reset_eradio_sp`
- `enemy_cliff_s1_mark`
- `enemy_cliff_s1_passive`
- `enemy_cliff_s2_mark`
- `enemy_cliff_s2_passive`
- `enemy_cliff_trap_debuff`
- `enemy_egun_over_energy_buff[log]`
- `enemy_egun_s_1`
- `enemy_erob_steal_energy`
- `enemy_erob_steal_energy_ability`
- `enemy_esabr_add_energy`
- `enemy_esabr_clear_energy`
- `enemy_esheld_dec_energy[trigger]`
- `enemy_eslime_add_energy_global`
- `trap_eradio_damage_with_energy`
- `trap_eradio_eradio_trait`
- `trap_eradio_modify_sp_damaged`

## 缺口

- 未绑定弹雨正式地图、指标、enemyDbRefs、overwrittenData、预置装置或脚本。
- 原始 level 及 m_defined 保留；没有合成继承、覆盖或最终战斗面板。
- 分类页不是关卡引用集合；命名候选和字符串相等不是已证实的运行依赖。
- 能量/过载的部分 mark 与 buff 名称可能只存在于预制体；模板表不是全部状态。
- 敌人/装置预制体、弹体、动作事件、选择器、原生代码和热更新尚未闭包。
- 伤害、充能、夺取、死亡与过载切换的同帧顺序未确认；不实现近似规则。
- 喷口技能表各行仅为配置变体；不得自动选最高行作为关卡使用配置。

未找到分类名称：[]
显式配置引用缺失：[]

## 来源

- [敌人分类](https://prts.wiki/w/分类:不义之财登场的敌人)。
- character：`E:\project\arkskill\runs\2026-11-17-phase1\gamedata-current\character.json`；SHA-256 `af28555d90a6d667304989d1677efa4ef46ffe89eff4145dccd8997329d8ed52`。
- skill：`E:\project\arkskill\runs\2026-11-17-phase1\gamedata-current\skill.json`；SHA-256 `edc7cda2bae05f623c03d42adbf053a7017a645a4a668063b9ee5a7e99cb6160`。
- range：`E:\project\arkskill\runs\2026-11-17-phase1\gamedata-current\range.json`；SHA-256 `26839875de296c42e066aa9d3f511dfee648c86442e5a0ba4537b58b737b96e1`。
- enemy：`E:\project\arkskill\runs\2026-11-17-phase1\gamedata-current\enemy.json`；SHA-256 `7bc8db35c0e13105b10278017df07ae8be1cfba1ae8af8b44cf5d23fffe3577d`。
- buff：`E:\project\arkskill\runs\2026-11-17-phase1\gamedata-current\buff.json`；SHA-256 `32433ece981914cb108e9095b5cd8050342f7e87680d9e01404eba0edbf504dc`。
