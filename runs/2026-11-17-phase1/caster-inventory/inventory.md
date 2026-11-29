# 全术师配置盘点（仅配置取得）

**语义、代码支持、实机状态均未审计；不能代表当前版本或弹雨活动基线。**

不选择技能/模组，不计算满配面板或运行行为。候选仅表示表内索引与归属匹配，不是正式实装/场景合法性证明。

## 来源及校验

- commit: `fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad`
- 仓库/服务器: `Kengxxiao/ArknightsGameData` / `zh_CN`
- manifest: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/manifest.json`
- manifest SHA256: `2db7c5182850758338081e43d819fb7677debb7ae843ab4597caece8f29018ff`
- 五表逐文件 SHA256、来源 URL 中 commit 与 manifest 一致性均已检查；本地哈希不能证明源站和客户端一致。
- JSON 引用格式为 `表名#/JSON/Pointer`（RFC 6901）；表名对应以下文件，不执行下载内容。

- **character**: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/character.json`
  - SHA256: `e8f42a2dd5c5e72ec3fc7282ee7c0d06aadb5ccdfb2c0b63dd6da55de6c17ba5`
  - 来源: https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad/zh_CN/gamedata/excel/character_table.json
- **skill**: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/skill.json`
  - SHA256: `df32d6f6fe95fb543f08afa93a293224e8d6ae72c13f40053f5186029b2144c6`
  - 来源: https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad/zh_CN/gamedata/excel/skill_table.json
- **uniequip**: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/uniequip.json`
  - SHA256: `c436d9ca672c8e8c3926d0ccbd496f7591004baf944f8cb47458572f4eaa8590`
  - 来源: https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad/zh_CN/gamedata/excel/uniequip_table.json
- **battle_equip**: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/battle_equip.json`
  - SHA256: `991ce1a8cd76682704b7e95fb71de8c726fd9ff62038a2da31b8a3870dc48055`
  - 来源: https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad/zh_CN/gamedata/excel/battle_equip_table.json
- **range**: `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/range.json`
  - SHA256: `4d974598394630a1ad465b954321254397f514c7fb26cba944d320ac18b874d0`
  - 来源: https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad/zh_CN/gamedata/excel/range_table.json
- commit.response.json 哈希与 sha 字段已验证: `37b65817f88e667f0d56723b50a9618df827a4544a7ad392d5c267c02f1482b3`

### 已有 manifest 选择记录

- `E:/project/arkskill/runs/2026-10-30-H9-6/gamedata-battle/manifest.json`: commit=`fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad`；status=`retrieved_not_simulated`；列有所需五表=False；选中=False。未选快照不宣称文件哈希已校验。
- `E:/project/arkskill/runs/2026-10-30-H9-6/gamedata-extra/manifest.json`: commit=`fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad`；status=`failed`；列有所需五表=False；选中=False。未选快照不宣称文件哈希已校验。
- `E:/project/arkskill/runs/2026-10-30-source-validation/gamedata/manifest.json`: commit=`fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad`；status=`retrieved_not_simulated`；列有所需五表=True；选中=True。未选快照不宣称文件哈希已校验。

## 数量

```json
{
  "caster_entries": 64,
  "caster_classifications": {
    "operator_config": 60,
    "unobtainable_char_config": 4
  },
  "referenced_non_caster_units": 7,
  "caster_skill_bindings": 141,
  "caster_skill_level_refs": 1401,
  "caster_training_refs": 414,
  "caster_module_records": 134,
  "caster_association_confirmed_module_records": 130,
  "caster_unconfirmed_module_records": 4,
  "caster_special_module_records": 3,
  "caster_modules_by_type": {
    "ADVANCED": 76,
    "INITIAL": 58
  },
  "caster_module_battle_phases": 228,
  "reference_edges": 786,
  "unresolved_reference_edges": 4,
  "local_gap_count": 29
}
```

## 全局缺口（适用于每行）

- `not_activity_baseline`: 仅既有仓库 commit 快照；未核对当前客户端、活动版本、热更新或资源适配，不能代表弹雨活动基线。
- `availability_not_audited`: 干员/技能/模组解锁、日期、正式实装及活动可用性均未核对；isNotObtainable=false 不证明正式可用。
- `semantics_code_live_not_audited`: 只取得配置；语义、模型代码支持与实机状态均未审计。字段存在不等于理解、实现或验证。
- `runtime_dependencies_not_closed`: 仅追踪所选五表中的显式单位/技能/范围/模组引用；动作、弹体、状态、资源、脚本及隐式生成单位未闭包。无显式派生引用不证明无派生行为。
- `progression_mapping_not_audited`: 技能 levels 与 allSkillLvlup/levelUpCostCond 分别按原始索引列出；不按稀有度裁剪，不推断训练项到等级的运行映射或最高可用专精。
- `no_loadout_selected`: 列出所有配置候选，未选择技能或模组、未叠加候选天赋/模组；未证明任一配置在目标场景合法。

分类仅采用 ID 前缀、profession、isNotObtainable；token/trap 不混入干员，char_* 且不可获得的配置单列，未自行决定其课题可用性。最高 phase 只表示 phases 最大数组索引。

## 全 CASTER 条目逐行总表

| ID / 名称 | 配置分类 | 子职业 / rarity | 最高 phase索引 / maxLevel | 技能等级及训练配置 | 模组及 battle阶段 | 显式派生目标 | 缺口 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| char_002_amiya / 阿米娅 | operator_config | corecaster / TIER_5 | 2 / 80 | S1 skcom_magic_rage[3]: levels=10,训练项=3; S2 skchr_amiya_2: levels=10,训练项=3; S3 skchr_amiya_3: levels=10,训练项=3 | uniequip_001_amiya [INITIAL] stages=[]; uniequip_001_amiya2 [INITIAL] stages=[]; uniequip_001_amiya3 [INITIAL] stages=[]; uniequip_002_amiya [ADVANCED] stages=[1, 2, 3]; uniequip_002_amiya2 [ADVANCED] stages=[1, 2, 3]; uniequip_002_amiya3 [ADVANCED] stages=[1, 2, 3] | char_1001_amiya2; char_1037_amiya3 | 全局6项; missing_reference; module_association_unconfirmed |
| char_009_12fce / 12F | operator_config | splashcaster / TIER_2 | 0 / 30 | skills=[]（无技能绑定） | 无显式关联 | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_1011_lava2 / 炎狱炎熔 | operator_config | splashcaster / TIER_5 | 2 / 80 | S1 skchr_lava2_1: levels=10,训练项=3; S2 skchr_lava2_2: levels=10,训练项=3 | uniequip_001_lava2 [INITIAL] stages=[]; uniequip_002_lava2 [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_1038_whitw2 / 荒芜拉普兰德 | operator_config | funnel / TIER_6 | 2 / 90 | S1 skchr_whitw2_1: levels=10,训练项=3; S2 skchr_whitw2_2: levels=10,训练项=3; S3 skchr_whitw2_3: levels=10,训练项=3 | uniequip_001_whitw2 [INITIAL] stages=[]; uniequip_002_whitw2 [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_1040_blaze2 / 烛煌 | operator_config | primcaster / TIER_6 | 2 / 90 | S1 skchr_blaze2_1: levels=10,训练项=3; S2 skchr_blaze2_2: levels=10,训练项=3; S3 skchr_blaze2_3: levels=10,训练项=3 | uniequip_001_blaze2 [INITIAL] stages=[]; uniequip_002_blaze2 [ADVANCED] stages=[1, 2, 3]; uniequip_003_blaze2 [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_1046_sbell2 / 圣聆初雪 | operator_config | phalanx / TIER_6 | 2 / 90 | S1 skchr_sbell2_1: levels=10,训练项=3; S2 skchr_sbell2_2: levels=10,训练项=3; S3 skchr_sbell2_3: levels=10,训练项=3 | uniequip_001_sbell2 [INITIAL] stages=[]; uniequip_002_sbell2 [ADVANCED] stages=[1, 2, 3] | token_10058_sbell2_icetgt | 全局6项；无额外表内缺口 |
| char_109_fmout / 远山 | operator_config | splashcaster / TIER_4 | 2 / 70 | S1 skcom_magic_rage[2]: levels=10,训练项=3; S2 skchr_fmout_2: levels=10,训练项=3 | uniequip_001_fmout [INITIAL] stages=[]; uniequip_002_fmout [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_121_lava / 炎熔 | operator_config | splashcaster / TIER_3 | 1 / 55 | S1 skcom_magic_rage[1]: levels=7,训练项=0 | 无显式关联 | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_134_ifrit / 伊芙利特 | operator_config | blastcaster / TIER_6 | 2 / 90 | S1 skchr_ifrit_1: levels=10,训练项=3; S2 skchr_ifrit_2: levels=10,训练项=3; S3 skchr_ifrit_3: levels=10,训练项=3 | uniequip_001_ifrit [INITIAL] stages=[]; uniequip_002_ifrit [ADVANCED] stages=[1, 2, 3]; uniequip_003_ifrit [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_135_halo / 星源 | operator_config | chain / TIER_5 | 2 / 80 | S1 skchr_halo_1: levels=10,训练项=3; S2 skchr_halo_2: levels=10,训练项=3 | uniequip_001_halo [INITIAL] stages=[]; uniequip_002_halo [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_141_nights / 夜烟 | operator_config | corecaster / TIER_4 | 2 / 70 | S1 skcom_atk_up[2]: levels=10,训练项=3; S2 skchr_nights_2: levels=10,训练项=3 | uniequip_001_nights [INITIAL] stages=[]; uniequip_002_nights [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_164_nightm / 夜魔 | operator_config | corecaster / TIER_5 | 2 / 80 | S1 skchr_nightm_1: levels=10,训练项=3; S2 skchr_nightm_2: levels=10,训练项=3 | uniequip_001_nightm [INITIAL] stages=[]; uniequip_002_nightm [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_166_skfire / 天火 | operator_config | splashcaster / TIER_5 | 2 / 80 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_skfire_2: levels=10,训练项=3 | uniequip_001_skfire [INITIAL] stages=[]; uniequip_002_skfire [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_180_amgoat / 艾雅法拉 | operator_config | corecaster / TIER_6 | 2 / 90 | S1 skchr_amgoat_1: levels=10,训练项=3; S2 skchr_amgoat_2: levels=10,训练项=3; S3 skchr_amgoat_3: levels=10,训练项=3 | uniequip_001_amgoat [INITIAL] stages=[]; uniequip_002_amgoat [ADVANCED] stages=[1, 2, 3]; uniequip_003_amgoat [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_2013_cerber / 刻俄柏 | operator_config | corecaster / TIER_6 | 2 / 90 | S1 skchr_cerber_1: levels=10,训练项=3; S2 skchr_cerber_2: levels=10,训练项=3; S3 skchr_cerber_3: levels=10,训练项=3 | uniequip_001_cerber [INITIAL] stages=[]; uniequip_002_cerber [ADVANCED] stages=[1, 2, 3]; uniequip_003_cerber [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_2015_dusk / 夕 | operator_config | splashcaster / TIER_6 | 2 / 90 | S1 skchr_dusk_1: levels=10,训练项=3; S2 skchr_dusk_2: levels=10,训练项=3; S3 skchr_dusk_3: levels=10,训练项=3 | uniequip_001_dusk [INITIAL] stages=[]; uniequip_002_dusk [ADVANCED] stages=[1, 2, 3]; uniequip_003_dusk [ADVANCED] stages=[1, 2, 3]; uniequip_004_dusk [ADVANCED] stages=[1, 2, 3] | token_10015_dusk_drgn | 全局6项; special_module_scope_not_audited |
| char_210_stward / 史都华德 | operator_config | corecaster / TIER_3 | 1 / 55 | S1 skchr_stward_1: levels=7,训练项=0 | 无显式关联 | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_213_mostma / 莫斯提马 | operator_config | splashcaster / TIER_6 | 2 / 90 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_mostma_2: levels=10,训练项=3; S3 skchr_mostma_3: levels=10,训练项=3 | uniequip_001_mostma [INITIAL] stages=[]; uniequip_002_mostma [ADVANCED] stages=[1, 2, 3]; uniequip_003_mostma [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_253_greyy / 格雷伊 | operator_config | splashcaster / TIER_4 | 2 / 70 | S1 skcom_magic_rage[2]: levels=10,训练项=3; S2 skchr_greyy_2: levels=10,训练项=3 | uniequip_001_greyy [INITIAL] stages=[]; uniequip_002_greyy [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_297_hamoni / 和弦 | operator_config | mystic / TIER_5 | 2 / 80 | S1 skchr_hamoni_1: levels=10,训练项=3; S2 skchr_hamoni_2: levels=10,训练项=3 | uniequip_001_hamoni [INITIAL] stages=[]; uniequip_002_hamoni [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_306_leizi / 惊蛰 | operator_config | chain / TIER_5 | 2 / 80 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_leizi_2: levels=10,训练项=3 | uniequip_001_leizi [INITIAL] stages=[]; uniequip_002_leizi [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_328_cammou / 卡达 | operator_config | funnel / TIER_4 | 2 / 70 | S1 skcom_atk_up[2]: levels=10,训练项=3; S2 skchr_cammou_2: levels=10,训练项=3 | uniequip_001_cammou [INITIAL] stages=[]; uniequip_002_cammou [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_338_iris / 爱丽丝 | operator_config | mystic / TIER_5 | 2 / 80 | S1 skchr_iris_1: levels=10,训练项=3; S2 skchr_iris_2: levels=10,训练项=3 | uniequip_001_iris [INITIAL] stages=[]; uniequip_002_iris [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_341_sntlla / 寒檀 | operator_config | splashcaster / TIER_5 | 2 / 80 | S1 skcom_quickattack[3]: levels=10,训练项=3; S2 skchr_sntlla_2: levels=10,训练项=3 | uniequip_001_sntlla [INITIAL] stages=[]; uniequip_002_sntlla [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_344_beewax / 蜜蜡 | operator_config | phalanx / TIER_5 | 2 / 80 | S1 skchr_beewax_1: levels=10,训练项=3; S2 skchr_beewax_2: levels=10,训练项=3 | uniequip_001_beewax [INITIAL] stages=[]; uniequip_002_beewax [ADVANCED] stages=[1, 2, 3] | token_10011_beewax_oblisk | 全局6项；无额外表内缺口 |
| char_373_lionhd / 莱恩哈特 | operator_config | splashcaster / TIER_5 | 2 / 80 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_lionhd_2: levels=10,训练项=3 | uniequip_001_lionhd [INITIAL] stages=[]; uniequip_002_lionhd [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_377_gdglow / 澄闪 | operator_config | funnel / TIER_6 | 2 / 90 | S1 skchr_gdglow_1: levels=10,训练项=3; S2 skchr_gdglow_2: levels=10,训练项=3; S3 skchr_gdglow_3: levels=10,训练项=3 | uniequip_001_gdglow [INITIAL] stages=[]; uniequip_002_gdglow [ADVANCED] stages=[1, 2, 3]; uniequip_003_gdglow [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_388_mint / 薄绿 | operator_config | phalanx / TIER_5 | 2 / 80 | S1 skchr_mint_1: levels=10,训练项=3; S2 skchr_mint_2: levels=10,训练项=3 | uniequip_001_mint [INITIAL] stages=[]; uniequip_002_mint [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4004_pudd / 布丁 | operator_config | chain / TIER_4 | 2 / 70 | S1 skcom_magic_rage[2]: levels=10,训练项=3; S2 skchr_pudd_2: levels=10,训练项=3 | uniequip_001_pudd [INITIAL] stages=[]; uniequip_002_pudd [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4013_kjera / 耶拉 | operator_config | funnel / TIER_5 | 2 / 80 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_kjera_2: levels=10,训练项=3 | uniequip_001_kjera [INITIAL] stages=[]; uniequip_002_kjera [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4027_heyak / 霍尔海雅 | operator_config | corecaster / TIER_6 | 2 / 90 | S1 skchr_heyak_1: levels=10,训练项=3; S2 skchr_heyak_2: levels=10,训练项=3; S3 skchr_heyak_3: levels=10,训练项=3 | uniequip_001_heyak [INITIAL] stages=[]; uniequip_002_heyak [ADVANCED] stages=[1, 2, 3]; uniequip_003_heyak [ADVANCED] stages=[1, 2, 3]; uniequip_004_heyak [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项; special_module_scope_not_audited |
| char_4031_liesel / 复奏 | operator_config | splashcaster / TIER_5 | 2 / 80 | S1 skchr_liesel_1: levels=10,训练项=3; S2 skchr_liesel_2: levels=10,训练项=3 | uniequip_001_liesel [INITIAL] stages=[]; uniequip_002_liesel [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4040_rockr / 洛洛 | operator_config | funnel / TIER_5 | 2 / 80 | S1 skcom_magic_rage[3]: levels=10,训练项=3; S2 skchr_rockr_2: levels=10,训练项=3 | uniequip_001_rockr [INITIAL] stages=[]; uniequip_002_rockr [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4046_ebnhlz / 黑键 | operator_config | mystic / TIER_6 | 2 / 90 | S1 skchr_ebnhlz_1: levels=10,训练项=3; S2 skchr_ebnhlz_2: levels=10,训练项=3; S3 skchr_ebnhlz_3: levels=10,训练项=3 | uniequip_001_ebnhlz [INITIAL] stages=[]; uniequip_002_ebnhlz [ADVANCED] stages=[1, 2, 3]; uniequip_003_ebnhlz [ADVANCED] stages=[1, 2, 3]; uniequip_004_ebnhlz [ADVANCED] stages=[1, 2, 3] | token_10024_ebnhlz_rcube | 全局6项；无额外表内缺口 |
| char_4051_akkord / 协律 | operator_config | blastcaster / TIER_4 | 2 / 70 | S1 skchr_akkord_1: levels=10,训练项=3; S2 skchr_akkord_2: levels=10,训练项=3 | uniequip_001_akkord [INITIAL] stages=[]; uniequip_002_akkord [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4054_malist / 至简 | operator_config | funnel / TIER_5 | 2 / 80 | S1 skcom_quickattack[3]: levels=10,训练项=3; S2 skchr_malist_2: levels=10,训练项=3 | uniequip_001_malist [INITIAL] stages=[]; uniequip_002_malist [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_405_absin / 苦艾 | operator_config | corecaster / TIER_5 | 2 / 80 | S1 skchr_absin_1: levels=10,训练项=3; S2 skchr_absin_2: levels=10,训练项=3 | uniequip_001_absin [INITIAL] stages=[]; uniequip_002_absin [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4080_lin / 林 | operator_config | phalanx / TIER_6 | 2 / 90 | S1 skchr_lin_1: levels=10,训练项=3; S2 skchr_lin_2: levels=10,训练项=3; S3 skchr_lin_3: levels=10,训练项=3 | uniequip_001_lin [INITIAL] stages=[]; uniequip_002_lin [ADVANCED] stages=[1, 2, 3]; uniequip_003_lin [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4081_warmy / 温米 | operator_config | primcaster / TIER_5 | 2 / 80 | S1 skchr_warmy_1: levels=10,训练项=3; S2 skchr_warmy_2: levels=10,训练项=3 | uniequip_001_warmy [INITIAL] stages=[]; uniequip_002_warmy [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4110_delphn / 戴菲恩 | operator_config | mystic / TIER_5 | 2 / 80 | S1 skchr_delphn_1: levels=10,训练项=3; S2 skchr_delphn_2: levels=10,训练项=3 | uniequip_001_delphn [INITIAL] stages=[]; uniequip_002_delphn [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_411_tomimi / 特米米 | operator_config | corecaster / TIER_5 | 2 / 80 | S1 skchr_tomimi_1: levels=10,训练项=3; S2 skchr_tomimi_2: levels=10,训练项=3 | uniequip_001_tomimi [INITIAL] stages=[]; uniequip_002_tomimi [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4133_logos / 逻各斯 | operator_config | corecaster / TIER_6 | 2 / 90 | S1 skchr_logos_1: levels=10,训练项=3; S2 skchr_logos_2: levels=10,训练项=3; S3 skchr_logos_3: levels=10,训练项=3 | uniequip_001_logos [INITIAL] stages=[]; uniequip_002_logos [ADVANCED] stages=[1, 2, 3]; uniequip_003_logos [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4141_marcil / 玛露西尔 | operator_config | splashcaster / TIER_6 | 2 / 90 | S1 skchr_marcil_1: levels=10,训练项=3; S2 skchr_marcil_2: levels=10,训练项=3; S3 skchr_marcil_3: levels=10,训练项=3 | uniequip_001_marcil [INITIAL] stages=[]; uniequip_002_marcil [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4146_nymph / 妮芙 | operator_config | primcaster / TIER_6 | 2 / 90 | S1 skchr_nymph_1: levels=10,训练项=3; S2 skchr_nymph_2: levels=10,训练项=3; S3 skchr_nymph_3: levels=10,训练项=3 | uniequip_001_nymph [INITIAL] stages=[]; uniequip_002_nymph [ADVANCED] stages=[1, 2, 3]; uniequip_003_nymph [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4164_tecno / 特克诺 | operator_config | soulcaster / TIER_5 | 2 / 80 | S1 skchr_tecno_1: levels=10,训练项=3; S2 skchr_tecno_2: levels=10,训练项=3 | uniequip_001_tecno [INITIAL] stages=[]; uniequip_002_tecno [ADVANCED] stages=[1, 2, 3] | token_10042_tecno_puppet | 全局6项；无额外表内缺口 |
| char_4198_christ / Miss.Christine | operator_config | primcaster / TIER_5 | 2 / 80 | S1 skchr_christ_1: levels=10,训练项=3; S2 skchr_christ_2: levels=10,训练项=3 | uniequip_001_christ [INITIAL] stages=[]; uniequip_002_christ [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4204_mantra / 真言 | operator_config | primcaster / TIER_6 | 2 / 90 | S1 skchr_mantra_1: levels=10,训练项=3; S2 skchr_mantra_2: levels=10,训练项=3; S3 skchr_mantra_3: levels=10,训练项=3 | uniequip_001_mantra [INITIAL] stages=[]; uniequip_002_mantra [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4226_veen / 维伊 | operator_config | mystic / TIER_6 | 2 / 90 | S1 skchr_veen_1: levels=10,训练项=3; S2 skchr_veen_2: levels=10,训练项=3; S3 skchr_veen_3: levels=10,训练项=3 | uniequip_001_veen [INITIAL] stages=[]; uniequip_002_veen [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4227_gallus / GALLUS² | operator_config | corecaster / TIER_1 | 0 / 30 | skills=[]（无技能绑定） | 无显式关联 | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_4229_aphris / 谬因 | operator_config | blastcaster / TIER_6 | 2 / 90 | S1 skchr_aphris_1: levels=10,训练项=3; S2 skchr_aphris_2: levels=10,训练项=3; S3 skchr_aphris_3: levels=10,训练项=3 | uniequip_001_aphris [INITIAL] stages=[]; uniequip_002_aphris [ADVANCED] stages=[1, 2, 3] | token_10070_aphris_pc | 全局6项；无额外表内缺口 |
| char_4236_tmslot / 时隙 | operator_config | funnel / TIER_5 | 2 / 80 | S1 skcom_atk_up[3]: levels=10,训练项=3; S2 skchr_tmslot_2: levels=10,训练项=3 | uniequip_001_tmslot [INITIAL] stages=[]; uniequip_002_tmslot [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_426_billro / 卡涅利安 | operator_config | phalanx / TIER_6 | 2 / 90 | S1 skchr_billro_1: levels=10,训练项=3; S2 skchr_billro_2: levels=10,训练项=3; S3 skchr_billro_3: levels=10,训练项=3 | uniequip_001_billro [INITIAL] stages=[]; uniequip_002_billro [ADVANCED] stages=[1, 2, 3]; uniequip_003_billro [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_446_aroma / 阿罗玛 | operator_config | blastcaster / TIER_5 | 2 / 80 | S1 skchr_aroma_1: levels=10,训练项=3; S2 skchr_aroma_2: levels=10,训练项=3 | uniequip_001_aroma [INITIAL] stages=[]; uniequip_002_aroma [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_450_necras / 死芒 | operator_config | soulcaster / TIER_6 | 2 / 90 | S1 skchr_necras_1: levels=10,训练项=3; S2 skchr_necras_2: levels=10,训练项=3; S3 skchr_necras_3: levels=10,训练项=3 | uniequip_001_necras [INITIAL] stages=[]; uniequip_002_necras [ADVANCED] stages=[1, 2, 3] | token_10043_necras_skeltn | 全局6项；无额外表内缺口 |
| char_466_qanik / 雪绒 | operator_config | corecaster / TIER_5 | 2 / 80 | S1 skchr_qanik_1: levels=10,训练项=3; S2 skchr_qanik_2: levels=10,训练项=3 | uniequip_001_qanik [INITIAL] stages=[]; uniequip_002_qanik [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_469_indigo / 深靛 | operator_config | mystic / TIER_4 | 2 / 70 | S1 skchr_indigo_1: levels=10,训练项=3; S2 skchr_indigo_2: levels=10,训练项=3 | uniequip_001_indigo [INITIAL] stages=[]; uniequip_002_indigo [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_472_pasngr / 异客 | operator_config | chain / TIER_6 | 2 / 90 | S1 skchr_pasngr_1: levels=10,训练项=3; S2 skchr_pasngr_2: levels=10,训练项=3; S3 skchr_pasngr_3: levels=10,训练项=3 | uniequip_001_pasngr [INITIAL] stages=[]; uniequip_002_pasngr [ADVANCED] stages=[1, 2, 3]; uniequip_003_pasngr [ADVANCED] stages=[1, 2, 3]; uniequip_004_pasngr [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项; special_module_scope_not_audited |
| char_489_serum / 蚀清 | operator_config | blastcaster / TIER_5 | 2 / 80 | S1 skchr_serum_1: levels=10,训练项=3; S2 skchr_serum_2: levels=10,训练项=3 | uniequip_001_serum [INITIAL] stages=[]; uniequip_002_serum [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_499_kaitou / 折光 | operator_config | primcaster / TIER_5 | 2 / 80 | S1 skchr_kaitou_1: levels=10,训练项=3; S2 skchr_kaitou_2: levels=10,训练项=3 | uniequip_001_kaitou [INITIAL] stages=[]; uniequip_002_kaitou [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_501_durin / 杜林 | operator_config | corecaster / TIER_2 | 0 / 30 | skills=[]（无技能绑定） | 无显式关联 | 未见（不代表无派生行为） | 全局6项；无额外表内缺口 |
| char_505_rcast / 预备干员-术师 | unobtainable_char_config | corecaster / TIER_3 | 1 / 55 | skills=[]（无技能绑定） | 无显式关联 | 未见（不代表无派生行为） | 全局6项; unobtainable_char_scope_unresolved |
| char_509_acast / Pith | unobtainable_char_config | splashcaster / TIER_5 | 2 / 80 | S1 skchr_acast_1: levels=10,训练项=3 | 无显式关联 | 未见（不代表无派生行为） | 全局6项; unobtainable_char_scope_unresolved |
| char_604_ccast / 预备干员-术师 | unobtainable_char_config | corecaster / TIER_4 | 2 / 70 | S1 skcom_magic_rage[1]: levels=7,训练项=0; S2 skcom_magic_rage[2]: levels=10,训练项=3; S3 skcom_magic_rage[3]: levels=10,训练项=3 | 无显式关联 | 未见（不代表无派生行为） | 全局6项; unobtainable_char_scope_unresolved |
| char_612_accast / Pith | unobtainable_char_config | splashcaster / TIER_6 | 2 / 90 | S1 skchr_accast_1: levels=10,训练项=3; S2 skchr_accast_2: levels=10,训练项=3; S3 skchr_accast_3: levels=10,训练项=3 | uniequip_001_accast [INITIAL] stages=[]; uniequip_002_accast [ADVANCED] stages=[1, 2, 3] | 未见（不代表无派生行为） | 全局6项; unobtainable_char_scope_unresolved |

## 逐单位可追溯配置引用

### 阿米娅 — `char_002_amiya`

- 配置: `character#/char_002_amiya`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_002_amiya/phases/0`; index=1 maxLevel=70 `character#/char_002_amiya/phases/1`; index=2 maxLevel=80 `character#/char_002_amiya/phases/2`
- displayTokenDict: `character#/char_002_amiya/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_002_amiya/allSkillLvlup/0`, `character#/char_002_amiya/allSkillLvlup/1`, `character#/char_002_amiya/allSkillLvlup/2`, `character#/char_002_amiya/allSkillLvlup/3`, `character#/char_002_amiya/allSkillLvlup/4`, `character#/char_002_amiya/allSkillLvlup/5`
- **S1 `skcom_magic_rage[3]`** 绑定 `character#/char_002_amiya/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[3]/levels/0`; #2 `skill#/skcom_magic_rage[3]/levels/1`; #3 `skill#/skcom_magic_rage[3]/levels/2`; #4 `skill#/skcom_magic_rage[3]/levels/3`; #5 `skill#/skcom_magic_rage[3]/levels/4`; #6 `skill#/skcom_magic_rage[3]/levels/5`; #7 `skill#/skcom_magic_rage[3]/levels/6`; #8 `skill#/skcom_magic_rage[3]/levels/7`; #9 `skill#/skcom_magic_rage[3]/levels/8`; #10 `skill#/skcom_magic_rage[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_002_amiya/skills/0/levelUpCostCond/0`; #2 `character#/char_002_amiya/skills/0/levelUpCostCond/1`; #3 `character#/char_002_amiya/skills/0/levelUpCostCond/2`
- **S2 `skchr_amiya_2`** 绑定 `character#/char_002_amiya/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_amiya_2/levels/0`; #2 `skill#/skchr_amiya_2/levels/1`; #3 `skill#/skchr_amiya_2/levels/2`; #4 `skill#/skchr_amiya_2/levels/3`; #5 `skill#/skchr_amiya_2/levels/4`; #6 `skill#/skchr_amiya_2/levels/5`; #7 `skill#/skchr_amiya_2/levels/6`; #8 `skill#/skchr_amiya_2/levels/7`; #9 `skill#/skchr_amiya_2/levels/8`; #10 `skill#/skchr_amiya_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_002_amiya/skills/1/levelUpCostCond/0`; #2 `character#/char_002_amiya/skills/1/levelUpCostCond/1`; #3 `character#/char_002_amiya/skills/1/levelUpCostCond/2`
- **S3 `skchr_amiya_3`** 绑定 `character#/char_002_amiya/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_amiya_3/levels/0`; #2 `skill#/skchr_amiya_3/levels/1`; #3 `skill#/skchr_amiya_3/levels/2`; #4 `skill#/skchr_amiya_3/levels/3`; #5 `skill#/skchr_amiya_3/levels/4`; #6 `skill#/skchr_amiya_3/levels/5`; #7 `skill#/skchr_amiya_3/levels/6`; #8 `skill#/skchr_amiya_3/levels/7`; #9 `skill#/skchr_amiya_3/levels/8`; #10 `skill#/skchr_amiya_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_002_amiya/skills/2/levelUpCostCond/0`; #2 `character#/char_002_amiya/skills/2/levelUpCostCond/1`; #3 `character#/char_002_amiya/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_amiya` 阿米娅证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_amiya`
  - 索引来源: `uniequip#/charEquip/char_002_amiya/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_001_amiya2` 阿米娅证章（近卫）** type=`INITIAL`；索引归属确认候选=False；可用性未审计；`uniequip#/equipDict/uniequip_001_amiya2`
  - 索引来源: 未列入 charEquip
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1733371200`; uniEquipShowEnd=`1737518400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_001_amiya3` 阿米娅证章（医疗）** type=`INITIAL`；索引归属确认候选=False；可用性未审计；`uniequip#/equipDict/uniequip_001_amiya3`
  - 索引来源: 未列入 charEquip
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1717560000`; uniEquipShowEnd=`1720497600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_amiya` DWDB-221E** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_amiya`
  - 索引来源: `uniequip#/charEquip/char_002_amiya/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_amiya/phases/0`; 阶段 2: `battle_equip#/uniequip_002_amiya/phases/1`; 阶段 3: `battle_equip#/uniequip_002_amiya/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_amiya2` 待调弦的怒火** type=`ADVANCED`；索引归属确认候选=False；可用性未审计；`uniequip#/equipDict/uniequip_002_amiya2`
  - 索引来源: 未列入 charEquip
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_amiya2/phases/0`; 阶段 2: `battle_equip#/uniequip_002_amiya2/phases/1`; 阶段 3: `battle_equip#/uniequip_002_amiya2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1733371200`; uniEquipShowEnd=`1737518400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_amiya3` 带有灼痕的裙子** type=`ADVANCED`；索引归属确认候选=False；可用性未审计；`uniequip#/equipDict/uniequip_002_amiya3`
  - 索引来源: 未列入 charEquip
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_amiya3/phases/0`; 阶段 2: `battle_equip#/uniequip_002_amiya3/phases/1`; 阶段 3: `battle_equip#/uniequip_002_amiya3/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1717560000`; uniEquipShowEnd=`1720497600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_002_amiya/talents` status=present；候选分别引用、不合并: `character#/char_002_amiya/talents/0/candidates/0`, `character#/char_002_amiya/talents/0/candidates/1`, `character#/char_002_amiya/talents/0/candidates/2`
- trait: `character#/char_002_amiya/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_002_amiya/description`
- 派生/单位引用 [template_unit_id_string]: `uniequip#/equipDict/uniequip_001_amiya2/tmplId` → `character#/char_1001_amiya2` [missing_or_invalid_target]
- 派生/单位引用 [template_unit_id_string]: `uniequip#/equipDict/uniequip_001_amiya3/tmplId` → `character#/char_1037_amiya3` [missing_or_invalid_target]
- 派生/单位引用 [template_unit_id_string]: `uniequip#/equipDict/uniequip_002_amiya2/tmplId` → `character#/char_1001_amiya2` [missing_or_invalid_target]
- 派生/单位引用 [template_unit_id_string]: `uniequip#/equipDict/uniequip_002_amiya3/tmplId` → `character#/char_1037_amiya3` [missing_or_invalid_target]
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `module_association_unconfirmed`: `uniequip#/equipDict/uniequip_001_amiya2` — charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- 缺口 `missing_reference`: `uniequip#/equipDict/uniequip_001_amiya2/tmplId` — character#char_1001_amiya2 未找到有效对象。
- 缺口 `module_association_unconfirmed`: `uniequip#/equipDict/uniequip_001_amiya3` — charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- 缺口 `missing_reference`: `uniequip#/equipDict/uniequip_001_amiya3/tmplId` — character#char_1037_amiya3 未找到有效对象。
- 缺口 `module_association_unconfirmed`: `uniequip#/equipDict/uniequip_002_amiya2` — charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- 缺口 `missing_reference`: `uniequip#/equipDict/uniequip_002_amiya2/tmplId` — character#char_1001_amiya2 未找到有效对象。
- 缺口 `module_association_unconfirmed`: `uniequip#/equipDict/uniequip_002_amiya3` — charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- 缺口 `missing_reference`: `uniequip#/equipDict/uniequip_002_amiya3/tmplId` — character#char_1037_amiya3 未找到有效对象。

### 12F — `char_009_12fce`

- 配置: `character#/char_009_12fce`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_2`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=30 `character#/char_009_12fce/phases/0`
- displayTokenDict: `character#/char_009_12fce/displayTokenDict` = `None`
- 共用技能升级项: 空列表/缺失见缺口
- 技能绑定: 无；不补造技能或专精。
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_009_12fce/talents` status=present；候选分别引用、不合并: `character#/char_009_12fce/talents/0/candidates/0`
- trait: `character#/char_009_12fce/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_009_12fce/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 1 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 炎狱炎熔 — `char_1011_lava2`

- 配置: `character#/char_1011_lava2`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_1011_lava2/phases/0`; index=1 maxLevel=70 `character#/char_1011_lava2/phases/1`; index=2 maxLevel=80 `character#/char_1011_lava2/phases/2`
- displayTokenDict: `character#/char_1011_lava2/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_1011_lava2/allSkillLvlup/0`, `character#/char_1011_lava2/allSkillLvlup/1`, `character#/char_1011_lava2/allSkillLvlup/2`, `character#/char_1011_lava2/allSkillLvlup/3`, `character#/char_1011_lava2/allSkillLvlup/4`, `character#/char_1011_lava2/allSkillLvlup/5`
- **S1 `skchr_lava2_1`** 绑定 `character#/char_1011_lava2/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_lava2_1/levels/0`; #2 `skill#/skchr_lava2_1/levels/1`; #3 `skill#/skchr_lava2_1/levels/2`; #4 `skill#/skchr_lava2_1/levels/3`; #5 `skill#/skchr_lava2_1/levels/4`; #6 `skill#/skchr_lava2_1/levels/5`; #7 `skill#/skchr_lava2_1/levels/6`; #8 `skill#/skchr_lava2_1/levels/7`; #9 `skill#/skchr_lava2_1/levels/8`; #10 `skill#/skchr_lava2_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1011_lava2/skills/0/levelUpCostCond/0`; #2 `character#/char_1011_lava2/skills/0/levelUpCostCond/1`; #3 `character#/char_1011_lava2/skills/0/levelUpCostCond/2`
- **S2 `skchr_lava2_2`** 绑定 `character#/char_1011_lava2/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_lava2_2/levels/0`; #2 `skill#/skchr_lava2_2/levels/1`; #3 `skill#/skchr_lava2_2/levels/2`; #4 `skill#/skchr_lava2_2/levels/3`; #5 `skill#/skchr_lava2_2/levels/4`; #6 `skill#/skchr_lava2_2/levels/5`; #7 `skill#/skchr_lava2_2/levels/6`; #8 `skill#/skchr_lava2_2/levels/7`; #9 `skill#/skchr_lava2_2/levels/8`; #10 `skill#/skchr_lava2_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1011_lava2/skills/1/levelUpCostCond/0`; #2 `character#/char_1011_lava2/skills/1/levelUpCostCond/1`; #3 `character#/char_1011_lava2/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_lava2` 炎狱炎熔证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_lava2`
  - 索引来源: `uniequip#/charEquip/char_1011_lava2/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_lava2` 萨卡兹的刀** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_lava2`
  - 索引来源: `uniequip#/charEquip/char_1011_lava2/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_lava2/phases/0`; 阶段 2: `battle_equip#/uniequip_002_lava2/phases/1`; 阶段 3: `battle_equip#/uniequip_002_lava2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_1011_lava2/talents` status=present；候选分别引用、不合并: `character#/char_1011_lava2/talents/0/candidates/0`, `character#/char_1011_lava2/talents/0/candidates/1`, `character#/char_1011_lava2/talents/0/candidates/2`, `character#/char_1011_lava2/talents/0/candidates/3`
- trait: `character#/char_1011_lava2/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_1011_lava2/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 6 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 荒芜拉普兰德 — `char_1038_whitw2`

- 配置: `character#/char_1038_whitw2`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_1038_whitw2/phases/0`; index=1 maxLevel=80 `character#/char_1038_whitw2/phases/1`; index=2 maxLevel=90 `character#/char_1038_whitw2/phases/2`
- displayTokenDict: `character#/char_1038_whitw2/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_1038_whitw2/allSkillLvlup/0`, `character#/char_1038_whitw2/allSkillLvlup/1`, `character#/char_1038_whitw2/allSkillLvlup/2`, `character#/char_1038_whitw2/allSkillLvlup/3`, `character#/char_1038_whitw2/allSkillLvlup/4`, `character#/char_1038_whitw2/allSkillLvlup/5`
- **S1 `skchr_whitw2_1`** 绑定 `character#/char_1038_whitw2/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_whitw2_1/levels/0`; #2 `skill#/skchr_whitw2_1/levels/1`; #3 `skill#/skchr_whitw2_1/levels/2`; #4 `skill#/skchr_whitw2_1/levels/3`; #5 `skill#/skchr_whitw2_1/levels/4`; #6 `skill#/skchr_whitw2_1/levels/5`; #7 `skill#/skchr_whitw2_1/levels/6`; #8 `skill#/skchr_whitw2_1/levels/7`; #9 `skill#/skchr_whitw2_1/levels/8`; #10 `skill#/skchr_whitw2_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1038_whitw2/skills/0/levelUpCostCond/0`; #2 `character#/char_1038_whitw2/skills/0/levelUpCostCond/1`; #3 `character#/char_1038_whitw2/skills/0/levelUpCostCond/2`
- **S2 `skchr_whitw2_2`** 绑定 `character#/char_1038_whitw2/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_whitw2_2/levels/0`; #2 `skill#/skchr_whitw2_2/levels/1`; #3 `skill#/skchr_whitw2_2/levels/2`; #4 `skill#/skchr_whitw2_2/levels/3`; #5 `skill#/skchr_whitw2_2/levels/4`; #6 `skill#/skchr_whitw2_2/levels/5`; #7 `skill#/skchr_whitw2_2/levels/6`; #8 `skill#/skchr_whitw2_2/levels/7`; #9 `skill#/skchr_whitw2_2/levels/8`; #10 `skill#/skchr_whitw2_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1038_whitw2/skills/1/levelUpCostCond/0`; #2 `character#/char_1038_whitw2/skills/1/levelUpCostCond/1`; #3 `character#/char_1038_whitw2/skills/1/levelUpCostCond/2`
- **S3 `skchr_whitw2_3`** 绑定 `character#/char_1038_whitw2/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_whitw2_3/levels/0`; #2 `skill#/skchr_whitw2_3/levels/1`; #3 `skill#/skchr_whitw2_3/levels/2`; #4 `skill#/skchr_whitw2_3/levels/3`; #5 `skill#/skchr_whitw2_3/levels/4`; #6 `skill#/skchr_whitw2_3/levels/5`; #7 `skill#/skchr_whitw2_3/levels/6`; #8 `skill#/skchr_whitw2_3/levels/7`; #9 `skill#/skchr_whitw2_3/levels/8`; #10 `skill#/skchr_whitw2_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1038_whitw2/skills/2/levelUpCostCond/0`; #2 `character#/char_1038_whitw2/skills/2/levelUpCostCond/1`; #3 `character#/char_1038_whitw2/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_whitw2` 荒芜拉普兰德证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_whitw2`
  - 索引来源: `uniequip#/charEquip/char_1038_whitw2/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1730433600`; uniEquipShowEnd=`1731657600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_whitw2` 狼时** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_whitw2`
  - 索引来源: `uniequip#/charEquip/char_1038_whitw2/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_whitw2/phases/0`; 阶段 2: `battle_equip#/uniequip_002_whitw2/phases/1`; 阶段 3: `battle_equip#/uniequip_002_whitw2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1730433600`; uniEquipShowEnd=`1731657600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_1038_whitw2/talents` status=present；候选分别引用、不合并: `character#/char_1038_whitw2/talents/0/candidates/0`, `character#/char_1038_whitw2/talents/0/candidates/1`, `character#/char_1038_whitw2/talents/0/candidates/2`, `character#/char_1038_whitw2/talents/0/candidates/3`, `character#/char_1038_whitw2/talents/1/candidates/0`, `character#/char_1038_whitw2/talents/1/candidates/1`, `character#/char_1038_whitw2/talents/2/candidates/0`, `character#/char_1038_whitw2/talents/3/candidates/0`
- trait: `character#/char_1038_whitw2/trait` status=present；候选分别引用、不合并: `character#/char_1038_whitw2/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_1038_whitw2/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 烛煌 — `char_1040_blaze2`

- 配置: `character#/char_1040_blaze2`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_1040_blaze2/phases/0`; index=1 maxLevel=80 `character#/char_1040_blaze2/phases/1`; index=2 maxLevel=90 `character#/char_1040_blaze2/phases/2`
- displayTokenDict: `character#/char_1040_blaze2/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_1040_blaze2/allSkillLvlup/0`, `character#/char_1040_blaze2/allSkillLvlup/1`, `character#/char_1040_blaze2/allSkillLvlup/2`, `character#/char_1040_blaze2/allSkillLvlup/3`, `character#/char_1040_blaze2/allSkillLvlup/4`, `character#/char_1040_blaze2/allSkillLvlup/5`
- **S1 `skchr_blaze2_1`** 绑定 `character#/char_1040_blaze2/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_blaze2_1/levels/0`; #2 `skill#/skchr_blaze2_1/levels/1`; #3 `skill#/skchr_blaze2_1/levels/2`; #4 `skill#/skchr_blaze2_1/levels/3`; #5 `skill#/skchr_blaze2_1/levels/4`; #6 `skill#/skchr_blaze2_1/levels/5`; #7 `skill#/skchr_blaze2_1/levels/6`; #8 `skill#/skchr_blaze2_1/levels/7`; #9 `skill#/skchr_blaze2_1/levels/8`; #10 `skill#/skchr_blaze2_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1040_blaze2/skills/0/levelUpCostCond/0`; #2 `character#/char_1040_blaze2/skills/0/levelUpCostCond/1`; #3 `character#/char_1040_blaze2/skills/0/levelUpCostCond/2`
- **S2 `skchr_blaze2_2`** 绑定 `character#/char_1040_blaze2/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_blaze2_2/levels/0`; #2 `skill#/skchr_blaze2_2/levels/1`; #3 `skill#/skchr_blaze2_2/levels/2`; #4 `skill#/skchr_blaze2_2/levels/3`; #5 `skill#/skchr_blaze2_2/levels/4`; #6 `skill#/skchr_blaze2_2/levels/5`; #7 `skill#/skchr_blaze2_2/levels/6`; #8 `skill#/skchr_blaze2_2/levels/7`; #9 `skill#/skchr_blaze2_2/levels/8`; #10 `skill#/skchr_blaze2_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1040_blaze2/skills/1/levelUpCostCond/0`; #2 `character#/char_1040_blaze2/skills/1/levelUpCostCond/1`; #3 `character#/char_1040_blaze2/skills/1/levelUpCostCond/2`
- **S3 `skchr_blaze2_3`** 绑定 `character#/char_1040_blaze2/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_blaze2_3/levels/0`; #2 `skill#/skchr_blaze2_3/levels/1`; #3 `skill#/skchr_blaze2_3/levels/2`; #4 `skill#/skchr_blaze2_3/levels/3`; #5 `skill#/skchr_blaze2_3/levels/4`; #6 `skill#/skchr_blaze2_3/levels/5`; #7 `skill#/skchr_blaze2_3/levels/6`; #8 `skill#/skchr_blaze2_3/levels/7`; #9 `skill#/skchr_blaze2_3/levels/8`; #10 `skill#/skchr_blaze2_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1040_blaze2/skills/2/levelUpCostCond/0`; #2 `character#/char_1040_blaze2/skills/2/levelUpCostCond/1`; #3 `character#/char_1040_blaze2/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_blaze2` 烛煌证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_blaze2`
  - 索引来源: `uniequip#/charEquip/char_1040_blaze2/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_blaze2` 热切的期盼** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_blaze2`
  - 索引来源: `uniequip#/charEquip/char_1040_blaze2/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_blaze2/phases/0`; 阶段 2: `battle_equip#/uniequip_002_blaze2/phases/1`; 阶段 3: `battle_equip#/uniequip_002_blaze2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_blaze2` 沟通小助手** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_blaze2`
  - 索引来源: `uniequip#/charEquip/char_1040_blaze2/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_blaze2/phases/0`; 阶段 2: `battle_equip#/uniequip_003_blaze2/phases/1`; 阶段 3: `battle_equip#/uniequip_003_blaze2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1783638000`; uniEquipShowEnd=`1785538800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_1040_blaze2/talents` status=present；候选分别引用、不合并: `character#/char_1040_blaze2/talents/0/candidates/0`, `character#/char_1040_blaze2/talents/0/candidates/1`, `character#/char_1040_blaze2/talents/0/candidates/2`, `character#/char_1040_blaze2/talents/0/candidates/3`, `character#/char_1040_blaze2/talents/1/candidates/0`, `character#/char_1040_blaze2/talents/1/candidates/1`, `character#/char_1040_blaze2/talents/2/candidates/0`, `character#/char_1040_blaze2/talents/3/candidates/0`
- trait: `character#/char_1040_blaze2/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_1040_blaze2/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 23 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 圣聆初雪 — `char_1046_sbell2`

- 配置: `character#/char_1046_sbell2`；分类=`operator_config`；profession=`CASTER`；子职业=`phalanx`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_1046_sbell2/phases/0`; index=1 maxLevel=80 `character#/char_1046_sbell2/phases/1`; index=2 maxLevel=90 `character#/char_1046_sbell2/phases/2`
- displayTokenDict: `character#/char_1046_sbell2/displayTokenDict` = `{'token_10058_sbell2_icetgt': True}`
- 共用技能升级项: `character#/char_1046_sbell2/allSkillLvlup/0`, `character#/char_1046_sbell2/allSkillLvlup/1`, `character#/char_1046_sbell2/allSkillLvlup/2`, `character#/char_1046_sbell2/allSkillLvlup/3`, `character#/char_1046_sbell2/allSkillLvlup/4`, `character#/char_1046_sbell2/allSkillLvlup/5`
- **S1 `skchr_sbell2_1`** 绑定 `character#/char_1046_sbell2/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_sbell2_1/levels/0`; #2 `skill#/skchr_sbell2_1/levels/1`; #3 `skill#/skchr_sbell2_1/levels/2`; #4 `skill#/skchr_sbell2_1/levels/3`; #5 `skill#/skchr_sbell2_1/levels/4`; #6 `skill#/skchr_sbell2_1/levels/5`; #7 `skill#/skchr_sbell2_1/levels/6`; #8 `skill#/skchr_sbell2_1/levels/7`; #9 `skill#/skchr_sbell2_1/levels/8`; #10 `skill#/skchr_sbell2_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1046_sbell2/skills/0/levelUpCostCond/0`; #2 `character#/char_1046_sbell2/skills/0/levelUpCostCond/1`; #3 `character#/char_1046_sbell2/skills/0/levelUpCostCond/2`
- **S2 `skchr_sbell2_2`** 绑定 `character#/char_1046_sbell2/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_sbell2_2/levels/0`; #2 `skill#/skchr_sbell2_2/levels/1`; #3 `skill#/skchr_sbell2_2/levels/2`; #4 `skill#/skchr_sbell2_2/levels/3`; #5 `skill#/skchr_sbell2_2/levels/4`; #6 `skill#/skchr_sbell2_2/levels/5`; #7 `skill#/skchr_sbell2_2/levels/6`; #8 `skill#/skchr_sbell2_2/levels/7`; #9 `skill#/skchr_sbell2_2/levels/8`; #10 `skill#/skchr_sbell2_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1046_sbell2/skills/1/levelUpCostCond/0`; #2 `character#/char_1046_sbell2/skills/1/levelUpCostCond/1`; #3 `character#/char_1046_sbell2/skills/1/levelUpCostCond/2`
- **S3 `skchr_sbell2_3`** 绑定 `character#/char_1046_sbell2/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_sbell2_3/levels/0`; #2 `skill#/skchr_sbell2_3/levels/1`; #3 `skill#/skchr_sbell2_3/levels/2`; #4 `skill#/skchr_sbell2_3/levels/3`; #5 `skill#/skchr_sbell2_3/levels/4`; #6 `skill#/skchr_sbell2_3/levels/5`; #7 `skill#/skchr_sbell2_3/levels/6`; #8 `skill#/skchr_sbell2_3/levels/7`; #9 `skill#/skchr_sbell2_3/levels/8`; #10 `skill#/skchr_sbell2_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_1046_sbell2/skills/2/levelUpCostCond/0`; #2 `character#/char_1046_sbell2/skills/2/levelUpCostCond/1`; #3 `character#/char_1046_sbell2/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_sbell2` 圣聆初雪证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_sbell2`
  - 索引来源: `uniequip#/charEquip/char_1046_sbell2/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1761951600`; uniEquipShowEnd=`1764889200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_sbell2` 千分之一的心** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_sbell2`
  - 索引来源: `uniequip#/charEquip/char_1046_sbell2/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_sbell2/phases/0`; 阶段 2: `battle_equip#/uniequip_002_sbell2/phases/1`; 阶段 3: `battle_equip#/uniequip_002_sbell2/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1761951600`; uniEquipShowEnd=`1764889200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_1046_sbell2/talents` status=present；候选分别引用、不合并: `character#/char_1046_sbell2/talents/0/candidates/0`, `character#/char_1046_sbell2/talents/0/candidates/1`, `character#/char_1046_sbell2/talents/0/candidates/2`, `character#/char_1046_sbell2/talents/0/candidates/3`, `character#/char_1046_sbell2/talents/0/candidates/4`, `character#/char_1046_sbell2/talents/0/candidates/5`, `character#/char_1046_sbell2/talents/1/candidates/0`, `character#/char_1046_sbell2/talents/1/candidates/1`
- trait: `character#/char_1046_sbell2/trait` status=present；候选分别引用、不合并: `character#/char_1046_sbell2/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_1046_sbell2/description`
- 派生/单位引用 [displayTokenDict_key]: `character#/char_1046_sbell2/displayTokenDict/token_10058_sbell2_icetgt` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [overrideTokenKey]: `character#/char_1046_sbell2/skills/1/overrideTokenKey` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/0/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/1/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/2/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/3/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/4/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/5/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/6/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/7/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/8/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 派生/单位引用 [exact_unit_id_string]: `skill#/skchr_sbell2_2/levels/9/blackboard/4/valueStr` → `character#/token_10058_sbell2_icetgt` [resolved]
- 递归可达单位: `token_10058_sbell2_icetgt`；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 远山 — `char_109_fmout`

- 配置: `character#/char_109_fmout`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_109_fmout/phases/0`; index=1 maxLevel=60 `character#/char_109_fmout/phases/1`; index=2 maxLevel=70 `character#/char_109_fmout/phases/2`
- displayTokenDict: `character#/char_109_fmout/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_109_fmout/allSkillLvlup/0`, `character#/char_109_fmout/allSkillLvlup/1`, `character#/char_109_fmout/allSkillLvlup/2`, `character#/char_109_fmout/allSkillLvlup/3`, `character#/char_109_fmout/allSkillLvlup/4`, `character#/char_109_fmout/allSkillLvlup/5`
- **S1 `skcom_magic_rage[2]`** 绑定 `character#/char_109_fmout/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[2]/levels/0`; #2 `skill#/skcom_magic_rage[2]/levels/1`; #3 `skill#/skcom_magic_rage[2]/levels/2`; #4 `skill#/skcom_magic_rage[2]/levels/3`; #5 `skill#/skcom_magic_rage[2]/levels/4`; #6 `skill#/skcom_magic_rage[2]/levels/5`; #7 `skill#/skcom_magic_rage[2]/levels/6`; #8 `skill#/skcom_magic_rage[2]/levels/7`; #9 `skill#/skcom_magic_rage[2]/levels/8`; #10 `skill#/skcom_magic_rage[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_109_fmout/skills/0/levelUpCostCond/0`; #2 `character#/char_109_fmout/skills/0/levelUpCostCond/1`; #3 `character#/char_109_fmout/skills/0/levelUpCostCond/2`
- **S2 `skchr_fmout_2`** 绑定 `character#/char_109_fmout/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_fmout_2/levels/0`; #2 `skill#/skchr_fmout_2/levels/1`; #3 `skill#/skchr_fmout_2/levels/2`; #4 `skill#/skchr_fmout_2/levels/3`; #5 `skill#/skchr_fmout_2/levels/4`; #6 `skill#/skchr_fmout_2/levels/5`; #7 `skill#/skchr_fmout_2/levels/6`; #8 `skill#/skchr_fmout_2/levels/7`; #9 `skill#/skchr_fmout_2/levels/8`; #10 `skill#/skchr_fmout_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_109_fmout/skills/1/levelUpCostCond/0`; #2 `character#/char_109_fmout/skills/1/levelUpCostCond/1`; #3 `character#/char_109_fmout/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_fmout` 远山证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_fmout`
  - 索引来源: `uniequip#/charEquip/char_109_fmout/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_fmout` 占卜师旅行套装** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_fmout`
  - 索引来源: `uniequip#/charEquip/char_109_fmout/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_fmout/phases/0`; 阶段 2: `battle_equip#/uniequip_002_fmout/phases/1`; 阶段 3: `battle_equip#/uniequip_002_fmout/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_109_fmout/talents` status=present；候选分别引用、不合并: `character#/char_109_fmout/talents/0/candidates/0`, `character#/char_109_fmout/talents/0/candidates/1`, `character#/char_109_fmout/talents/0/candidates/2`, `character#/char_109_fmout/talents/0/candidates/3`
- trait: `character#/char_109_fmout/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_109_fmout/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 16 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 炎熔 — `char_121_lava`

- 配置: `character#/char_121_lava`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_3`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=40 `character#/char_121_lava/phases/0`; index=1 maxLevel=55 `character#/char_121_lava/phases/1`
- displayTokenDict: `character#/char_121_lava/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_121_lava/allSkillLvlup/0`, `character#/char_121_lava/allSkillLvlup/1`, `character#/char_121_lava/allSkillLvlup/2`, `character#/char_121_lava/allSkillLvlup/3`, `character#/char_121_lava/allSkillLvlup/4`, `character#/char_121_lava/allSkillLvlup/5`
- **S1 `skcom_magic_rage[1]`** 绑定 `character#/char_121_lava/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[1]/levels/0`; #2 `skill#/skcom_magic_rage[1]/levels/1`; #3 `skill#/skcom_magic_rage[1]/levels/2`; #4 `skill#/skcom_magic_rage[1]/levels/3`; #5 `skill#/skcom_magic_rage[1]/levels/4`; #6 `skill#/skcom_magic_rage[1]/levels/5`; #7 `skill#/skcom_magic_rage[1]/levels/6`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_121_lava/talents` status=present；候选分别引用、不合并: `character#/char_121_lava/talents/0/candidates/0`, `character#/char_121_lava/talents/0/candidates/1`, `character#/char_121_lava/talents/0/candidates/2`, `character#/char_121_lava/talents/0/candidates/3`
- trait: `character#/char_121_lava/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_121_lava/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 2 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 伊芙利特 — `char_134_ifrit`

- 配置: `character#/char_134_ifrit`；分类=`operator_config`；profession=`CASTER`；子职业=`blastcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_134_ifrit/phases/0`; index=1 maxLevel=80 `character#/char_134_ifrit/phases/1`; index=2 maxLevel=90 `character#/char_134_ifrit/phases/2`
- displayTokenDict: `character#/char_134_ifrit/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_134_ifrit/allSkillLvlup/0`, `character#/char_134_ifrit/allSkillLvlup/1`, `character#/char_134_ifrit/allSkillLvlup/2`, `character#/char_134_ifrit/allSkillLvlup/3`, `character#/char_134_ifrit/allSkillLvlup/4`, `character#/char_134_ifrit/allSkillLvlup/5`
- **S1 `skchr_ifrit_1`** 绑定 `character#/char_134_ifrit/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_ifrit_1/levels/0`; #2 `skill#/skchr_ifrit_1/levels/1`; #3 `skill#/skchr_ifrit_1/levels/2`; #4 `skill#/skchr_ifrit_1/levels/3`; #5 `skill#/skchr_ifrit_1/levels/4`; #6 `skill#/skchr_ifrit_1/levels/5`; #7 `skill#/skchr_ifrit_1/levels/6`; #8 `skill#/skchr_ifrit_1/levels/7`; #9 `skill#/skchr_ifrit_1/levels/8`; #10 `skill#/skchr_ifrit_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_134_ifrit/skills/0/levelUpCostCond/0`; #2 `character#/char_134_ifrit/skills/0/levelUpCostCond/1`; #3 `character#/char_134_ifrit/skills/0/levelUpCostCond/2`
- **S2 `skchr_ifrit_2`** 绑定 `character#/char_134_ifrit/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_ifrit_2/levels/0`; #2 `skill#/skchr_ifrit_2/levels/1`; #3 `skill#/skchr_ifrit_2/levels/2`; #4 `skill#/skchr_ifrit_2/levels/3`; #5 `skill#/skchr_ifrit_2/levels/4`; #6 `skill#/skchr_ifrit_2/levels/5`; #7 `skill#/skchr_ifrit_2/levels/6`; #8 `skill#/skchr_ifrit_2/levels/7`; #9 `skill#/skchr_ifrit_2/levels/8`; #10 `skill#/skchr_ifrit_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_134_ifrit/skills/1/levelUpCostCond/0`; #2 `character#/char_134_ifrit/skills/1/levelUpCostCond/1`; #3 `character#/char_134_ifrit/skills/1/levelUpCostCond/2`
- **S3 `skchr_ifrit_3`** 绑定 `character#/char_134_ifrit/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_ifrit_3/levels/0`; #2 `skill#/skchr_ifrit_3/levels/1`; #3 `skill#/skchr_ifrit_3/levels/2`; #4 `skill#/skchr_ifrit_3/levels/3`; #5 `skill#/skchr_ifrit_3/levels/4`; #6 `skill#/skchr_ifrit_3/levels/5`; #7 `skill#/skchr_ifrit_3/levels/6`; #8 `skill#/skchr_ifrit_3/levels/7`; #9 `skill#/skchr_ifrit_3/levels/8`; #10 `skill#/skchr_ifrit_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_134_ifrit/skills/2/levelUpCostCond/0`; #2 `character#/char_134_ifrit/skills/2/levelUpCostCond/1`; #3 `character#/char_134_ifrit/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_ifrit` 伊芙利特证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_ifrit`
  - 索引来源: `uniequip#/charEquip/char_134_ifrit/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1678161600`; uniEquipShowEnd=`1678161600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_ifrit` “同熔”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_ifrit`
  - 索引来源: `uniequip#/charEquip/char_134_ifrit/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_ifrit/phases/0`; 阶段 2: `battle_equip#/uniequip_002_ifrit/phases/1`; 阶段 3: `battle_equip#/uniequip_002_ifrit/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1678161600`; uniEquipShowEnd=`1678161600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_ifrit` “热成形记忆”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_ifrit`
  - 索引来源: `uniequip#/charEquip/char_134_ifrit/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_ifrit/phases/0`; 阶段 2: `battle_equip#/uniequip_003_ifrit/phases/1`; 阶段 3: `battle_equip#/uniequip_003_ifrit/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1717560000`; uniEquipShowEnd=`1720497600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_134_ifrit/talents` status=present；候选分别引用、不合并: `character#/char_134_ifrit/talents/0/candidates/0`, `character#/char_134_ifrit/talents/0/candidates/1`, `character#/char_134_ifrit/talents/0/candidates/2`, `character#/char_134_ifrit/talents/0/candidates/3`, `character#/char_134_ifrit/talents/0/candidates/4`, `character#/char_134_ifrit/talents/0/candidates/5`, `character#/char_134_ifrit/talents/1/candidates/0`, `character#/char_134_ifrit/talents/1/candidates/1`
- trait: `character#/char_134_ifrit/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_134_ifrit/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 星源 — `char_135_halo`

- 配置: `character#/char_135_halo`；分类=`operator_config`；profession=`CASTER`；子职业=`chain`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_135_halo/phases/0`; index=1 maxLevel=70 `character#/char_135_halo/phases/1`; index=2 maxLevel=80 `character#/char_135_halo/phases/2`
- displayTokenDict: `character#/char_135_halo/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_135_halo/allSkillLvlup/0`, `character#/char_135_halo/allSkillLvlup/1`, `character#/char_135_halo/allSkillLvlup/2`, `character#/char_135_halo/allSkillLvlup/3`, `character#/char_135_halo/allSkillLvlup/4`, `character#/char_135_halo/allSkillLvlup/5`
- **S1 `skchr_halo_1`** 绑定 `character#/char_135_halo/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_halo_1/levels/0`; #2 `skill#/skchr_halo_1/levels/1`; #3 `skill#/skchr_halo_1/levels/2`; #4 `skill#/skchr_halo_1/levels/3`; #5 `skill#/skchr_halo_1/levels/4`; #6 `skill#/skchr_halo_1/levels/5`; #7 `skill#/skchr_halo_1/levels/6`; #8 `skill#/skchr_halo_1/levels/7`; #9 `skill#/skchr_halo_1/levels/8`; #10 `skill#/skchr_halo_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_135_halo/skills/0/levelUpCostCond/0`; #2 `character#/char_135_halo/skills/0/levelUpCostCond/1`; #3 `character#/char_135_halo/skills/0/levelUpCostCond/2`
- **S2 `skchr_halo_2`** 绑定 `character#/char_135_halo/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_halo_2/levels/0`; #2 `skill#/skchr_halo_2/levels/1`; #3 `skill#/skchr_halo_2/levels/2`; #4 `skill#/skchr_halo_2/levels/3`; #5 `skill#/skchr_halo_2/levels/4`; #6 `skill#/skchr_halo_2/levels/5`; #7 `skill#/skchr_halo_2/levels/6`; #8 `skill#/skchr_halo_2/levels/7`; #9 `skill#/skchr_halo_2/levels/8`; #10 `skill#/skchr_halo_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_135_halo/skills/1/levelUpCostCond/0`; #2 `character#/char_135_halo/skills/1/levelUpCostCond/1`; #3 `character#/char_135_halo/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_halo` 星源证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_halo`
  - 索引来源: `uniequip#/charEquip/char_135_halo/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1656993600`; uniEquipShowEnd=`1656993600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_halo` 未组装的钟表** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_halo`
  - 索引来源: `uniequip#/charEquip/char_135_halo/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_halo/phases/0`; 阶段 2: `battle_equip#/uniequip_002_halo/phases/1`; 阶段 3: `battle_equip#/uniequip_002_halo/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1656993600`; uniEquipShowEnd=`1656993600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_135_halo/talents` status=present；候选分别引用、不合并: `character#/char_135_halo/talents/0/candidates/0`, `character#/char_135_halo/talents/0/candidates/1`
- trait: `character#/char_135_halo/trait` status=present；候选分别引用、不合并: `character#/char_135_halo/trait/candidates/0`, `character#/char_135_halo/trait/candidates/1`
- 描述/trait 文本入口: `character#/char_135_halo/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 夜烟 — `char_141_nights`

- 配置: `character#/char_141_nights`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_141_nights/phases/0`; index=1 maxLevel=60 `character#/char_141_nights/phases/1`; index=2 maxLevel=70 `character#/char_141_nights/phases/2`
- displayTokenDict: `character#/char_141_nights/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_141_nights/allSkillLvlup/0`, `character#/char_141_nights/allSkillLvlup/1`, `character#/char_141_nights/allSkillLvlup/2`, `character#/char_141_nights/allSkillLvlup/3`, `character#/char_141_nights/allSkillLvlup/4`, `character#/char_141_nights/allSkillLvlup/5`
- **S1 `skcom_atk_up[2]`** 绑定 `character#/char_141_nights/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[2]/levels/0`; #2 `skill#/skcom_atk_up[2]/levels/1`; #3 `skill#/skcom_atk_up[2]/levels/2`; #4 `skill#/skcom_atk_up[2]/levels/3`; #5 `skill#/skcom_atk_up[2]/levels/4`; #6 `skill#/skcom_atk_up[2]/levels/5`; #7 `skill#/skcom_atk_up[2]/levels/6`; #8 `skill#/skcom_atk_up[2]/levels/7`; #9 `skill#/skcom_atk_up[2]/levels/8`; #10 `skill#/skcom_atk_up[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_141_nights/skills/0/levelUpCostCond/0`; #2 `character#/char_141_nights/skills/0/levelUpCostCond/1`; #3 `character#/char_141_nights/skills/0/levelUpCostCond/2`
- **S2 `skchr_nights_2`** 绑定 `character#/char_141_nights/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_nights_2/levels/0`; #2 `skill#/skchr_nights_2/levels/1`; #3 `skill#/skchr_nights_2/levels/2`; #4 `skill#/skchr_nights_2/levels/3`; #5 `skill#/skchr_nights_2/levels/4`; #6 `skill#/skchr_nights_2/levels/5`; #7 `skill#/skchr_nights_2/levels/6`; #8 `skill#/skchr_nights_2/levels/7`; #9 `skill#/skchr_nights_2/levels/8`; #10 `skill#/skchr_nights_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_141_nights/skills/1/levelUpCostCond/0`; #2 `character#/char_141_nights/skills/1/levelUpCostCond/1`; #3 `character#/char_141_nights/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_nights` 夜烟证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_nights`
  - 索引来源: `uniequip#/charEquip/char_141_nights/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_nights` 女巫的帽子** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_nights`
  - 索引来源: `uniequip#/charEquip/char_141_nights/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_nights/phases/0`; 阶段 2: `battle_equip#/uniequip_002_nights/phases/1`; 阶段 3: `battle_equip#/uniequip_002_nights/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_141_nights/talents` status=present；候选分别引用、不合并: `character#/char_141_nights/talents/0/candidates/0`, `character#/char_141_nights/talents/0/candidates/1`, `character#/char_141_nights/talents/0/candidates/2`, `character#/char_141_nights/talents/0/candidates/3`
- trait: `character#/char_141_nights/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_141_nights/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 夜魔 — `char_164_nightm`

- 配置: `character#/char_164_nightm`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_164_nightm/phases/0`; index=1 maxLevel=70 `character#/char_164_nightm/phases/1`; index=2 maxLevel=80 `character#/char_164_nightm/phases/2`
- displayTokenDict: `character#/char_164_nightm/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_164_nightm/allSkillLvlup/0`, `character#/char_164_nightm/allSkillLvlup/1`, `character#/char_164_nightm/allSkillLvlup/2`, `character#/char_164_nightm/allSkillLvlup/3`, `character#/char_164_nightm/allSkillLvlup/4`, `character#/char_164_nightm/allSkillLvlup/5`
- **S1 `skchr_nightm_1`** 绑定 `character#/char_164_nightm/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_nightm_1/levels/0`; #2 `skill#/skchr_nightm_1/levels/1`; #3 `skill#/skchr_nightm_1/levels/2`; #4 `skill#/skchr_nightm_1/levels/3`; #5 `skill#/skchr_nightm_1/levels/4`; #6 `skill#/skchr_nightm_1/levels/5`; #7 `skill#/skchr_nightm_1/levels/6`; #8 `skill#/skchr_nightm_1/levels/7`; #9 `skill#/skchr_nightm_1/levels/8`; #10 `skill#/skchr_nightm_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_164_nightm/skills/0/levelUpCostCond/0`; #2 `character#/char_164_nightm/skills/0/levelUpCostCond/1`; #3 `character#/char_164_nightm/skills/0/levelUpCostCond/2`
- **S2 `skchr_nightm_2`** 绑定 `character#/char_164_nightm/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_nightm_2/levels/0`; #2 `skill#/skchr_nightm_2/levels/1`; #3 `skill#/skchr_nightm_2/levels/2`; #4 `skill#/skchr_nightm_2/levels/3`; #5 `skill#/skchr_nightm_2/levels/4`; #6 `skill#/skchr_nightm_2/levels/5`; #7 `skill#/skchr_nightm_2/levels/6`; #8 `skill#/skchr_nightm_2/levels/7`; #9 `skill#/skchr_nightm_2/levels/8`; #10 `skill#/skchr_nightm_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_164_nightm/skills/1/levelUpCostCond/0`; #2 `character#/char_164_nightm/skills/1/levelUpCostCond/1`; #3 `character#/char_164_nightm/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_nightm` 夜魔证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_nightm`
  - 索引来源: `uniequip#/charEquip/char_164_nightm/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_nightm` “两生花”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_nightm`
  - 索引来源: `uniequip#/charEquip/char_164_nightm/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_nightm/phases/0`; 阶段 2: `battle_equip#/uniequip_002_nightm/phases/1`; 阶段 3: `battle_equip#/uniequip_002_nightm/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_164_nightm/talents` status=present；候选分别引用、不合并: `character#/char_164_nightm/talents/0/candidates/0`, `character#/char_164_nightm/talents/0/candidates/1`, `character#/char_164_nightm/talents/0/candidates/2`, `character#/char_164_nightm/talents/0/candidates/3`
- trait: `character#/char_164_nightm/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_164_nightm/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 天火 — `char_166_skfire`

- 配置: `character#/char_166_skfire`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_166_skfire/phases/0`; index=1 maxLevel=70 `character#/char_166_skfire/phases/1`; index=2 maxLevel=80 `character#/char_166_skfire/phases/2`
- displayTokenDict: `character#/char_166_skfire/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_166_skfire/allSkillLvlup/0`, `character#/char_166_skfire/allSkillLvlup/1`, `character#/char_166_skfire/allSkillLvlup/2`, `character#/char_166_skfire/allSkillLvlup/3`, `character#/char_166_skfire/allSkillLvlup/4`, `character#/char_166_skfire/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_166_skfire/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_166_skfire/skills/0/levelUpCostCond/0`; #2 `character#/char_166_skfire/skills/0/levelUpCostCond/1`; #3 `character#/char_166_skfire/skills/0/levelUpCostCond/2`
- **S2 `skchr_skfire_2`** 绑定 `character#/char_166_skfire/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_skfire_2/levels/0`; #2 `skill#/skchr_skfire_2/levels/1`; #3 `skill#/skchr_skfire_2/levels/2`; #4 `skill#/skchr_skfire_2/levels/3`; #5 `skill#/skchr_skfire_2/levels/4`; #6 `skill#/skchr_skfire_2/levels/5`; #7 `skill#/skchr_skfire_2/levels/6`; #8 `skill#/skchr_skfire_2/levels/7`; #9 `skill#/skchr_skfire_2/levels/8`; #10 `skill#/skchr_skfire_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_166_skfire/skills/1/levelUpCostCond/0`; #2 `character#/char_166_skfire/skills/1/levelUpCostCond/1`; #3 `character#/char_166_skfire/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_skfire` 天火证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_skfire`
  - 索引来源: `uniequip#/charEquip/char_166_skfire/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_skfire` 阻燃处理方案** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_skfire`
  - 索引来源: `uniequip#/charEquip/char_166_skfire/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_skfire/phases/0`; 阶段 2: `battle_equip#/uniequip_002_skfire/phases/1`; 阶段 3: `battle_equip#/uniequip_002_skfire/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_166_skfire/talents` status=present；候选分别引用、不合并: `character#/char_166_skfire/talents/0/candidates/0`, `character#/char_166_skfire/talents/0/candidates/1`, `character#/char_166_skfire/talents/0/candidates/2`, `character#/char_166_skfire/talents/0/candidates/3`
- trait: `character#/char_166_skfire/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_166_skfire/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 艾雅法拉 — `char_180_amgoat`

- 配置: `character#/char_180_amgoat`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_180_amgoat/phases/0`; index=1 maxLevel=80 `character#/char_180_amgoat/phases/1`; index=2 maxLevel=90 `character#/char_180_amgoat/phases/2`
- displayTokenDict: `character#/char_180_amgoat/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_180_amgoat/allSkillLvlup/0`, `character#/char_180_amgoat/allSkillLvlup/1`, `character#/char_180_amgoat/allSkillLvlup/2`, `character#/char_180_amgoat/allSkillLvlup/3`, `character#/char_180_amgoat/allSkillLvlup/4`, `character#/char_180_amgoat/allSkillLvlup/5`
- **S1 `skchr_amgoat_1`** 绑定 `character#/char_180_amgoat/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_amgoat_1/levels/0`; #2 `skill#/skchr_amgoat_1/levels/1`; #3 `skill#/skchr_amgoat_1/levels/2`; #4 `skill#/skchr_amgoat_1/levels/3`; #5 `skill#/skchr_amgoat_1/levels/4`; #6 `skill#/skchr_amgoat_1/levels/5`; #7 `skill#/skchr_amgoat_1/levels/6`; #8 `skill#/skchr_amgoat_1/levels/7`; #9 `skill#/skchr_amgoat_1/levels/8`; #10 `skill#/skchr_amgoat_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_180_amgoat/skills/0/levelUpCostCond/0`; #2 `character#/char_180_amgoat/skills/0/levelUpCostCond/1`; #3 `character#/char_180_amgoat/skills/0/levelUpCostCond/2`
- **S2 `skchr_amgoat_2`** 绑定 `character#/char_180_amgoat/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_amgoat_2/levels/0`; #2 `skill#/skchr_amgoat_2/levels/1`; #3 `skill#/skchr_amgoat_2/levels/2`; #4 `skill#/skchr_amgoat_2/levels/3`; #5 `skill#/skchr_amgoat_2/levels/4`; #6 `skill#/skchr_amgoat_2/levels/5`; #7 `skill#/skchr_amgoat_2/levels/6`; #8 `skill#/skchr_amgoat_2/levels/7`; #9 `skill#/skchr_amgoat_2/levels/8`; #10 `skill#/skchr_amgoat_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_180_amgoat/skills/1/levelUpCostCond/0`; #2 `character#/char_180_amgoat/skills/1/levelUpCostCond/1`; #3 `character#/char_180_amgoat/skills/1/levelUpCostCond/2`
- **S3 `skchr_amgoat_3`** 绑定 `character#/char_180_amgoat/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_amgoat_3/levels/0`; #2 `skill#/skchr_amgoat_3/levels/1`; #3 `skill#/skchr_amgoat_3/levels/2`; #4 `skill#/skchr_amgoat_3/levels/3`; #5 `skill#/skchr_amgoat_3/levels/4`; #6 `skill#/skchr_amgoat_3/levels/5`; #7 `skill#/skchr_amgoat_3/levels/6`; #8 `skill#/skchr_amgoat_3/levels/7`; #9 `skill#/skchr_amgoat_3/levels/8`; #10 `skill#/skchr_amgoat_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_180_amgoat/skills/2/levelUpCostCond/0`; #2 `character#/char_180_amgoat/skills/2/levelUpCostCond/1`; #3 `character#/char_180_amgoat/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_amgoat` 艾雅法拉证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_amgoat`
  - 索引来源: `uniequip#/charEquip/char_180_amgoat/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_amgoat` “错过的声音”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_amgoat`
  - 索引来源: `uniequip#/charEquip/char_180_amgoat/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_amgoat/phases/0`; 阶段 2: `battle_equip#/uniequip_002_amgoat/phases/1`; 阶段 3: `battle_equip#/uniequip_002_amgoat/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_amgoat` 宠物大赛第一名** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_amgoat`
  - 索引来源: `uniequip#/charEquip/char_180_amgoat/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_amgoat/phases/0`; 阶段 2: `battle_equip#/uniequip_003_amgoat/phases/1`; 阶段 3: `battle_equip#/uniequip_003_amgoat/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1759964400`; uniEquipShowEnd=`1761951600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_180_amgoat/talents` status=present；候选分别引用、不合并: `character#/char_180_amgoat/talents/0/candidates/0`, `character#/char_180_amgoat/talents/0/candidates/1`, `character#/char_180_amgoat/talents/0/candidates/2`, `character#/char_180_amgoat/talents/0/candidates/3`, `character#/char_180_amgoat/talents/1/candidates/0`, `character#/char_180_amgoat/talents/1/candidates/1`
- trait: `character#/char_180_amgoat/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_180_amgoat/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 刻俄柏 — `char_2013_cerber`

- 配置: `character#/char_2013_cerber`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_2013_cerber/phases/0`; index=1 maxLevel=80 `character#/char_2013_cerber/phases/1`; index=2 maxLevel=90 `character#/char_2013_cerber/phases/2`
- displayTokenDict: `character#/char_2013_cerber/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_2013_cerber/allSkillLvlup/0`, `character#/char_2013_cerber/allSkillLvlup/1`, `character#/char_2013_cerber/allSkillLvlup/2`, `character#/char_2013_cerber/allSkillLvlup/3`, `character#/char_2013_cerber/allSkillLvlup/4`, `character#/char_2013_cerber/allSkillLvlup/5`
- **S1 `skchr_cerber_1`** 绑定 `character#/char_2013_cerber/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_cerber_1/levels/0`; #2 `skill#/skchr_cerber_1/levels/1`; #3 `skill#/skchr_cerber_1/levels/2`; #4 `skill#/skchr_cerber_1/levels/3`; #5 `skill#/skchr_cerber_1/levels/4`; #6 `skill#/skchr_cerber_1/levels/5`; #7 `skill#/skchr_cerber_1/levels/6`; #8 `skill#/skchr_cerber_1/levels/7`; #9 `skill#/skchr_cerber_1/levels/8`; #10 `skill#/skchr_cerber_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2013_cerber/skills/0/levelUpCostCond/0`; #2 `character#/char_2013_cerber/skills/0/levelUpCostCond/1`; #3 `character#/char_2013_cerber/skills/0/levelUpCostCond/2`
- **S2 `skchr_cerber_2`** 绑定 `character#/char_2013_cerber/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_cerber_2/levels/0`; #2 `skill#/skchr_cerber_2/levels/1`; #3 `skill#/skchr_cerber_2/levels/2`; #4 `skill#/skchr_cerber_2/levels/3`; #5 `skill#/skchr_cerber_2/levels/4`; #6 `skill#/skchr_cerber_2/levels/5`; #7 `skill#/skchr_cerber_2/levels/6`; #8 `skill#/skchr_cerber_2/levels/7`; #9 `skill#/skchr_cerber_2/levels/8`; #10 `skill#/skchr_cerber_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2013_cerber/skills/1/levelUpCostCond/0`; #2 `character#/char_2013_cerber/skills/1/levelUpCostCond/1`; #3 `character#/char_2013_cerber/skills/1/levelUpCostCond/2`
- **S3 `skchr_cerber_3`** 绑定 `character#/char_2013_cerber/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_cerber_3/levels/0`; #2 `skill#/skchr_cerber_3/levels/1`; #3 `skill#/skchr_cerber_3/levels/2`; #4 `skill#/skchr_cerber_3/levels/3`; #5 `skill#/skchr_cerber_3/levels/4`; #6 `skill#/skchr_cerber_3/levels/5`; #7 `skill#/skchr_cerber_3/levels/6`; #8 `skill#/skchr_cerber_3/levels/7`; #9 `skill#/skchr_cerber_3/levels/8`; #10 `skill#/skchr_cerber_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2013_cerber/skills/2/levelUpCostCond/0`; #2 `character#/char_2013_cerber/skills/2/levelUpCostCond/1`; #3 `character#/char_2013_cerber/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_cerber` 刻俄柏证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_cerber`
  - 索引来源: `uniequip#/charEquip/char_2013_cerber/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_cerber` “很干的面包”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_cerber`
  - 索引来源: `uniequip#/charEquip/char_2013_cerber/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_cerber/phases/0`; 阶段 2: `battle_equip#/uniequip_002_cerber/phases/1`; 阶段 3: `battle_equip#/uniequip_002_cerber/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_cerber` “我打的刀”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_cerber`
  - 索引来源: `uniequip#/charEquip/char_2013_cerber/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_cerber/phases/0`; 阶段 2: `battle_equip#/uniequip_003_cerber/phases/1`; 阶段 3: `battle_equip#/uniequip_003_cerber/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_2013_cerber/talents` status=present；候选分别引用、不合并: `character#/char_2013_cerber/talents/0/candidates/0`, `character#/char_2013_cerber/talents/0/candidates/1`, `character#/char_2013_cerber/talents/0/candidates/2`, `character#/char_2013_cerber/talents/0/candidates/3`, `character#/char_2013_cerber/talents/1/candidates/0`
- trait: `character#/char_2013_cerber/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_2013_cerber/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 夕 — `char_2015_dusk`

- 配置: `character#/char_2015_dusk`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_2015_dusk/phases/0`; index=1 maxLevel=80 `character#/char_2015_dusk/phases/1`; index=2 maxLevel=90 `character#/char_2015_dusk/phases/2`
- displayTokenDict: `character#/char_2015_dusk/displayTokenDict` = `{'token_10015_dusk_drgn': True}`
- 共用技能升级项: `character#/char_2015_dusk/allSkillLvlup/0`, `character#/char_2015_dusk/allSkillLvlup/1`, `character#/char_2015_dusk/allSkillLvlup/2`, `character#/char_2015_dusk/allSkillLvlup/3`, `character#/char_2015_dusk/allSkillLvlup/4`, `character#/char_2015_dusk/allSkillLvlup/5`
- **S1 `skchr_dusk_1`** 绑定 `character#/char_2015_dusk/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_dusk_1/levels/0`; #2 `skill#/skchr_dusk_1/levels/1`; #3 `skill#/skchr_dusk_1/levels/2`; #4 `skill#/skchr_dusk_1/levels/3`; #5 `skill#/skchr_dusk_1/levels/4`; #6 `skill#/skchr_dusk_1/levels/5`; #7 `skill#/skchr_dusk_1/levels/6`; #8 `skill#/skchr_dusk_1/levels/7`; #9 `skill#/skchr_dusk_1/levels/8`; #10 `skill#/skchr_dusk_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2015_dusk/skills/0/levelUpCostCond/0`; #2 `character#/char_2015_dusk/skills/0/levelUpCostCond/1`; #3 `character#/char_2015_dusk/skills/0/levelUpCostCond/2`
- **S2 `skchr_dusk_2`** 绑定 `character#/char_2015_dusk/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_dusk_2/levels/0`; #2 `skill#/skchr_dusk_2/levels/1`; #3 `skill#/skchr_dusk_2/levels/2`; #4 `skill#/skchr_dusk_2/levels/3`; #5 `skill#/skchr_dusk_2/levels/4`; #6 `skill#/skchr_dusk_2/levels/5`; #7 `skill#/skchr_dusk_2/levels/6`; #8 `skill#/skchr_dusk_2/levels/7`; #9 `skill#/skchr_dusk_2/levels/8`; #10 `skill#/skchr_dusk_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2015_dusk/skills/1/levelUpCostCond/0`; #2 `character#/char_2015_dusk/skills/1/levelUpCostCond/1`; #3 `character#/char_2015_dusk/skills/1/levelUpCostCond/2`
- **S3 `skchr_dusk_3`** 绑定 `character#/char_2015_dusk/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_dusk_3/levels/0`; #2 `skill#/skchr_dusk_3/levels/1`; #3 `skill#/skchr_dusk_3/levels/2`; #4 `skill#/skchr_dusk_3/levels/3`; #5 `skill#/skchr_dusk_3/levels/4`; #6 `skill#/skchr_dusk_3/levels/5`; #7 `skill#/skchr_dusk_3/levels/6`; #8 `skill#/skchr_dusk_3/levels/7`; #9 `skill#/skchr_dusk_3/levels/8`; #10 `skill#/skchr_dusk_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_2015_dusk/skills/2/levelUpCostCond/0`; #2 `character#/char_2015_dusk/skills/2/levelUpCostCond/1`; #3 `character#/char_2015_dusk/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_dusk` 夕证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_dusk`
  - 索引来源: `uniequip#/charEquip/char_2015_dusk/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_dusk` 无题长卷** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_dusk`
  - 索引来源: `uniequip#/charEquip/char_2015_dusk/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_dusk/phases/0`; 阶段 2: `battle_equip#/uniequip_002_dusk/phases/1`; 阶段 3: `battle_equip#/uniequip_002_dusk/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_dusk` “终夜无寐”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_dusk`
  - 索引来源: `uniequip#/charEquip/char_2015_dusk/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_dusk/phases/0`; 阶段 2: `battle_equip#/uniequip_003_dusk/phases/1`; 阶段 3: `battle_equip#/uniequip_003_dusk/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1664251200`; uniEquipShowEnd=`1664251200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_004_dusk` 夕特限证章** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_004_dusk`
  - 索引来源: `uniequip#/charEquip/char_2015_dusk/3`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_004_dusk/phases/0`; 阶段 2: `battle_equip#/uniequip_004_dusk/phases/1`; 阶段 3: `battle_equip#/uniequip_004_dusk/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1737518400`; uniEquipShowEnd=`1741320000`; isSpecialEquip=`True`; specialEquipDesc=`适配限定模式`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/0/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/1/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/1/parts/3/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/1/parts/4/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/2/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/2/parts/3/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/2/parts/4/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_dusk/phases/2/parts/5/validInGameTag`=`roguelike`
- talents: `character#/char_2015_dusk/talents` status=present；候选分别引用、不合并: `character#/char_2015_dusk/talents/0/candidates/0`, `character#/char_2015_dusk/talents/0/candidates/1`, `character#/char_2015_dusk/talents/0/candidates/2`, `character#/char_2015_dusk/talents/0/candidates/3`, `character#/char_2015_dusk/talents/1/candidates/0`
- trait: `character#/char_2015_dusk/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_2015_dusk/description`
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_003_dusk/phases/1/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenAttributeBlackboard_key]: `battle_equip#/uniequip_003_dusk/phases/1/tokenAttributeBlackboard/token_10015_dusk_drgn` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_003_dusk/phases/2/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenAttributeBlackboard_key]: `battle_equip#/uniequip_003_dusk/phases/2/tokenAttributeBlackboard/token_10015_dusk_drgn` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_004_dusk/phases/0/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_004_dusk/phases/1/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_004_dusk/phases/2/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [displayTokenDict_key]: `character#/char_2015_dusk/displayTokenDict/token_10015_dusk_drgn` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [overrideTokenKey]: `character#/char_2015_dusk/skills/2/overrideTokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_2015_dusk/talents/1/candidates/0/tokenKey` → `character#/token_10015_dusk_drgn` [resolved]
- 递归可达单位: `token_10015_dusk_drgn`；不声明运行依赖闭包。
- 范围引用 26 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `special_module_scope_not_audited`: `uniequip#/equipDict/uniequip_004_dusk` — 特殊模组限制未核对，不能直接当作普通场景合法候选。

### 史都华德 — `char_210_stward`

- 配置: `character#/char_210_stward`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_3`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=40 `character#/char_210_stward/phases/0`; index=1 maxLevel=55 `character#/char_210_stward/phases/1`
- displayTokenDict: `character#/char_210_stward/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_210_stward/allSkillLvlup/0`, `character#/char_210_stward/allSkillLvlup/1`, `character#/char_210_stward/allSkillLvlup/2`, `character#/char_210_stward/allSkillLvlup/3`, `character#/char_210_stward/allSkillLvlup/4`, `character#/char_210_stward/allSkillLvlup/5`
- **S1 `skchr_stward_1`** 绑定 `character#/char_210_stward/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_stward_1/levels/0`; #2 `skill#/skchr_stward_1/levels/1`; #3 `skill#/skchr_stward_1/levels/2`; #4 `skill#/skchr_stward_1/levels/3`; #5 `skill#/skchr_stward_1/levels/4`; #6 `skill#/skchr_stward_1/levels/5`; #7 `skill#/skchr_stward_1/levels/6`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_210_stward/talents` status=present；候选分别引用、不合并: `character#/char_210_stward/talents/0/candidates/0`, `character#/char_210_stward/talents/0/candidates/1`
- trait: `character#/char_210_stward/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_210_stward/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 2 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 莫斯提马 — `char_213_mostma`

- 配置: `character#/char_213_mostma`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_213_mostma/phases/0`; index=1 maxLevel=80 `character#/char_213_mostma/phases/1`; index=2 maxLevel=90 `character#/char_213_mostma/phases/2`
- displayTokenDict: `character#/char_213_mostma/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_213_mostma/allSkillLvlup/0`, `character#/char_213_mostma/allSkillLvlup/1`, `character#/char_213_mostma/allSkillLvlup/2`, `character#/char_213_mostma/allSkillLvlup/3`, `character#/char_213_mostma/allSkillLvlup/4`, `character#/char_213_mostma/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_213_mostma/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_213_mostma/skills/0/levelUpCostCond/0`; #2 `character#/char_213_mostma/skills/0/levelUpCostCond/1`; #3 `character#/char_213_mostma/skills/0/levelUpCostCond/2`
- **S2 `skchr_mostma_2`** 绑定 `character#/char_213_mostma/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_mostma_2/levels/0`; #2 `skill#/skchr_mostma_2/levels/1`; #3 `skill#/skchr_mostma_2/levels/2`; #4 `skill#/skchr_mostma_2/levels/3`; #5 `skill#/skchr_mostma_2/levels/4`; #6 `skill#/skchr_mostma_2/levels/5`; #7 `skill#/skchr_mostma_2/levels/6`; #8 `skill#/skchr_mostma_2/levels/7`; #9 `skill#/skchr_mostma_2/levels/8`; #10 `skill#/skchr_mostma_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_213_mostma/skills/1/levelUpCostCond/0`; #2 `character#/char_213_mostma/skills/1/levelUpCostCond/1`; #3 `character#/char_213_mostma/skills/1/levelUpCostCond/2`
- **S3 `skchr_mostma_3`** 绑定 `character#/char_213_mostma/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_mostma_3/levels/0`; #2 `skill#/skchr_mostma_3/levels/1`; #3 `skill#/skchr_mostma_3/levels/2`; #4 `skill#/skchr_mostma_3/levels/3`; #5 `skill#/skchr_mostma_3/levels/4`; #6 `skill#/skchr_mostma_3/levels/5`; #7 `skill#/skchr_mostma_3/levels/6`; #8 `skill#/skchr_mostma_3/levels/7`; #9 `skill#/skchr_mostma_3/levels/8`; #10 `skill#/skchr_mostma_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_213_mostma/skills/2/levelUpCostCond/0`; #2 `character#/char_213_mostma/skills/2/levelUpCostCond/1`; #3 `character#/char_213_mostma/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_mostma` 莫斯提马证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_mostma`
  - 索引来源: `uniequip#/charEquip/char_213_mostma/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_mostma` 锁与匙之家** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_mostma`
  - 索引来源: `uniequip#/charEquip/char_213_mostma/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_mostma/phases/0`; 阶段 2: `battle_equip#/uniequip_002_mostma/phases/1`; 阶段 3: `battle_equip#/uniequip_002_mostma/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_mostma` 资深万国信使定制斗篷** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_mostma`
  - 索引来源: `uniequip#/charEquip/char_213_mostma/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_mostma/phases/0`; 阶段 2: `battle_equip#/uniequip_003_mostma/phases/1`; 阶段 3: `battle_equip#/uniequip_003_mostma/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1720497600`; uniEquipShowEnd=`1722484800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_213_mostma/talents` status=present；候选分别引用、不合并: `character#/char_213_mostma/talents/0/candidates/0`, `character#/char_213_mostma/talents/0/candidates/1`, `character#/char_213_mostma/talents/1/candidates/0`, `character#/char_213_mostma/talents/1/candidates/1`
- trait: `character#/char_213_mostma/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_213_mostma/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 16 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 格雷伊 — `char_253_greyy`

- 配置: `character#/char_253_greyy`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_253_greyy/phases/0`; index=1 maxLevel=60 `character#/char_253_greyy/phases/1`; index=2 maxLevel=70 `character#/char_253_greyy/phases/2`
- displayTokenDict: `character#/char_253_greyy/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_253_greyy/allSkillLvlup/0`, `character#/char_253_greyy/allSkillLvlup/1`, `character#/char_253_greyy/allSkillLvlup/2`, `character#/char_253_greyy/allSkillLvlup/3`, `character#/char_253_greyy/allSkillLvlup/4`, `character#/char_253_greyy/allSkillLvlup/5`
- **S1 `skcom_magic_rage[2]`** 绑定 `character#/char_253_greyy/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[2]/levels/0`; #2 `skill#/skcom_magic_rage[2]/levels/1`; #3 `skill#/skcom_magic_rage[2]/levels/2`; #4 `skill#/skcom_magic_rage[2]/levels/3`; #5 `skill#/skcom_magic_rage[2]/levels/4`; #6 `skill#/skcom_magic_rage[2]/levels/5`; #7 `skill#/skcom_magic_rage[2]/levels/6`; #8 `skill#/skcom_magic_rage[2]/levels/7`; #9 `skill#/skcom_magic_rage[2]/levels/8`; #10 `skill#/skcom_magic_rage[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_253_greyy/skills/0/levelUpCostCond/0`; #2 `character#/char_253_greyy/skills/0/levelUpCostCond/1`; #3 `character#/char_253_greyy/skills/0/levelUpCostCond/2`
- **S2 `skchr_greyy_2`** 绑定 `character#/char_253_greyy/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_greyy_2/levels/0`; #2 `skill#/skchr_greyy_2/levels/1`; #3 `skill#/skchr_greyy_2/levels/2`; #4 `skill#/skchr_greyy_2/levels/3`; #5 `skill#/skchr_greyy_2/levels/4`; #6 `skill#/skchr_greyy_2/levels/5`; #7 `skill#/skchr_greyy_2/levels/6`; #8 `skill#/skchr_greyy_2/levels/7`; #9 `skill#/skchr_greyy_2/levels/8`; #10 `skill#/skchr_greyy_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_253_greyy/skills/1/levelUpCostCond/0`; #2 `character#/char_253_greyy/skills/1/levelUpCostCond/1`; #3 `character#/char_253_greyy/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_greyy` 格雷伊证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_greyy`
  - 索引来源: `uniequip#/charEquip/char_253_greyy/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_greyy` 新的开始** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_greyy`
  - 索引来源: `uniequip#/charEquip/char_253_greyy/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_greyy/phases/0`; 阶段 2: `battle_equip#/uniequip_002_greyy/phases/1`; 阶段 3: `battle_equip#/uniequip_002_greyy/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_253_greyy/talents` status=present；候选分别引用、不合并: `character#/char_253_greyy/talents/0/candidates/0`, `character#/char_253_greyy/talents/0/candidates/1`
- trait: `character#/char_253_greyy/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_253_greyy/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 和弦 — `char_297_hamoni`

- 配置: `character#/char_297_hamoni`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_297_hamoni/phases/0`; index=1 maxLevel=70 `character#/char_297_hamoni/phases/1`; index=2 maxLevel=80 `character#/char_297_hamoni/phases/2`
- displayTokenDict: `character#/char_297_hamoni/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_297_hamoni/allSkillLvlup/0`, `character#/char_297_hamoni/allSkillLvlup/1`, `character#/char_297_hamoni/allSkillLvlup/2`, `character#/char_297_hamoni/allSkillLvlup/3`, `character#/char_297_hamoni/allSkillLvlup/4`, `character#/char_297_hamoni/allSkillLvlup/5`
- **S1 `skchr_hamoni_1`** 绑定 `character#/char_297_hamoni/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_hamoni_1/levels/0`; #2 `skill#/skchr_hamoni_1/levels/1`; #3 `skill#/skchr_hamoni_1/levels/2`; #4 `skill#/skchr_hamoni_1/levels/3`; #5 `skill#/skchr_hamoni_1/levels/4`; #6 `skill#/skchr_hamoni_1/levels/5`; #7 `skill#/skchr_hamoni_1/levels/6`; #8 `skill#/skchr_hamoni_1/levels/7`; #9 `skill#/skchr_hamoni_1/levels/8`; #10 `skill#/skchr_hamoni_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_297_hamoni/skills/0/levelUpCostCond/0`; #2 `character#/char_297_hamoni/skills/0/levelUpCostCond/1`; #3 `character#/char_297_hamoni/skills/0/levelUpCostCond/2`
- **S2 `skchr_hamoni_2`** 绑定 `character#/char_297_hamoni/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_hamoni_2/levels/0`; #2 `skill#/skchr_hamoni_2/levels/1`; #3 `skill#/skchr_hamoni_2/levels/2`; #4 `skill#/skchr_hamoni_2/levels/3`; #5 `skill#/skchr_hamoni_2/levels/4`; #6 `skill#/skchr_hamoni_2/levels/5`; #7 `skill#/skchr_hamoni_2/levels/6`; #8 `skill#/skchr_hamoni_2/levels/7`; #9 `skill#/skchr_hamoni_2/levels/8`; #10 `skill#/skchr_hamoni_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_297_hamoni/skills/1/levelUpCostCond/0`; #2 `character#/char_297_hamoni/skills/1/levelUpCostCond/1`; #3 `character#/char_297_hamoni/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_hamoni` 和弦证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_hamoni`
  - 索引来源: `uniequip#/charEquip/char_297_hamoni/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1671076800`; uniEquipShowEnd=`1671076800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_hamoni` 情报人员资料夹** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_hamoni`
  - 索引来源: `uniequip#/charEquip/char_297_hamoni/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_hamoni/phases/0`; 阶段 2: `battle_equip#/uniequip_002_hamoni/phases/1`; 阶段 3: `battle_equip#/uniequip_002_hamoni/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1671076800`; uniEquipShowEnd=`1671076800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_297_hamoni/talents` status=present；候选分别引用、不合并: `character#/char_297_hamoni/talents/0/candidates/0`, `character#/char_297_hamoni/talents/0/candidates/1`, `character#/char_297_hamoni/talents/0/candidates/2`, `character#/char_297_hamoni/talents/0/candidates/3`
- trait: `character#/char_297_hamoni/trait` status=present；候选分别引用、不合并: `character#/char_297_hamoni/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_297_hamoni/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 惊蛰 — `char_306_leizi`

- 配置: `character#/char_306_leizi`；分类=`operator_config`；profession=`CASTER`；子职业=`chain`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_306_leizi/phases/0`; index=1 maxLevel=70 `character#/char_306_leizi/phases/1`; index=2 maxLevel=80 `character#/char_306_leizi/phases/2`
- displayTokenDict: `character#/char_306_leizi/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_306_leizi/allSkillLvlup/0`, `character#/char_306_leizi/allSkillLvlup/1`, `character#/char_306_leizi/allSkillLvlup/2`, `character#/char_306_leizi/allSkillLvlup/3`, `character#/char_306_leizi/allSkillLvlup/4`, `character#/char_306_leizi/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_306_leizi/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_306_leizi/skills/0/levelUpCostCond/0`; #2 `character#/char_306_leizi/skills/0/levelUpCostCond/1`; #3 `character#/char_306_leizi/skills/0/levelUpCostCond/2`
- **S2 `skchr_leizi_2`** 绑定 `character#/char_306_leizi/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_leizi_2/levels/0`; #2 `skill#/skchr_leizi_2/levels/1`; #3 `skill#/skchr_leizi_2/levels/2`; #4 `skill#/skchr_leizi_2/levels/3`; #5 `skill#/skchr_leizi_2/levels/4`; #6 `skill#/skchr_leizi_2/levels/5`; #7 `skill#/skchr_leizi_2/levels/6`; #8 `skill#/skchr_leizi_2/levels/7`; #9 `skill#/skchr_leizi_2/levels/8`; #10 `skill#/skchr_leizi_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_306_leizi/skills/1/levelUpCostCond/0`; #2 `character#/char_306_leizi/skills/1/levelUpCostCond/1`; #3 `character#/char_306_leizi/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_leizi` 惊蛰证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_leizi`
  - 索引来源: `uniequip#/charEquip/char_306_leizi/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_leizi` “天地通明”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_leizi`
  - 索引来源: `uniequip#/charEquip/char_306_leizi/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_leizi/phases/0`; 阶段 2: `battle_equip#/uniequip_002_leizi/phases/1`; 阶段 3: `battle_equip#/uniequip_002_leizi/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_306_leizi/talents` status=present；候选分别引用、不合并: `character#/char_306_leizi/talents/0/candidates/0`, `character#/char_306_leizi/talents/0/candidates/1`, `character#/char_306_leizi/talents/0/candidates/2`, `character#/char_306_leizi/talents/0/candidates/3`
- trait: `character#/char_306_leizi/trait` status=present；候选分别引用、不合并: `character#/char_306_leizi/trait/candidates/0`, `character#/char_306_leizi/trait/candidates/1`
- 描述/trait 文本入口: `character#/char_306_leizi/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 卡达 — `char_328_cammou`

- 配置: `character#/char_328_cammou`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_328_cammou/phases/0`; index=1 maxLevel=60 `character#/char_328_cammou/phases/1`; index=2 maxLevel=70 `character#/char_328_cammou/phases/2`
- displayTokenDict: `character#/char_328_cammou/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_328_cammou/allSkillLvlup/0`, `character#/char_328_cammou/allSkillLvlup/1`, `character#/char_328_cammou/allSkillLvlup/2`, `character#/char_328_cammou/allSkillLvlup/3`, `character#/char_328_cammou/allSkillLvlup/4`, `character#/char_328_cammou/allSkillLvlup/5`
- **S1 `skcom_atk_up[2]`** 绑定 `character#/char_328_cammou/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[2]/levels/0`; #2 `skill#/skcom_atk_up[2]/levels/1`; #3 `skill#/skcom_atk_up[2]/levels/2`; #4 `skill#/skcom_atk_up[2]/levels/3`; #5 `skill#/skcom_atk_up[2]/levels/4`; #6 `skill#/skcom_atk_up[2]/levels/5`; #7 `skill#/skcom_atk_up[2]/levels/6`; #8 `skill#/skcom_atk_up[2]/levels/7`; #9 `skill#/skcom_atk_up[2]/levels/8`; #10 `skill#/skcom_atk_up[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_328_cammou/skills/0/levelUpCostCond/0`; #2 `character#/char_328_cammou/skills/0/levelUpCostCond/1`; #3 `character#/char_328_cammou/skills/0/levelUpCostCond/2`
- **S2 `skchr_cammou_2`** 绑定 `character#/char_328_cammou/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_cammou_2/levels/0`; #2 `skill#/skchr_cammou_2/levels/1`; #3 `skill#/skchr_cammou_2/levels/2`; #4 `skill#/skchr_cammou_2/levels/3`; #5 `skill#/skchr_cammou_2/levels/4`; #6 `skill#/skchr_cammou_2/levels/5`; #7 `skill#/skchr_cammou_2/levels/6`; #8 `skill#/skchr_cammou_2/levels/7`; #9 `skill#/skchr_cammou_2/levels/8`; #10 `skill#/skchr_cammou_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_328_cammou/skills/1/levelUpCostCond/0`; #2 `character#/char_328_cammou/skills/1/levelUpCostCond/1`; #3 `character#/char_328_cammou/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_cammou` 卡达证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_cammou`
  - 索引来源: `uniequip#/charEquip/char_328_cammou/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_cammou` 大菲林脱敏实验** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_cammou`
  - 索引来源: `uniequip#/charEquip/char_328_cammou/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_cammou/phases/0`; 阶段 2: `battle_equip#/uniequip_002_cammou/phases/1`; 阶段 3: `battle_equip#/uniequip_002_cammou/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_328_cammou/talents` status=present；候选分别引用、不合并: `character#/char_328_cammou/talents/0/candidates/0`, `character#/char_328_cammou/talents/0/candidates/1`
- trait: `character#/char_328_cammou/trait` status=present；候选分别引用、不合并: `character#/char_328_cammou/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_328_cammou/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 爱丽丝 — `char_338_iris`

- 配置: `character#/char_338_iris`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_338_iris/phases/0`; index=1 maxLevel=70 `character#/char_338_iris/phases/1`; index=2 maxLevel=80 `character#/char_338_iris/phases/2`
- displayTokenDict: `character#/char_338_iris/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_338_iris/allSkillLvlup/0`, `character#/char_338_iris/allSkillLvlup/1`, `character#/char_338_iris/allSkillLvlup/2`, `character#/char_338_iris/allSkillLvlup/3`, `character#/char_338_iris/allSkillLvlup/4`, `character#/char_338_iris/allSkillLvlup/5`
- **S1 `skchr_iris_1`** 绑定 `character#/char_338_iris/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_iris_1/levels/0`; #2 `skill#/skchr_iris_1/levels/1`; #3 `skill#/skchr_iris_1/levels/2`; #4 `skill#/skchr_iris_1/levels/3`; #5 `skill#/skchr_iris_1/levels/4`; #6 `skill#/skchr_iris_1/levels/5`; #7 `skill#/skchr_iris_1/levels/6`; #8 `skill#/skchr_iris_1/levels/7`; #9 `skill#/skchr_iris_1/levels/8`; #10 `skill#/skchr_iris_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_338_iris/skills/0/levelUpCostCond/0`; #2 `character#/char_338_iris/skills/0/levelUpCostCond/1`; #3 `character#/char_338_iris/skills/0/levelUpCostCond/2`
- **S2 `skchr_iris_2`** 绑定 `character#/char_338_iris/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_iris_2/levels/0`; #2 `skill#/skchr_iris_2/levels/1`; #3 `skill#/skchr_iris_2/levels/2`; #4 `skill#/skchr_iris_2/levels/3`; #5 `skill#/skchr_iris_2/levels/4`; #6 `skill#/skchr_iris_2/levels/5`; #7 `skill#/skchr_iris_2/levels/6`; #8 `skill#/skchr_iris_2/levels/7`; #9 `skill#/skchr_iris_2/levels/8`; #10 `skill#/skchr_iris_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_338_iris/skills/1/levelUpCostCond/0`; #2 `character#/char_338_iris/skills/1/levelUpCostCond/1`; #3 `character#/char_338_iris/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_iris` 爱丽丝证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_iris`
  - 索引来源: `uniequip#/charEquip/char_338_iris/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_iris` 梦之城堡立体书** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_iris`
  - 索引来源: `uniequip#/charEquip/char_338_iris/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_iris/phases/0`; 阶段 2: `battle_equip#/uniequip_002_iris/phases/1`; 阶段 3: `battle_equip#/uniequip_002_iris/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_338_iris/talents` status=present；候选分别引用、不合并: `character#/char_338_iris/talents/0/candidates/0`, `character#/char_338_iris/talents/0/candidates/1`, `character#/char_338_iris/talents/0/candidates/2`, `character#/char_338_iris/talents/0/candidates/3`
- trait: `character#/char_338_iris/trait` status=present；候选分别引用、不合并: `character#/char_338_iris/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_338_iris/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 寒檀 — `char_341_sntlla`

- 配置: `character#/char_341_sntlla`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_341_sntlla/phases/0`; index=1 maxLevel=70 `character#/char_341_sntlla/phases/1`; index=2 maxLevel=80 `character#/char_341_sntlla/phases/2`
- displayTokenDict: `character#/char_341_sntlla/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_341_sntlla/allSkillLvlup/0`, `character#/char_341_sntlla/allSkillLvlup/1`, `character#/char_341_sntlla/allSkillLvlup/2`, `character#/char_341_sntlla/allSkillLvlup/3`, `character#/char_341_sntlla/allSkillLvlup/4`, `character#/char_341_sntlla/allSkillLvlup/5`
- **S1 `skcom_quickattack[3]`** 绑定 `character#/char_341_sntlla/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_quickattack[3]/levels/0`; #2 `skill#/skcom_quickattack[3]/levels/1`; #3 `skill#/skcom_quickattack[3]/levels/2`; #4 `skill#/skcom_quickattack[3]/levels/3`; #5 `skill#/skcom_quickattack[3]/levels/4`; #6 `skill#/skcom_quickattack[3]/levels/5`; #7 `skill#/skcom_quickattack[3]/levels/6`; #8 `skill#/skcom_quickattack[3]/levels/7`; #9 `skill#/skcom_quickattack[3]/levels/8`; #10 `skill#/skcom_quickattack[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_341_sntlla/skills/0/levelUpCostCond/0`; #2 `character#/char_341_sntlla/skills/0/levelUpCostCond/1`; #3 `character#/char_341_sntlla/skills/0/levelUpCostCond/2`
- **S2 `skchr_sntlla_2`** 绑定 `character#/char_341_sntlla/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_sntlla_2/levels/0`; #2 `skill#/skchr_sntlla_2/levels/1`; #3 `skill#/skchr_sntlla_2/levels/2`; #4 `skill#/skchr_sntlla_2/levels/3`; #5 `skill#/skchr_sntlla_2/levels/4`; #6 `skill#/skchr_sntlla_2/levels/5`; #7 `skill#/skchr_sntlla_2/levels/6`; #8 `skill#/skchr_sntlla_2/levels/7`; #9 `skill#/skchr_sntlla_2/levels/8`; #10 `skill#/skchr_sntlla_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_341_sntlla/skills/1/levelUpCostCond/0`; #2 `character#/char_341_sntlla/skills/1/levelUpCostCond/1`; #3 `character#/char_341_sntlla/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_sntlla` 寒檀证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_sntlla`
  - 索引来源: `uniequip#/charEquip/char_341_sntlla/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1688616000`; uniEquipShowEnd=`1688616000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_sntlla` “冰焰”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_sntlla`
  - 索引来源: `uniequip#/charEquip/char_341_sntlla/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_sntlla/phases/0`; 阶段 2: `battle_equip#/uniequip_002_sntlla/phases/1`; 阶段 3: `battle_equip#/uniequip_002_sntlla/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1688616000`; uniEquipShowEnd=`1688616000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_341_sntlla/talents` status=present；候选分别引用、不合并: `character#/char_341_sntlla/talents/0/candidates/0`, `character#/char_341_sntlla/talents/0/candidates/1`, `character#/char_341_sntlla/talents/0/candidates/2`, `character#/char_341_sntlla/talents/0/candidates/3`
- trait: `character#/char_341_sntlla/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_341_sntlla/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 蜜蜡 — `char_344_beewax`

- 配置: `character#/char_344_beewax`；分类=`operator_config`；profession=`CASTER`；子职业=`phalanx`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_344_beewax/phases/0`; index=1 maxLevel=70 `character#/char_344_beewax/phases/1`; index=2 maxLevel=80 `character#/char_344_beewax/phases/2`
- displayTokenDict: `character#/char_344_beewax/displayTokenDict` = `{'token_10011_beewax_oblisk': True}`
- 共用技能升级项: `character#/char_344_beewax/allSkillLvlup/0`, `character#/char_344_beewax/allSkillLvlup/1`, `character#/char_344_beewax/allSkillLvlup/2`, `character#/char_344_beewax/allSkillLvlup/3`, `character#/char_344_beewax/allSkillLvlup/4`, `character#/char_344_beewax/allSkillLvlup/5`
- **S1 `skchr_beewax_1`** 绑定 `character#/char_344_beewax/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_beewax_1/levels/0`; #2 `skill#/skchr_beewax_1/levels/1`; #3 `skill#/skchr_beewax_1/levels/2`; #4 `skill#/skchr_beewax_1/levels/3`; #5 `skill#/skchr_beewax_1/levels/4`; #6 `skill#/skchr_beewax_1/levels/5`; #7 `skill#/skchr_beewax_1/levels/6`; #8 `skill#/skchr_beewax_1/levels/7`; #9 `skill#/skchr_beewax_1/levels/8`; #10 `skill#/skchr_beewax_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_344_beewax/skills/0/levelUpCostCond/0`; #2 `character#/char_344_beewax/skills/0/levelUpCostCond/1`; #3 `character#/char_344_beewax/skills/0/levelUpCostCond/2`
- **S2 `skchr_beewax_2`** 绑定 `character#/char_344_beewax/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_beewax_2/levels/0`; #2 `skill#/skchr_beewax_2/levels/1`; #3 `skill#/skchr_beewax_2/levels/2`; #4 `skill#/skchr_beewax_2/levels/3`; #5 `skill#/skchr_beewax_2/levels/4`; #6 `skill#/skchr_beewax_2/levels/5`; #7 `skill#/skchr_beewax_2/levels/6`; #8 `skill#/skchr_beewax_2/levels/7`; #9 `skill#/skchr_beewax_2/levels/8`; #10 `skill#/skchr_beewax_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_344_beewax/skills/1/levelUpCostCond/0`; #2 `character#/char_344_beewax/skills/1/levelUpCostCond/1`; #3 `character#/char_344_beewax/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_beewax` 蜜蜡证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_beewax`
  - 索引来源: `uniequip#/charEquip/char_344_beewax/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_beewax` “司祭的祝福”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_beewax`
  - 索引来源: `uniequip#/charEquip/char_344_beewax/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_beewax/phases/0`; 阶段 2: `battle_equip#/uniequip_002_beewax/phases/1`; 阶段 3: `battle_equip#/uniequip_002_beewax/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_344_beewax/talents` status=present；候选分别引用、不合并: `character#/char_344_beewax/talents/0/candidates/0`, `character#/char_344_beewax/talents/0/candidates/1`
- trait: `character#/char_344_beewax/trait` status=present；候选分别引用、不合并: `character#/char_344_beewax/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_344_beewax/description`
- 派生/单位引用 [displayTokenDict_key]: `character#/char_344_beewax/displayTokenDict/token_10011_beewax_oblisk` → `character#/token_10011_beewax_oblisk` [resolved]
- 派生/单位引用 [overrideTokenKey]: `character#/char_344_beewax/skills/1/overrideTokenKey` → `character#/token_10011_beewax_oblisk` [resolved]
- 递归可达单位: `token_10011_beewax_oblisk`；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 莱恩哈特 — `char_373_lionhd`

- 配置: `character#/char_373_lionhd`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_373_lionhd/phases/0`; index=1 maxLevel=70 `character#/char_373_lionhd/phases/1`; index=2 maxLevel=80 `character#/char_373_lionhd/phases/2`
- displayTokenDict: `character#/char_373_lionhd/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_373_lionhd/allSkillLvlup/0`, `character#/char_373_lionhd/allSkillLvlup/1`, `character#/char_373_lionhd/allSkillLvlup/2`, `character#/char_373_lionhd/allSkillLvlup/3`, `character#/char_373_lionhd/allSkillLvlup/4`, `character#/char_373_lionhd/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_373_lionhd/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_373_lionhd/skills/0/levelUpCostCond/0`; #2 `character#/char_373_lionhd/skills/0/levelUpCostCond/1`; #3 `character#/char_373_lionhd/skills/0/levelUpCostCond/2`
- **S2 `skchr_lionhd_2`** 绑定 `character#/char_373_lionhd/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_lionhd_2/levels/0`; #2 `skill#/skchr_lionhd_2/levels/1`; #3 `skill#/skchr_lionhd_2/levels/2`; #4 `skill#/skchr_lionhd_2/levels/3`; #5 `skill#/skchr_lionhd_2/levels/4`; #6 `skill#/skchr_lionhd_2/levels/5`; #7 `skill#/skchr_lionhd_2/levels/6`; #8 `skill#/skchr_lionhd_2/levels/7`; #9 `skill#/skchr_lionhd_2/levels/8`; #10 `skill#/skchr_lionhd_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_373_lionhd/skills/1/levelUpCostCond/0`; #2 `character#/char_373_lionhd/skills/1/levelUpCostCond/1`; #3 `character#/char_373_lionhd/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_lionhd` 莱恩哈特证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_lionhd`
  - 索引来源: `uniequip#/charEquip/char_373_lionhd/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_lionhd` 传承与开拓** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_lionhd`
  - 索引来源: `uniequip#/charEquip/char_373_lionhd/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_lionhd/phases/0`; 阶段 2: `battle_equip#/uniequip_002_lionhd/phases/1`; 阶段 3: `battle_equip#/uniequip_002_lionhd/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1647316800`; uniEquipShowEnd=`1647316800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_373_lionhd/talents` status=present；候选分别引用、不合并: `character#/char_373_lionhd/talents/0/candidates/0`, `character#/char_373_lionhd/talents/0/candidates/1`, `character#/char_373_lionhd/talents/0/candidates/2`, `character#/char_373_lionhd/talents/0/candidates/3`
- trait: `character#/char_373_lionhd/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_373_lionhd/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 16 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 澄闪 — `char_377_gdglow`

- 配置: `character#/char_377_gdglow`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_377_gdglow/phases/0`; index=1 maxLevel=80 `character#/char_377_gdglow/phases/1`; index=2 maxLevel=90 `character#/char_377_gdglow/phases/2`
- displayTokenDict: `character#/char_377_gdglow/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_377_gdglow/allSkillLvlup/0`, `character#/char_377_gdglow/allSkillLvlup/1`, `character#/char_377_gdglow/allSkillLvlup/2`, `character#/char_377_gdglow/allSkillLvlup/3`, `character#/char_377_gdglow/allSkillLvlup/4`, `character#/char_377_gdglow/allSkillLvlup/5`
- **S1 `skchr_gdglow_1`** 绑定 `character#/char_377_gdglow/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_gdglow_1/levels/0`; #2 `skill#/skchr_gdglow_1/levels/1`; #3 `skill#/skchr_gdglow_1/levels/2`; #4 `skill#/skchr_gdglow_1/levels/3`; #5 `skill#/skchr_gdglow_1/levels/4`; #6 `skill#/skchr_gdglow_1/levels/5`; #7 `skill#/skchr_gdglow_1/levels/6`; #8 `skill#/skchr_gdglow_1/levels/7`; #9 `skill#/skchr_gdglow_1/levels/8`; #10 `skill#/skchr_gdglow_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_377_gdglow/skills/0/levelUpCostCond/0`; #2 `character#/char_377_gdglow/skills/0/levelUpCostCond/1`; #3 `character#/char_377_gdglow/skills/0/levelUpCostCond/2`
- **S2 `skchr_gdglow_2`** 绑定 `character#/char_377_gdglow/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_gdglow_2/levels/0`; #2 `skill#/skchr_gdglow_2/levels/1`; #3 `skill#/skchr_gdglow_2/levels/2`; #4 `skill#/skchr_gdglow_2/levels/3`; #5 `skill#/skchr_gdglow_2/levels/4`; #6 `skill#/skchr_gdglow_2/levels/5`; #7 `skill#/skchr_gdglow_2/levels/6`; #8 `skill#/skchr_gdglow_2/levels/7`; #9 `skill#/skchr_gdglow_2/levels/8`; #10 `skill#/skchr_gdglow_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_377_gdglow/skills/1/levelUpCostCond/0`; #2 `character#/char_377_gdglow/skills/1/levelUpCostCond/1`; #3 `character#/char_377_gdglow/skills/1/levelUpCostCond/2`
- **S3 `skchr_gdglow_3`** 绑定 `character#/char_377_gdglow/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_gdglow_3/levels/0`; #2 `skill#/skchr_gdglow_3/levels/1`; #3 `skill#/skchr_gdglow_3/levels/2`; #4 `skill#/skchr_gdglow_3/levels/3`; #5 `skill#/skchr_gdglow_3/levels/4`; #6 `skill#/skchr_gdglow_3/levels/5`; #7 `skill#/skchr_gdglow_3/levels/6`; #8 `skill#/skchr_gdglow_3/levels/7`; #9 `skill#/skchr_gdglow_3/levels/8`; #10 `skill#/skchr_gdglow_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_377_gdglow/skills/2/levelUpCostCond/0`; #2 `character#/char_377_gdglow/skills/2/levelUpCostCond/1`; #3 `character#/char_377_gdglow/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_gdglow` 澄闪证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_gdglow`
  - 索引来源: `uniequip#/charEquip/char_377_gdglow/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_gdglow` “辛劳之翼”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_gdglow`
  - 索引来源: `uniequip#/charEquip/char_377_gdglow/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_gdglow/phases/0`; 阶段 2: `battle_equip#/uniequip_002_gdglow/phases/1`; 阶段 3: `battle_equip#/uniequip_002_gdglow/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_gdglow` 梦想终将实现** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_gdglow`
  - 索引来源: `uniequip#/charEquip/char_377_gdglow/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_gdglow/phases/0`; 阶段 2: `battle_equip#/uniequip_003_gdglow/phases/1`; 阶段 3: `battle_equip#/uniequip_003_gdglow/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1751947200`; uniEquipShowEnd=`1754107200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_377_gdglow/talents` status=present；候选分别引用、不合并: `character#/char_377_gdglow/talents/0/candidates/0`, `character#/char_377_gdglow/talents/0/candidates/1`, `character#/char_377_gdglow/talents/0/candidates/2`, `character#/char_377_gdglow/talents/0/candidates/3`, `character#/char_377_gdglow/talents/1/candidates/0`, `character#/char_377_gdglow/talents/1/candidates/1`
- trait: `character#/char_377_gdglow/trait` status=present；候选分别引用、不合并: `character#/char_377_gdglow/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_377_gdglow/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 薄绿 — `char_388_mint`

- 配置: `character#/char_388_mint`；分类=`operator_config`；profession=`CASTER`；子职业=`phalanx`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_388_mint/phases/0`; index=1 maxLevel=70 `character#/char_388_mint/phases/1`; index=2 maxLevel=80 `character#/char_388_mint/phases/2`
- displayTokenDict: `character#/char_388_mint/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_388_mint/allSkillLvlup/0`, `character#/char_388_mint/allSkillLvlup/1`, `character#/char_388_mint/allSkillLvlup/2`, `character#/char_388_mint/allSkillLvlup/3`, `character#/char_388_mint/allSkillLvlup/4`, `character#/char_388_mint/allSkillLvlup/5`
- **S1 `skchr_mint_1`** 绑定 `character#/char_388_mint/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_mint_1/levels/0`; #2 `skill#/skchr_mint_1/levels/1`; #3 `skill#/skchr_mint_1/levels/2`; #4 `skill#/skchr_mint_1/levels/3`; #5 `skill#/skchr_mint_1/levels/4`; #6 `skill#/skchr_mint_1/levels/5`; #7 `skill#/skchr_mint_1/levels/6`; #8 `skill#/skchr_mint_1/levels/7`; #9 `skill#/skchr_mint_1/levels/8`; #10 `skill#/skchr_mint_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_388_mint/skills/0/levelUpCostCond/0`; #2 `character#/char_388_mint/skills/0/levelUpCostCond/1`; #3 `character#/char_388_mint/skills/0/levelUpCostCond/2`
- **S2 `skchr_mint_2`** 绑定 `character#/char_388_mint/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_mint_2/levels/0`; #2 `skill#/skchr_mint_2/levels/1`; #3 `skill#/skchr_mint_2/levels/2`; #4 `skill#/skchr_mint_2/levels/3`; #5 `skill#/skchr_mint_2/levels/4`; #6 `skill#/skchr_mint_2/levels/5`; #7 `skill#/skchr_mint_2/levels/6`; #8 `skill#/skchr_mint_2/levels/7`; #9 `skill#/skchr_mint_2/levels/8`; #10 `skill#/skchr_mint_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_388_mint/skills/1/levelUpCostCond/0`; #2 `character#/char_388_mint/skills/1/levelUpCostCond/1`; #3 `character#/char_388_mint/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_mint` 薄绿证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_mint`
  - 索引来源: `uniequip#/charEquip/char_388_mint/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_mint` 注意力保持装置** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_mint`
  - 索引来源: `uniequip#/charEquip/char_388_mint/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_mint/phases/0`; 阶段 2: `battle_equip#/uniequip_002_mint/phases/1`; 阶段 3: `battle_equip#/uniequip_002_mint/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_388_mint/talents` status=present；候选分别引用、不合并: `character#/char_388_mint/talents/0/candidates/0`, `character#/char_388_mint/talents/0/candidates/1`, `character#/char_388_mint/talents/0/candidates/2`, `character#/char_388_mint/talents/0/candidates/3`
- trait: `character#/char_388_mint/trait` status=present；候选分别引用、不合并: `character#/char_388_mint/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_388_mint/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 21 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 布丁 — `char_4004_pudd`

- 配置: `character#/char_4004_pudd`；分类=`operator_config`；profession=`CASTER`；子职业=`chain`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_4004_pudd/phases/0`; index=1 maxLevel=60 `character#/char_4004_pudd/phases/1`; index=2 maxLevel=70 `character#/char_4004_pudd/phases/2`
- displayTokenDict: `character#/char_4004_pudd/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4004_pudd/allSkillLvlup/0`, `character#/char_4004_pudd/allSkillLvlup/1`, `character#/char_4004_pudd/allSkillLvlup/2`, `character#/char_4004_pudd/allSkillLvlup/3`, `character#/char_4004_pudd/allSkillLvlup/4`, `character#/char_4004_pudd/allSkillLvlup/5`
- **S1 `skcom_magic_rage[2]`** 绑定 `character#/char_4004_pudd/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[2]/levels/0`; #2 `skill#/skcom_magic_rage[2]/levels/1`; #3 `skill#/skcom_magic_rage[2]/levels/2`; #4 `skill#/skcom_magic_rage[2]/levels/3`; #5 `skill#/skcom_magic_rage[2]/levels/4`; #6 `skill#/skcom_magic_rage[2]/levels/5`; #7 `skill#/skcom_magic_rage[2]/levels/6`; #8 `skill#/skcom_magic_rage[2]/levels/7`; #9 `skill#/skcom_magic_rage[2]/levels/8`; #10 `skill#/skcom_magic_rage[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4004_pudd/skills/0/levelUpCostCond/0`; #2 `character#/char_4004_pudd/skills/0/levelUpCostCond/1`; #3 `character#/char_4004_pudd/skills/0/levelUpCostCond/2`
- **S2 `skchr_pudd_2`** 绑定 `character#/char_4004_pudd/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_pudd_2/levels/0`; #2 `skill#/skchr_pudd_2/levels/1`; #3 `skill#/skchr_pudd_2/levels/2`; #4 `skill#/skchr_pudd_2/levels/3`; #5 `skill#/skchr_pudd_2/levels/4`; #6 `skill#/skchr_pudd_2/levels/5`; #7 `skill#/skchr_pudd_2/levels/6`; #8 `skill#/skchr_pudd_2/levels/7`; #9 `skill#/skchr_pudd_2/levels/8`; #10 `skill#/skchr_pudd_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4004_pudd/skills/1/levelUpCostCond/0`; #2 `character#/char_4004_pudd/skills/1/levelUpCostCond/1`; #3 `character#/char_4004_pudd/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_pudd` 布丁证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_pudd`
  - 索引来源: `uniequip#/charEquip/char_4004_pudd/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_pudd` 便携测电设备** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_pudd`
  - 索引来源: `uniequip#/charEquip/char_4004_pudd/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_pudd/phases/0`; 阶段 2: `battle_equip#/uniequip_002_pudd/phases/1`; 阶段 3: `battle_equip#/uniequip_002_pudd/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4004_pudd/talents` status=present；候选分别引用、不合并: `character#/char_4004_pudd/talents/0/candidates/0`, `character#/char_4004_pudd/talents/0/candidates/1`
- trait: `character#/char_4004_pudd/trait` status=present；候选分别引用、不合并: `character#/char_4004_pudd/trait/candidates/0`, `character#/char_4004_pudd/trait/candidates/1`
- 描述/trait 文本入口: `character#/char_4004_pudd/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 耶拉 — `char_4013_kjera`

- 配置: `character#/char_4013_kjera`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4013_kjera/phases/0`; index=1 maxLevel=70 `character#/char_4013_kjera/phases/1`; index=2 maxLevel=80 `character#/char_4013_kjera/phases/2`
- displayTokenDict: `character#/char_4013_kjera/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4013_kjera/allSkillLvlup/0`, `character#/char_4013_kjera/allSkillLvlup/1`, `character#/char_4013_kjera/allSkillLvlup/2`, `character#/char_4013_kjera/allSkillLvlup/3`, `character#/char_4013_kjera/allSkillLvlup/4`, `character#/char_4013_kjera/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_4013_kjera/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4013_kjera/skills/0/levelUpCostCond/0`; #2 `character#/char_4013_kjera/skills/0/levelUpCostCond/1`; #3 `character#/char_4013_kjera/skills/0/levelUpCostCond/2`
- **S2 `skchr_kjera_2`** 绑定 `character#/char_4013_kjera/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_kjera_2/levels/0`; #2 `skill#/skchr_kjera_2/levels/1`; #3 `skill#/skchr_kjera_2/levels/2`; #4 `skill#/skchr_kjera_2/levels/3`; #5 `skill#/skchr_kjera_2/levels/4`; #6 `skill#/skchr_kjera_2/levels/5`; #7 `skill#/skchr_kjera_2/levels/6`; #8 `skill#/skchr_kjera_2/levels/7`; #9 `skill#/skchr_kjera_2/levels/8`; #10 `skill#/skchr_kjera_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4013_kjera/skills/1/levelUpCostCond/0`; #2 `character#/char_4013_kjera/skills/1/levelUpCostCond/1`; #3 `character#/char_4013_kjera/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_kjera` 耶拉证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_kjera`
  - 索引来源: `uniequip#/charEquip/char_4013_kjera/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_kjera` 以雪为线** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_kjera`
  - 索引来源: `uniequip#/charEquip/char_4013_kjera/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_kjera/phases/0`; 阶段 2: `battle_equip#/uniequip_002_kjera/phases/1`; 阶段 3: `battle_equip#/uniequip_002_kjera/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4013_kjera/talents` status=present；候选分别引用、不合并: `character#/char_4013_kjera/talents/0/candidates/0`, `character#/char_4013_kjera/talents/0/candidates/1`, `character#/char_4013_kjera/talents/0/candidates/2`, `character#/char_4013_kjera/talents/0/candidates/3`
- trait: `character#/char_4013_kjera/trait` status=present；候选分别引用、不合并: `character#/char_4013_kjera/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4013_kjera/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 霍尔海雅 — `char_4027_heyak`

- 配置: `character#/char_4027_heyak`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4027_heyak/phases/0`; index=1 maxLevel=80 `character#/char_4027_heyak/phases/1`; index=2 maxLevel=90 `character#/char_4027_heyak/phases/2`
- displayTokenDict: `character#/char_4027_heyak/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4027_heyak/allSkillLvlup/0`, `character#/char_4027_heyak/allSkillLvlup/1`, `character#/char_4027_heyak/allSkillLvlup/2`, `character#/char_4027_heyak/allSkillLvlup/3`, `character#/char_4027_heyak/allSkillLvlup/4`, `character#/char_4027_heyak/allSkillLvlup/5`
- **S1 `skchr_heyak_1`** 绑定 `character#/char_4027_heyak/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_heyak_1/levels/0`; #2 `skill#/skchr_heyak_1/levels/1`; #3 `skill#/skchr_heyak_1/levels/2`; #4 `skill#/skchr_heyak_1/levels/3`; #5 `skill#/skchr_heyak_1/levels/4`; #6 `skill#/skchr_heyak_1/levels/5`; #7 `skill#/skchr_heyak_1/levels/6`; #8 `skill#/skchr_heyak_1/levels/7`; #9 `skill#/skchr_heyak_1/levels/8`; #10 `skill#/skchr_heyak_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4027_heyak/skills/0/levelUpCostCond/0`; #2 `character#/char_4027_heyak/skills/0/levelUpCostCond/1`; #3 `character#/char_4027_heyak/skills/0/levelUpCostCond/2`
- **S2 `skchr_heyak_2`** 绑定 `character#/char_4027_heyak/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_heyak_2/levels/0`; #2 `skill#/skchr_heyak_2/levels/1`; #3 `skill#/skchr_heyak_2/levels/2`; #4 `skill#/skchr_heyak_2/levels/3`; #5 `skill#/skchr_heyak_2/levels/4`; #6 `skill#/skchr_heyak_2/levels/5`; #7 `skill#/skchr_heyak_2/levels/6`; #8 `skill#/skchr_heyak_2/levels/7`; #9 `skill#/skchr_heyak_2/levels/8`; #10 `skill#/skchr_heyak_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4027_heyak/skills/1/levelUpCostCond/0`; #2 `character#/char_4027_heyak/skills/1/levelUpCostCond/1`; #3 `character#/char_4027_heyak/skills/1/levelUpCostCond/2`
- **S3 `skchr_heyak_3`** 绑定 `character#/char_4027_heyak/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_heyak_3/levels/0`; #2 `skill#/skchr_heyak_3/levels/1`; #3 `skill#/skchr_heyak_3/levels/2`; #4 `skill#/skchr_heyak_3/levels/3`; #5 `skill#/skchr_heyak_3/levels/4`; #6 `skill#/skchr_heyak_3/levels/5`; #7 `skill#/skchr_heyak_3/levels/6`; #8 `skill#/skchr_heyak_3/levels/7`; #9 `skill#/skchr_heyak_3/levels/8`; #10 `skill#/skchr_heyak_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4027_heyak/skills/2/levelUpCostCond/0`; #2 `character#/char_4027_heyak/skills/2/levelUpCostCond/1`; #3 `character#/char_4027_heyak/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_heyak` 霍尔海雅证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_heyak`
  - 索引来源: `uniequip#/charEquip/char_4027_heyak/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1682913600`; uniEquipShowEnd=`1682913600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_heyak` “图书馆”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_heyak`
  - 索引来源: `uniequip#/charEquip/char_4027_heyak/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_heyak/phases/0`; 阶段 2: `battle_equip#/uniequip_002_heyak/phases/1`; 阶段 3: `battle_equip#/uniequip_002_heyak/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1682913600`; uniEquipShowEnd=`1682913600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_heyak` 羽蛇的时间博物馆** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_heyak`
  - 索引来源: `uniequip#/charEquip/char_4027_heyak/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_heyak/phases/0`; 阶段 2: `battle_equip#/uniequip_003_heyak/phases/1`; 阶段 3: `battle_equip#/uniequip_003_heyak/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1712808000`; uniEquipShowEnd=`1714536000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_004_heyak` 霍尔海雅特限证章** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_004_heyak`
  - 索引来源: `uniequip#/charEquip/char_4027_heyak/3`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_004_heyak/phases/0`; 阶段 2: `battle_equip#/uniequip_004_heyak/phases/1`; 阶段 3: `battle_equip#/uniequip_004_heyak/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1761951600`; uniEquipShowEnd=`1764889200`; isSpecialEquip=`True`; specialEquipDesc=`适配限定模式`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/0/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/1/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/1/parts/3/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/2/parts/1/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/2/parts/3/validInGameTag`=`roguelike`
  - 未解释限制: `battle_equip#/uniequip_004_heyak/phases/2/parts/4/validInGameTag`=`roguelike`
- talents: `character#/char_4027_heyak/talents` status=present；候选分别引用、不合并: `character#/char_4027_heyak/talents/0/candidates/0`, `character#/char_4027_heyak/talents/0/candidates/1`, `character#/char_4027_heyak/talents/0/candidates/2`, `character#/char_4027_heyak/talents/0/candidates/3`, `character#/char_4027_heyak/talents/1/candidates/0`
- trait: `character#/char_4027_heyak/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4027_heyak/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `special_module_scope_not_audited`: `uniequip#/equipDict/uniequip_004_heyak` — 特殊模组限制未核对，不能直接当作普通场景合法候选。

### 复奏 — `char_4031_liesel`

- 配置: `character#/char_4031_liesel`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4031_liesel/phases/0`; index=1 maxLevel=70 `character#/char_4031_liesel/phases/1`; index=2 maxLevel=80 `character#/char_4031_liesel/phases/2`
- displayTokenDict: `character#/char_4031_liesel/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4031_liesel/allSkillLvlup/0`, `character#/char_4031_liesel/allSkillLvlup/1`, `character#/char_4031_liesel/allSkillLvlup/2`, `character#/char_4031_liesel/allSkillLvlup/3`, `character#/char_4031_liesel/allSkillLvlup/4`, `character#/char_4031_liesel/allSkillLvlup/5`
- **S1 `skchr_liesel_1`** 绑定 `character#/char_4031_liesel/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_liesel_1/levels/0`; #2 `skill#/skchr_liesel_1/levels/1`; #3 `skill#/skchr_liesel_1/levels/2`; #4 `skill#/skchr_liesel_1/levels/3`; #5 `skill#/skchr_liesel_1/levels/4`; #6 `skill#/skchr_liesel_1/levels/5`; #7 `skill#/skchr_liesel_1/levels/6`; #8 `skill#/skchr_liesel_1/levels/7`; #9 `skill#/skchr_liesel_1/levels/8`; #10 `skill#/skchr_liesel_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4031_liesel/skills/0/levelUpCostCond/0`; #2 `character#/char_4031_liesel/skills/0/levelUpCostCond/1`; #3 `character#/char_4031_liesel/skills/0/levelUpCostCond/2`
- **S2 `skchr_liesel_2`** 绑定 `character#/char_4031_liesel/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_liesel_2/levels/0`; #2 `skill#/skchr_liesel_2/levels/1`; #3 `skill#/skchr_liesel_2/levels/2`; #4 `skill#/skchr_liesel_2/levels/3`; #5 `skill#/skchr_liesel_2/levels/4`; #6 `skill#/skchr_liesel_2/levels/5`; #7 `skill#/skchr_liesel_2/levels/6`; #8 `skill#/skchr_liesel_2/levels/7`; #9 `skill#/skchr_liesel_2/levels/8`; #10 `skill#/skchr_liesel_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4031_liesel/skills/1/levelUpCostCond/0`; #2 `character#/char_4031_liesel/skills/1/levelUpCostCond/1`; #3 `character#/char_4031_liesel/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_liesel` 复奏证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_liesel`
  - 索引来源: `uniequip#/charEquip/char_4031_liesel/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1773097200`; uniEquipShowEnd=`1775516400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_liesel` “暮约”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_liesel`
  - 索引来源: `uniequip#/charEquip/char_4031_liesel/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_liesel/phases/0`; 阶段 2: `battle_equip#/uniequip_002_liesel/phases/1`; 阶段 3: `battle_equip#/uniequip_002_liesel/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1773097200`; uniEquipShowEnd=`1775516400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4031_liesel/talents` status=present；候选分别引用、不合并: `character#/char_4031_liesel/talents/0/candidates/0`, `character#/char_4031_liesel/talents/0/candidates/1`, `character#/char_4031_liesel/talents/0/candidates/2`, `character#/char_4031_liesel/talents/0/candidates/3`
- trait: `character#/char_4031_liesel/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4031_liesel/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 洛洛 — `char_4040_rockr`

- 配置: `character#/char_4040_rockr`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4040_rockr/phases/0`; index=1 maxLevel=70 `character#/char_4040_rockr/phases/1`; index=2 maxLevel=80 `character#/char_4040_rockr/phases/2`
- displayTokenDict: `character#/char_4040_rockr/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4040_rockr/allSkillLvlup/0`, `character#/char_4040_rockr/allSkillLvlup/1`, `character#/char_4040_rockr/allSkillLvlup/2`, `character#/char_4040_rockr/allSkillLvlup/3`, `character#/char_4040_rockr/allSkillLvlup/4`, `character#/char_4040_rockr/allSkillLvlup/5`
- **S1 `skcom_magic_rage[3]`** 绑定 `character#/char_4040_rockr/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[3]/levels/0`; #2 `skill#/skcom_magic_rage[3]/levels/1`; #3 `skill#/skcom_magic_rage[3]/levels/2`; #4 `skill#/skcom_magic_rage[3]/levels/3`; #5 `skill#/skcom_magic_rage[3]/levels/4`; #6 `skill#/skcom_magic_rage[3]/levels/5`; #7 `skill#/skcom_magic_rage[3]/levels/6`; #8 `skill#/skcom_magic_rage[3]/levels/7`; #9 `skill#/skcom_magic_rage[3]/levels/8`; #10 `skill#/skcom_magic_rage[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4040_rockr/skills/0/levelUpCostCond/0`; #2 `character#/char_4040_rockr/skills/0/levelUpCostCond/1`; #3 `character#/char_4040_rockr/skills/0/levelUpCostCond/2`
- **S2 `skchr_rockr_2`** 绑定 `character#/char_4040_rockr/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_rockr_2/levels/0`; #2 `skill#/skchr_rockr_2/levels/1`; #3 `skill#/skchr_rockr_2/levels/2`; #4 `skill#/skchr_rockr_2/levels/3`; #5 `skill#/skchr_rockr_2/levels/4`; #6 `skill#/skchr_rockr_2/levels/5`; #7 `skill#/skchr_rockr_2/levels/6`; #8 `skill#/skchr_rockr_2/levels/7`; #9 `skill#/skchr_rockr_2/levels/8`; #10 `skill#/skchr_rockr_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4040_rockr/skills/1/levelUpCostCond/0`; #2 `character#/char_4040_rockr/skills/1/levelUpCostCond/1`; #3 `character#/char_4040_rockr/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_rockr` 洛洛证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_rockr`
  - 索引来源: `uniequip#/charEquip/char_4040_rockr/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_rockr` 未命名的无人机** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_rockr`
  - 索引来源: `uniequip#/charEquip/char_4040_rockr/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_rockr/phases/0`; 阶段 2: `battle_equip#/uniequip_002_rockr/phases/1`; 阶段 3: `battle_equip#/uniequip_002_rockr/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4040_rockr/talents` status=present；候选分别引用、不合并: `character#/char_4040_rockr/talents/0/candidates/0`, `character#/char_4040_rockr/talents/0/candidates/1`, `character#/char_4040_rockr/talents/0/candidates/2`, `character#/char_4040_rockr/talents/0/candidates/3`
- trait: `character#/char_4040_rockr/trait` status=present；候选分别引用、不合并: `character#/char_4040_rockr/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4040_rockr/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 黑键 — `char_4046_ebnhlz`

- 配置: `character#/char_4046_ebnhlz`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4046_ebnhlz/phases/0`; index=1 maxLevel=80 `character#/char_4046_ebnhlz/phases/1`; index=2 maxLevel=90 `character#/char_4046_ebnhlz/phases/2`
- displayTokenDict: `character#/char_4046_ebnhlz/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4046_ebnhlz/allSkillLvlup/0`, `character#/char_4046_ebnhlz/allSkillLvlup/1`, `character#/char_4046_ebnhlz/allSkillLvlup/2`, `character#/char_4046_ebnhlz/allSkillLvlup/3`, `character#/char_4046_ebnhlz/allSkillLvlup/4`, `character#/char_4046_ebnhlz/allSkillLvlup/5`
- **S1 `skchr_ebnhlz_1`** 绑定 `character#/char_4046_ebnhlz/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_ebnhlz_1/levels/0`; #2 `skill#/skchr_ebnhlz_1/levels/1`; #3 `skill#/skchr_ebnhlz_1/levels/2`; #4 `skill#/skchr_ebnhlz_1/levels/3`; #5 `skill#/skchr_ebnhlz_1/levels/4`; #6 `skill#/skchr_ebnhlz_1/levels/5`; #7 `skill#/skchr_ebnhlz_1/levels/6`; #8 `skill#/skchr_ebnhlz_1/levels/7`; #9 `skill#/skchr_ebnhlz_1/levels/8`; #10 `skill#/skchr_ebnhlz_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4046_ebnhlz/skills/0/levelUpCostCond/0`; #2 `character#/char_4046_ebnhlz/skills/0/levelUpCostCond/1`; #3 `character#/char_4046_ebnhlz/skills/0/levelUpCostCond/2`
- **S2 `skchr_ebnhlz_2`** 绑定 `character#/char_4046_ebnhlz/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_ebnhlz_2/levels/0`; #2 `skill#/skchr_ebnhlz_2/levels/1`; #3 `skill#/skchr_ebnhlz_2/levels/2`; #4 `skill#/skchr_ebnhlz_2/levels/3`; #5 `skill#/skchr_ebnhlz_2/levels/4`; #6 `skill#/skchr_ebnhlz_2/levels/5`; #7 `skill#/skchr_ebnhlz_2/levels/6`; #8 `skill#/skchr_ebnhlz_2/levels/7`; #9 `skill#/skchr_ebnhlz_2/levels/8`; #10 `skill#/skchr_ebnhlz_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4046_ebnhlz/skills/1/levelUpCostCond/0`; #2 `character#/char_4046_ebnhlz/skills/1/levelUpCostCond/1`; #3 `character#/char_4046_ebnhlz/skills/1/levelUpCostCond/2`
- **S3 `skchr_ebnhlz_3`** 绑定 `character#/char_4046_ebnhlz/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_ebnhlz_3/levels/0`; #2 `skill#/skchr_ebnhlz_3/levels/1`; #3 `skill#/skchr_ebnhlz_3/levels/2`; #4 `skill#/skchr_ebnhlz_3/levels/3`; #5 `skill#/skchr_ebnhlz_3/levels/4`; #6 `skill#/skchr_ebnhlz_3/levels/5`; #7 `skill#/skchr_ebnhlz_3/levels/6`; #8 `skill#/skchr_ebnhlz_3/levels/7`; #9 `skill#/skchr_ebnhlz_3/levels/8`; #10 `skill#/skchr_ebnhlz_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4046_ebnhlz/skills/2/levelUpCostCond/0`; #2 `character#/char_4046_ebnhlz/skills/2/levelUpCostCond/1`; #3 `character#/char_4046_ebnhlz/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_ebnhlz` 黑键证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_ebnhlz`
  - 索引来源: `uniequip#/charEquip/char_4046_ebnhlz/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_ebnhlz` 源石骰子收纳盒** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_ebnhlz`
  - 索引来源: `uniequip#/charEquip/char_4046_ebnhlz/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_ebnhlz/phases/0`; 阶段 2: `battle_equip#/uniequip_002_ebnhlz/phases/1`; 阶段 3: `battle_equip#/uniequip_002_ebnhlz/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_ebnhlz` “乐理阐释者”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_ebnhlz`
  - 索引来源: `uniequip#/charEquip/char_4046_ebnhlz/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_ebnhlz/phases/0`; 阶段 2: `battle_equip#/uniequip_003_ebnhlz/phases/1`; 阶段 3: `battle_equip#/uniequip_003_ebnhlz/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1662609600`; uniEquipShowEnd=`1662609600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_004_ebnhlz` 朽坏传承** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_004_ebnhlz`
  - 索引来源: `uniequip#/charEquip/char_4046_ebnhlz/3`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_004_ebnhlz/phases/0`; 阶段 2: `battle_equip#/uniequip_004_ebnhlz/phases/1`; 阶段 3: `battle_equip#/uniequip_004_ebnhlz/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1696737600`; uniEquipShowEnd=`1698811200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4046_ebnhlz/talents` status=present；候选分别引用、不合并: `character#/char_4046_ebnhlz/talents/0/candidates/0`, `character#/char_4046_ebnhlz/talents/0/candidates/1`, `character#/char_4046_ebnhlz/talents/1/candidates/0`, `character#/char_4046_ebnhlz/talents/1/candidates/1`
- trait: `character#/char_4046_ebnhlz/trait` status=present；候选分别引用、不合并: `character#/char_4046_ebnhlz/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4046_ebnhlz/description`
- 派生/单位引用 [overrideTokenKey]: `character#/char_4046_ebnhlz/skills/1/overrideTokenKey` → `character#/token_10024_ebnhlz_rcube` [resolved]
- 递归可达单位: `token_10024_ebnhlz_rcube`；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 协律 — `char_4051_akkord`

- 配置: `character#/char_4051_akkord`；分类=`operator_config`；profession=`CASTER`；子职业=`blastcaster`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_4051_akkord/phases/0`; index=1 maxLevel=60 `character#/char_4051_akkord/phases/1`; index=2 maxLevel=70 `character#/char_4051_akkord/phases/2`
- displayTokenDict: `character#/char_4051_akkord/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4051_akkord/allSkillLvlup/0`, `character#/char_4051_akkord/allSkillLvlup/1`, `character#/char_4051_akkord/allSkillLvlup/2`, `character#/char_4051_akkord/allSkillLvlup/3`, `character#/char_4051_akkord/allSkillLvlup/4`, `character#/char_4051_akkord/allSkillLvlup/5`
- **S1 `skchr_akkord_1`** 绑定 `character#/char_4051_akkord/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_akkord_1/levels/0`; #2 `skill#/skchr_akkord_1/levels/1`; #3 `skill#/skchr_akkord_1/levels/2`; #4 `skill#/skchr_akkord_1/levels/3`; #5 `skill#/skchr_akkord_1/levels/4`; #6 `skill#/skchr_akkord_1/levels/5`; #7 `skill#/skchr_akkord_1/levels/6`; #8 `skill#/skchr_akkord_1/levels/7`; #9 `skill#/skchr_akkord_1/levels/8`; #10 `skill#/skchr_akkord_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4051_akkord/skills/0/levelUpCostCond/0`; #2 `character#/char_4051_akkord/skills/0/levelUpCostCond/1`; #3 `character#/char_4051_akkord/skills/0/levelUpCostCond/2`
- **S2 `skchr_akkord_2`** 绑定 `character#/char_4051_akkord/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_akkord_2/levels/0`; #2 `skill#/skchr_akkord_2/levels/1`; #3 `skill#/skchr_akkord_2/levels/2`; #4 `skill#/skchr_akkord_2/levels/3`; #5 `skill#/skchr_akkord_2/levels/4`; #6 `skill#/skchr_akkord_2/levels/5`; #7 `skill#/skchr_akkord_2/levels/6`; #8 `skill#/skchr_akkord_2/levels/7`; #9 `skill#/skchr_akkord_2/levels/8`; #10 `skill#/skchr_akkord_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4051_akkord/skills/1/levelUpCostCond/0`; #2 `character#/char_4051_akkord/skills/1/levelUpCostCond/1`; #3 `character#/char_4051_akkord/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_akkord` 协律证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_akkord`
  - 索引来源: `uniequip#/charEquip/char_4051_akkord/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1761951600`; uniEquipShowEnd=`1764889200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_akkord` 移动八音盒** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_akkord`
  - 索引来源: `uniequip#/charEquip/char_4051_akkord/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_akkord/phases/0`; 阶段 2: `battle_equip#/uniequip_002_akkord/phases/1`; 阶段 3: `battle_equip#/uniequip_002_akkord/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1761951600`; uniEquipShowEnd=`1764889200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4051_akkord/talents` status=present；候选分别引用、不合并: `character#/char_4051_akkord/talents/0/candidates/0`, `character#/char_4051_akkord/talents/0/candidates/1`, `character#/char_4051_akkord/talents/0/candidates/2`, `character#/char_4051_akkord/talents/0/candidates/3`
- trait: `character#/char_4051_akkord/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4051_akkord/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 至简 — `char_4054_malist`

- 配置: `character#/char_4054_malist`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4054_malist/phases/0`; index=1 maxLevel=70 `character#/char_4054_malist/phases/1`; index=2 maxLevel=80 `character#/char_4054_malist/phases/2`
- displayTokenDict: `character#/char_4054_malist/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4054_malist/allSkillLvlup/0`, `character#/char_4054_malist/allSkillLvlup/1`, `character#/char_4054_malist/allSkillLvlup/2`, `character#/char_4054_malist/allSkillLvlup/3`, `character#/char_4054_malist/allSkillLvlup/4`, `character#/char_4054_malist/allSkillLvlup/5`
- **S1 `skcom_quickattack[3]`** 绑定 `character#/char_4054_malist/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_quickattack[3]/levels/0`; #2 `skill#/skcom_quickattack[3]/levels/1`; #3 `skill#/skcom_quickattack[3]/levels/2`; #4 `skill#/skcom_quickattack[3]/levels/3`; #5 `skill#/skcom_quickattack[3]/levels/4`; #6 `skill#/skcom_quickattack[3]/levels/5`; #7 `skill#/skcom_quickattack[3]/levels/6`; #8 `skill#/skcom_quickattack[3]/levels/7`; #9 `skill#/skcom_quickattack[3]/levels/8`; #10 `skill#/skcom_quickattack[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4054_malist/skills/0/levelUpCostCond/0`; #2 `character#/char_4054_malist/skills/0/levelUpCostCond/1`; #3 `character#/char_4054_malist/skills/0/levelUpCostCond/2`
- **S2 `skchr_malist_2`** 绑定 `character#/char_4054_malist/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_malist_2/levels/0`; #2 `skill#/skchr_malist_2/levels/1`; #3 `skill#/skchr_malist_2/levels/2`; #4 `skill#/skchr_malist_2/levels/3`; #5 `skill#/skchr_malist_2/levels/4`; #6 `skill#/skchr_malist_2/levels/5`; #7 `skill#/skchr_malist_2/levels/6`; #8 `skill#/skchr_malist_2/levels/7`; #9 `skill#/skchr_malist_2/levels/8`; #10 `skill#/skchr_malist_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4054_malist/skills/1/levelUpCostCond/0`; #2 `character#/char_4054_malist/skills/1/levelUpCostCond/1`; #3 `character#/char_4054_malist/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_malist` 至简证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_malist`
  - 索引来源: `uniequip#/charEquip/char_4054_malist/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_malist` “新家园”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_malist`
  - 索引来源: `uniequip#/charEquip/char_4054_malist/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_malist/phases/0`; 阶段 2: `battle_equip#/uniequip_002_malist/phases/1`; 阶段 3: `battle_equip#/uniequip_002_malist/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4054_malist/talents` status=present；候选分别引用、不合并: `character#/char_4054_malist/talents/0/candidates/0`, `character#/char_4054_malist/talents/0/candidates/1`, `character#/char_4054_malist/talents/0/candidates/2`, `character#/char_4054_malist/talents/0/candidates/3`
- trait: `character#/char_4054_malist/trait` status=present；候选分别引用、不合并: `character#/char_4054_malist/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4054_malist/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 苦艾 — `char_405_absin`

- 配置: `character#/char_405_absin`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_405_absin/phases/0`; index=1 maxLevel=70 `character#/char_405_absin/phases/1`; index=2 maxLevel=80 `character#/char_405_absin/phases/2`
- displayTokenDict: `character#/char_405_absin/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_405_absin/allSkillLvlup/0`, `character#/char_405_absin/allSkillLvlup/1`, `character#/char_405_absin/allSkillLvlup/2`, `character#/char_405_absin/allSkillLvlup/3`, `character#/char_405_absin/allSkillLvlup/4`, `character#/char_405_absin/allSkillLvlup/5`
- **S1 `skchr_absin_1`** 绑定 `character#/char_405_absin/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_absin_1/levels/0`; #2 `skill#/skchr_absin_1/levels/1`; #3 `skill#/skchr_absin_1/levels/2`; #4 `skill#/skchr_absin_1/levels/3`; #5 `skill#/skchr_absin_1/levels/4`; #6 `skill#/skchr_absin_1/levels/5`; #7 `skill#/skchr_absin_1/levels/6`; #8 `skill#/skchr_absin_1/levels/7`; #9 `skill#/skchr_absin_1/levels/8`; #10 `skill#/skchr_absin_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_405_absin/skills/0/levelUpCostCond/0`; #2 `character#/char_405_absin/skills/0/levelUpCostCond/1`; #3 `character#/char_405_absin/skills/0/levelUpCostCond/2`
- **S2 `skchr_absin_2`** 绑定 `character#/char_405_absin/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_absin_2/levels/0`; #2 `skill#/skchr_absin_2/levels/1`; #3 `skill#/skchr_absin_2/levels/2`; #4 `skill#/skchr_absin_2/levels/3`; #5 `skill#/skchr_absin_2/levels/4`; #6 `skill#/skchr_absin_2/levels/5`; #7 `skill#/skchr_absin_2/levels/6`; #8 `skill#/skchr_absin_2/levels/7`; #9 `skill#/skchr_absin_2/levels/8`; #10 `skill#/skchr_absin_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_405_absin/skills/1/levelUpCostCond/0`; #2 `character#/char_405_absin/skills/1/levelUpCostCond/1`; #3 `character#/char_405_absin/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_absin` 苦艾证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_absin`
  - 索引来源: `uniequip#/charEquip/char_405_absin/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_absin` “监护者”单兵通讯单元** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_absin`
  - 索引来源: `uniequip#/charEquip/char_405_absin/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_absin/phases/0`; 阶段 2: `battle_equip#/uniequip_002_absin/phases/1`; 阶段 3: `battle_equip#/uniequip_002_absin/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_405_absin/talents` status=present；候选分别引用、不合并: `character#/char_405_absin/talents/0/candidates/0`, `character#/char_405_absin/talents/0/candidates/1`, `character#/char_405_absin/talents/0/candidates/2`, `character#/char_405_absin/talents/0/candidates/3`
- trait: `character#/char_405_absin/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_405_absin/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 林 — `char_4080_lin`

- 配置: `character#/char_4080_lin`；分类=`operator_config`；profession=`CASTER`；子职业=`phalanx`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4080_lin/phases/0`; index=1 maxLevel=80 `character#/char_4080_lin/phases/1`; index=2 maxLevel=90 `character#/char_4080_lin/phases/2`
- displayTokenDict: `character#/char_4080_lin/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4080_lin/allSkillLvlup/0`, `character#/char_4080_lin/allSkillLvlup/1`, `character#/char_4080_lin/allSkillLvlup/2`, `character#/char_4080_lin/allSkillLvlup/3`, `character#/char_4080_lin/allSkillLvlup/4`, `character#/char_4080_lin/allSkillLvlup/5`
- **S1 `skchr_lin_1`** 绑定 `character#/char_4080_lin/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_lin_1/levels/0`; #2 `skill#/skchr_lin_1/levels/1`; #3 `skill#/skchr_lin_1/levels/2`; #4 `skill#/skchr_lin_1/levels/3`; #5 `skill#/skchr_lin_1/levels/4`; #6 `skill#/skchr_lin_1/levels/5`; #7 `skill#/skchr_lin_1/levels/6`; #8 `skill#/skchr_lin_1/levels/7`; #9 `skill#/skchr_lin_1/levels/8`; #10 `skill#/skchr_lin_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4080_lin/skills/0/levelUpCostCond/0`; #2 `character#/char_4080_lin/skills/0/levelUpCostCond/1`; #3 `character#/char_4080_lin/skills/0/levelUpCostCond/2`
- **S2 `skchr_lin_2`** 绑定 `character#/char_4080_lin/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_lin_2/levels/0`; #2 `skill#/skchr_lin_2/levels/1`; #3 `skill#/skchr_lin_2/levels/2`; #4 `skill#/skchr_lin_2/levels/3`; #5 `skill#/skchr_lin_2/levels/4`; #6 `skill#/skchr_lin_2/levels/5`; #7 `skill#/skchr_lin_2/levels/6`; #8 `skill#/skchr_lin_2/levels/7`; #9 `skill#/skchr_lin_2/levels/8`; #10 `skill#/skchr_lin_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4080_lin/skills/1/levelUpCostCond/0`; #2 `character#/char_4080_lin/skills/1/levelUpCostCond/1`; #3 `character#/char_4080_lin/skills/1/levelUpCostCond/2`
- **S3 `skchr_lin_3`** 绑定 `character#/char_4080_lin/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_lin_3/levels/0`; #2 `skill#/skchr_lin_3/levels/1`; #3 `skill#/skchr_lin_3/levels/2`; #4 `skill#/skchr_lin_3/levels/3`; #5 `skill#/skchr_lin_3/levels/4`; #6 `skill#/skchr_lin_3/levels/5`; #7 `skill#/skchr_lin_3/levels/6`; #8 `skill#/skchr_lin_3/levels/7`; #9 `skill#/skchr_lin_3/levels/8`; #10 `skill#/skchr_lin_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4080_lin/skills/2/levelUpCostCond/0`; #2 `character#/char_4080_lin/skills/2/levelUpCostCond/1`; #3 `character#/char_4080_lin/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_lin` 林证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_lin`
  - 索引来源: `uniequip#/charEquip/char_4080_lin/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_lin` “七窍玲珑”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_lin`
  - 索引来源: `uniequip#/charEquip/char_4080_lin/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_lin/phases/0`; 阶段 2: `battle_equip#/uniequip_002_lin/phases/1`; 阶段 3: `battle_equip#/uniequip_002_lin/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_lin` “情与义”** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_lin`
  - 索引来源: `uniequip#/charEquip/char_4080_lin/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_lin/phases/0`; 阶段 2: `battle_equip#/uniequip_003_lin/phases/1`; 阶段 3: `battle_equip#/uniequip_003_lin/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1737518400`; uniEquipShowEnd=`1741320000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4080_lin/talents` status=present；候选分别引用、不合并: `character#/char_4080_lin/talents/0/candidates/0`, `character#/char_4080_lin/talents/0/candidates/1`, `character#/char_4080_lin/talents/0/candidates/2`, `character#/char_4080_lin/talents/0/candidates/3`, `character#/char_4080_lin/talents/1/candidates/0`, `character#/char_4080_lin/talents/1/candidates/1`
- trait: `character#/char_4080_lin/trait` status=present；候选分别引用、不合并: `character#/char_4080_lin/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4080_lin/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 17 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 温米 — `char_4081_warmy`

- 配置: `character#/char_4081_warmy`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4081_warmy/phases/0`; index=1 maxLevel=70 `character#/char_4081_warmy/phases/1`; index=2 maxLevel=80 `character#/char_4081_warmy/phases/2`
- displayTokenDict: `character#/char_4081_warmy/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4081_warmy/allSkillLvlup/0`, `character#/char_4081_warmy/allSkillLvlup/1`, `character#/char_4081_warmy/allSkillLvlup/2`, `character#/char_4081_warmy/allSkillLvlup/3`, `character#/char_4081_warmy/allSkillLvlup/4`, `character#/char_4081_warmy/allSkillLvlup/5`
- **S1 `skchr_warmy_1`** 绑定 `character#/char_4081_warmy/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_warmy_1/levels/0`; #2 `skill#/skchr_warmy_1/levels/1`; #3 `skill#/skchr_warmy_1/levels/2`; #4 `skill#/skchr_warmy_1/levels/3`; #5 `skill#/skchr_warmy_1/levels/4`; #6 `skill#/skchr_warmy_1/levels/5`; #7 `skill#/skchr_warmy_1/levels/6`; #8 `skill#/skchr_warmy_1/levels/7`; #9 `skill#/skchr_warmy_1/levels/8`; #10 `skill#/skchr_warmy_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4081_warmy/skills/0/levelUpCostCond/0`; #2 `character#/char_4081_warmy/skills/0/levelUpCostCond/1`; #3 `character#/char_4081_warmy/skills/0/levelUpCostCond/2`
- **S2 `skchr_warmy_2`** 绑定 `character#/char_4081_warmy/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_warmy_2/levels/0`; #2 `skill#/skchr_warmy_2/levels/1`; #3 `skill#/skchr_warmy_2/levels/2`; #4 `skill#/skchr_warmy_2/levels/3`; #5 `skill#/skchr_warmy_2/levels/4`; #6 `skill#/skchr_warmy_2/levels/5`; #7 `skill#/skchr_warmy_2/levels/6`; #8 `skill#/skchr_warmy_2/levels/7`; #9 `skill#/skchr_warmy_2/levels/8`; #10 `skill#/skchr_warmy_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4081_warmy/skills/1/levelUpCostCond/0`; #2 `character#/char_4081_warmy/skills/1/levelUpCostCond/1`; #3 `character#/char_4081_warmy/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_warmy` 温米证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_warmy`
  - 索引来源: `uniequip#/charEquip/char_4081_warmy/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_warmy` 赠别之味** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_warmy`
  - 索引来源: `uniequip#/charEquip/char_4081_warmy/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_warmy/phases/0`; 阶段 2: `battle_equip#/uniequip_002_warmy/phases/1`; 阶段 3: `battle_equip#/uniequip_002_warmy/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4081_warmy/talents` status=present；候选分别引用、不合并: `character#/char_4081_warmy/talents/0/candidates/0`, `character#/char_4081_warmy/talents/0/candidates/1`, `character#/char_4081_warmy/talents/0/candidates/2`, `character#/char_4081_warmy/talents/0/candidates/3`
- trait: `character#/char_4081_warmy/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4081_warmy/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 戴菲恩 — `char_4110_delphn`

- 配置: `character#/char_4110_delphn`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4110_delphn/phases/0`; index=1 maxLevel=70 `character#/char_4110_delphn/phases/1`; index=2 maxLevel=80 `character#/char_4110_delphn/phases/2`
- displayTokenDict: `character#/char_4110_delphn/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4110_delphn/allSkillLvlup/0`, `character#/char_4110_delphn/allSkillLvlup/1`, `character#/char_4110_delphn/allSkillLvlup/2`, `character#/char_4110_delphn/allSkillLvlup/3`, `character#/char_4110_delphn/allSkillLvlup/4`, `character#/char_4110_delphn/allSkillLvlup/5`
- **S1 `skchr_delphn_1`** 绑定 `character#/char_4110_delphn/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_delphn_1/levels/0`; #2 `skill#/skchr_delphn_1/levels/1`; #3 `skill#/skchr_delphn_1/levels/2`; #4 `skill#/skchr_delphn_1/levels/3`; #5 `skill#/skchr_delphn_1/levels/4`; #6 `skill#/skchr_delphn_1/levels/5`; #7 `skill#/skchr_delphn_1/levels/6`; #8 `skill#/skchr_delphn_1/levels/7`; #9 `skill#/skchr_delphn_1/levels/8`; #10 `skill#/skchr_delphn_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4110_delphn/skills/0/levelUpCostCond/0`; #2 `character#/char_4110_delphn/skills/0/levelUpCostCond/1`; #3 `character#/char_4110_delphn/skills/0/levelUpCostCond/2`
- **S2 `skchr_delphn_2`** 绑定 `character#/char_4110_delphn/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_delphn_2/levels/0`; #2 `skill#/skchr_delphn_2/levels/1`; #3 `skill#/skchr_delphn_2/levels/2`; #4 `skill#/skchr_delphn_2/levels/3`; #5 `skill#/skchr_delphn_2/levels/4`; #6 `skill#/skchr_delphn_2/levels/5`; #7 `skill#/skchr_delphn_2/levels/6`; #8 `skill#/skchr_delphn_2/levels/7`; #9 `skill#/skchr_delphn_2/levels/8`; #10 `skill#/skchr_delphn_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4110_delphn/skills/1/levelUpCostCond/0`; #2 `character#/char_4110_delphn/skills/1/levelUpCostCond/1`; #3 `character#/char_4110_delphn/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_delphn` 戴菲恩证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_delphn`
  - 索引来源: `uniequip#/charEquip/char_4110_delphn/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1696737600`; uniEquipShowEnd=`1698811200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_delphn` 正义黯淡** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_delphn`
  - 索引来源: `uniequip#/charEquip/char_4110_delphn/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_delphn/phases/0`; 阶段 2: `battle_equip#/uniequip_002_delphn/phases/1`; 阶段 3: `battle_equip#/uniequip_002_delphn/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1696737600`; uniEquipShowEnd=`1698811200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4110_delphn/talents` status=present；候选分别引用、不合并: `character#/char_4110_delphn/talents/0/candidates/0`, `character#/char_4110_delphn/talents/0/candidates/1`, `character#/char_4110_delphn/talents/0/candidates/2`, `character#/char_4110_delphn/talents/0/candidates/3`, `character#/char_4110_delphn/talents/1/candidates/0`
- trait: `character#/char_4110_delphn/trait` status=present；候选分别引用、不合并: `character#/char_4110_delphn/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4110_delphn/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 特米米 — `char_411_tomimi`

- 配置: `character#/char_411_tomimi`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_411_tomimi/phases/0`; index=1 maxLevel=70 `character#/char_411_tomimi/phases/1`; index=2 maxLevel=80 `character#/char_411_tomimi/phases/2`
- displayTokenDict: `character#/char_411_tomimi/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_411_tomimi/allSkillLvlup/0`, `character#/char_411_tomimi/allSkillLvlup/1`, `character#/char_411_tomimi/allSkillLvlup/2`, `character#/char_411_tomimi/allSkillLvlup/3`, `character#/char_411_tomimi/allSkillLvlup/4`, `character#/char_411_tomimi/allSkillLvlup/5`
- **S1 `skchr_tomimi_1`** 绑定 `character#/char_411_tomimi/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_tomimi_1/levels/0`; #2 `skill#/skchr_tomimi_1/levels/1`; #3 `skill#/skchr_tomimi_1/levels/2`; #4 `skill#/skchr_tomimi_1/levels/3`; #5 `skill#/skchr_tomimi_1/levels/4`; #6 `skill#/skchr_tomimi_1/levels/5`; #7 `skill#/skchr_tomimi_1/levels/6`; #8 `skill#/skchr_tomimi_1/levels/7`; #9 `skill#/skchr_tomimi_1/levels/8`; #10 `skill#/skchr_tomimi_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_411_tomimi/skills/0/levelUpCostCond/0`; #2 `character#/char_411_tomimi/skills/0/levelUpCostCond/1`; #3 `character#/char_411_tomimi/skills/0/levelUpCostCond/2`
- **S2 `skchr_tomimi_2`** 绑定 `character#/char_411_tomimi/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_tomimi_2/levels/0`; #2 `skill#/skchr_tomimi_2/levels/1`; #3 `skill#/skchr_tomimi_2/levels/2`; #4 `skill#/skchr_tomimi_2/levels/3`; #5 `skill#/skchr_tomimi_2/levels/4`; #6 `skill#/skchr_tomimi_2/levels/5`; #7 `skill#/skchr_tomimi_2/levels/6`; #8 `skill#/skchr_tomimi_2/levels/7`; #9 `skill#/skchr_tomimi_2/levels/8`; #10 `skill#/skchr_tomimi_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_411_tomimi/skills/1/levelUpCostCond/0`; #2 `character#/char_411_tomimi/skills/1/levelUpCostCond/1`; #3 `character#/char_411_tomimi/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_tomimi` 特米米证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_tomimi`
  - 索引来源: `uniequip#/charEquip/char_411_tomimi/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_tomimi` 损坏的尾尾佳** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_tomimi`
  - 索引来源: `uniequip#/charEquip/char_411_tomimi/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_tomimi/phases/0`; 阶段 2: `battle_equip#/uniequip_002_tomimi/phases/1`; 阶段 3: `battle_equip#/uniequip_002_tomimi/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_411_tomimi/talents` status=present；候选分别引用、不合并: `character#/char_411_tomimi/talents/0/candidates/0`, `character#/char_411_tomimi/talents/0/candidates/1`, `character#/char_411_tomimi/talents/0/candidates/2`, `character#/char_411_tomimi/talents/0/candidates/3`, `character#/char_411_tomimi/talents/0/candidates/4`, `character#/char_411_tomimi/talents/0/candidates/5`
- trait: `character#/char_411_tomimi/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_411_tomimi/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 逻各斯 — `char_4133_logos`

- 配置: `character#/char_4133_logos`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4133_logos/phases/0`; index=1 maxLevel=80 `character#/char_4133_logos/phases/1`; index=2 maxLevel=90 `character#/char_4133_logos/phases/2`
- displayTokenDict: `character#/char_4133_logos/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4133_logos/allSkillLvlup/0`, `character#/char_4133_logos/allSkillLvlup/1`, `character#/char_4133_logos/allSkillLvlup/2`, `character#/char_4133_logos/allSkillLvlup/3`, `character#/char_4133_logos/allSkillLvlup/4`, `character#/char_4133_logos/allSkillLvlup/5`
- **S1 `skchr_logos_1`** 绑定 `character#/char_4133_logos/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_logos_1/levels/0`; #2 `skill#/skchr_logos_1/levels/1`; #3 `skill#/skchr_logos_1/levels/2`; #4 `skill#/skchr_logos_1/levels/3`; #5 `skill#/skchr_logos_1/levels/4`; #6 `skill#/skchr_logos_1/levels/5`; #7 `skill#/skchr_logos_1/levels/6`; #8 `skill#/skchr_logos_1/levels/7`; #9 `skill#/skchr_logos_1/levels/8`; #10 `skill#/skchr_logos_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4133_logos/skills/0/levelUpCostCond/0`; #2 `character#/char_4133_logos/skills/0/levelUpCostCond/1`; #3 `character#/char_4133_logos/skills/0/levelUpCostCond/2`
- **S2 `skchr_logos_2`** 绑定 `character#/char_4133_logos/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_logos_2/levels/0`; #2 `skill#/skchr_logos_2/levels/1`; #3 `skill#/skchr_logos_2/levels/2`; #4 `skill#/skchr_logos_2/levels/3`; #5 `skill#/skchr_logos_2/levels/4`; #6 `skill#/skchr_logos_2/levels/5`; #7 `skill#/skchr_logos_2/levels/6`; #8 `skill#/skchr_logos_2/levels/7`; #9 `skill#/skchr_logos_2/levels/8`; #10 `skill#/skchr_logos_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4133_logos/skills/1/levelUpCostCond/0`; #2 `character#/char_4133_logos/skills/1/levelUpCostCond/1`; #3 `character#/char_4133_logos/skills/1/levelUpCostCond/2`
- **S3 `skchr_logos_3`** 绑定 `character#/char_4133_logos/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_logos_3/levels/0`; #2 `skill#/skchr_logos_3/levels/1`; #3 `skill#/skchr_logos_3/levels/2`; #4 `skill#/skchr_logos_3/levels/3`; #5 `skill#/skchr_logos_3/levels/4`; #6 `skill#/skchr_logos_3/levels/5`; #7 `skill#/skchr_logos_3/levels/6`; #8 `skill#/skchr_logos_3/levels/7`; #9 `skill#/skchr_logos_3/levels/8`; #10 `skill#/skchr_logos_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4133_logos/skills/2/levelUpCostCond/0`; #2 `character#/char_4133_logos/skills/2/levelUpCostCond/1`; #3 `character#/char_4133_logos/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_logos` 逻各斯证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_logos`
  - 索引来源: `uniequip#/charEquip/char_4133_logos/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1714536000`; uniEquipShowEnd=`1717560000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_logos` 来自河谷的笔盒** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_logos`
  - 索引来源: `uniequip#/charEquip/char_4133_logos/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_logos/phases/0`; 阶段 2: `battle_equip#/uniequip_002_logos/phases/1`; 阶段 3: `battle_equip#/uniequip_002_logos/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1714536000`; uniEquipShowEnd=`1717560000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_logos` 《语义范式百科》** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_logos`
  - 索引来源: `uniequip#/charEquip/char_4133_logos/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_logos/phases/0`; 阶段 2: `battle_equip#/uniequip_003_logos/phases/1`; 阶段 3: `battle_equip#/uniequip_003_logos/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1743998400`; uniEquipShowEnd=`1746072000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4133_logos/talents` status=present；候选分别引用、不合并: `character#/char_4133_logos/talents/0/candidates/0`, `character#/char_4133_logos/talents/0/candidates/1`, `character#/char_4133_logos/talents/0/candidates/2`, `character#/char_4133_logos/talents/0/candidates/3`, `character#/char_4133_logos/talents/1/candidates/0`, `character#/char_4133_logos/talents/1/candidates/1`
- trait: `character#/char_4133_logos/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4133_logos/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 23 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 玛露西尔 — `char_4141_marcil`

- 配置: `character#/char_4141_marcil`；分类=`operator_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4141_marcil/phases/0`; index=1 maxLevel=80 `character#/char_4141_marcil/phases/1`; index=2 maxLevel=90 `character#/char_4141_marcil/phases/2`
- displayTokenDict: `character#/char_4141_marcil/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4141_marcil/allSkillLvlup/0`, `character#/char_4141_marcil/allSkillLvlup/1`, `character#/char_4141_marcil/allSkillLvlup/2`, `character#/char_4141_marcil/allSkillLvlup/3`, `character#/char_4141_marcil/allSkillLvlup/4`, `character#/char_4141_marcil/allSkillLvlup/5`
- **S1 `skchr_marcil_1`** 绑定 `character#/char_4141_marcil/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_marcil_1/levels/0`; #2 `skill#/skchr_marcil_1/levels/1`; #3 `skill#/skchr_marcil_1/levels/2`; #4 `skill#/skchr_marcil_1/levels/3`; #5 `skill#/skchr_marcil_1/levels/4`; #6 `skill#/skchr_marcil_1/levels/5`; #7 `skill#/skchr_marcil_1/levels/6`; #8 `skill#/skchr_marcil_1/levels/7`; #9 `skill#/skchr_marcil_1/levels/8`; #10 `skill#/skchr_marcil_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4141_marcil/skills/0/levelUpCostCond/0`; #2 `character#/char_4141_marcil/skills/0/levelUpCostCond/1`; #3 `character#/char_4141_marcil/skills/0/levelUpCostCond/2`
- **S2 `skchr_marcil_2`** 绑定 `character#/char_4141_marcil/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_marcil_2/levels/0`; #2 `skill#/skchr_marcil_2/levels/1`; #3 `skill#/skchr_marcil_2/levels/2`; #4 `skill#/skchr_marcil_2/levels/3`; #5 `skill#/skchr_marcil_2/levels/4`; #6 `skill#/skchr_marcil_2/levels/5`; #7 `skill#/skchr_marcil_2/levels/6`; #8 `skill#/skchr_marcil_2/levels/7`; #9 `skill#/skchr_marcil_2/levels/8`; #10 `skill#/skchr_marcil_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4141_marcil/skills/1/levelUpCostCond/0`; #2 `character#/char_4141_marcil/skills/1/levelUpCostCond/1`; #3 `character#/char_4141_marcil/skills/1/levelUpCostCond/2`
- **S3 `skchr_marcil_3`** 绑定 `character#/char_4141_marcil/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_marcil_3/levels/0`; #2 `skill#/skchr_marcil_3/levels/1`; #3 `skill#/skchr_marcil_3/levels/2`; #4 `skill#/skchr_marcil_3/levels/3`; #5 `skill#/skchr_marcil_3/levels/4`; #6 `skill#/skchr_marcil_3/levels/5`; #7 `skill#/skchr_marcil_3/levels/6`; #8 `skill#/skchr_marcil_3/levels/7`; #9 `skill#/skchr_marcil_3/levels/8`; #10 `skill#/skchr_marcil_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4141_marcil/skills/2/levelUpCostCond/0`; #2 `character#/char_4141_marcil/skills/2/levelUpCostCond/1`; #3 `character#/char_4141_marcil/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_marcil` 玛露西尔证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_marcil`
  - 索引来源: `uniequip#/charEquip/char_4141_marcil/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1725249600`; uniEquipShowEnd=`1728446400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_marcil` 才女的藏书** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_marcil`
  - 索引来源: `uniequip#/charEquip/char_4141_marcil/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_marcil/phases/0`; 阶段 2: `battle_equip#/uniequip_002_marcil/phases/1`; 阶段 3: `battle_equip#/uniequip_002_marcil/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1725249600`; uniEquipShowEnd=`1728446400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4141_marcil/talents` status=present；候选分别引用、不合并: `character#/char_4141_marcil/talents/0/candidates/0`, `character#/char_4141_marcil/talents/0/candidates/1`, `character#/char_4141_marcil/talents/0/candidates/2`, `character#/char_4141_marcil/talents/0/candidates/3`, `character#/char_4141_marcil/talents/1/candidates/0`
- trait: `character#/char_4141_marcil/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4141_marcil/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 妮芙 — `char_4146_nymph`

- 配置: `character#/char_4146_nymph`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4146_nymph/phases/0`; index=1 maxLevel=80 `character#/char_4146_nymph/phases/1`; index=2 maxLevel=90 `character#/char_4146_nymph/phases/2`
- displayTokenDict: `character#/char_4146_nymph/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4146_nymph/allSkillLvlup/0`, `character#/char_4146_nymph/allSkillLvlup/1`, `character#/char_4146_nymph/allSkillLvlup/2`, `character#/char_4146_nymph/allSkillLvlup/3`, `character#/char_4146_nymph/allSkillLvlup/4`, `character#/char_4146_nymph/allSkillLvlup/5`
- **S1 `skchr_nymph_1`** 绑定 `character#/char_4146_nymph/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_nymph_1/levels/0`; #2 `skill#/skchr_nymph_1/levels/1`; #3 `skill#/skchr_nymph_1/levels/2`; #4 `skill#/skchr_nymph_1/levels/3`; #5 `skill#/skchr_nymph_1/levels/4`; #6 `skill#/skchr_nymph_1/levels/5`; #7 `skill#/skchr_nymph_1/levels/6`; #8 `skill#/skchr_nymph_1/levels/7`; #9 `skill#/skchr_nymph_1/levels/8`; #10 `skill#/skchr_nymph_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4146_nymph/skills/0/levelUpCostCond/0`; #2 `character#/char_4146_nymph/skills/0/levelUpCostCond/1`; #3 `character#/char_4146_nymph/skills/0/levelUpCostCond/2`
- **S2 `skchr_nymph_2`** 绑定 `character#/char_4146_nymph/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_nymph_2/levels/0`; #2 `skill#/skchr_nymph_2/levels/1`; #3 `skill#/skchr_nymph_2/levels/2`; #4 `skill#/skchr_nymph_2/levels/3`; #5 `skill#/skchr_nymph_2/levels/4`; #6 `skill#/skchr_nymph_2/levels/5`; #7 `skill#/skchr_nymph_2/levels/6`; #8 `skill#/skchr_nymph_2/levels/7`; #9 `skill#/skchr_nymph_2/levels/8`; #10 `skill#/skchr_nymph_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4146_nymph/skills/1/levelUpCostCond/0`; #2 `character#/char_4146_nymph/skills/1/levelUpCostCond/1`; #3 `character#/char_4146_nymph/skills/1/levelUpCostCond/2`
- **S3 `skchr_nymph_3`** 绑定 `character#/char_4146_nymph/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_nymph_3/levels/0`; #2 `skill#/skchr_nymph_3/levels/1`; #3 `skill#/skchr_nymph_3/levels/2`; #4 `skill#/skchr_nymph_3/levels/3`; #5 `skill#/skchr_nymph_3/levels/4`; #6 `skill#/skchr_nymph_3/levels/5`; #7 `skill#/skchr_nymph_3/levels/6`; #8 `skill#/skchr_nymph_3/levels/7`; #9 `skill#/skchr_nymph_3/levels/8`; #10 `skill#/skchr_nymph_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4146_nymph/skills/2/levelUpCostCond/0`; #2 `character#/char_4146_nymph/skills/2/levelUpCostCond/1`; #3 `character#/char_4146_nymph/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_nymph` 妮芙证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_nymph`
  - 索引来源: `uniequip#/charEquip/char_4146_nymph/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_nymph` 心声** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_nymph`
  - 索引来源: `uniequip#/charEquip/char_4146_nymph/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_nymph/phases/0`; 阶段 2: `battle_equip#/uniequip_002_nymph/phases/1`; 阶段 3: `battle_equip#/uniequip_002_nymph/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_nymph` 烦恼问诊匣** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_nymph`
  - 索引来源: `uniequip#/charEquip/char_4146_nymph/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_nymph/phases/0`; 阶段 2: `battle_equip#/uniequip_003_nymph/phases/1`; 阶段 3: `battle_equip#/uniequip_003_nymph/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1775516400`; uniEquipShowEnd=`1777590000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4146_nymph/talents` status=present；候选分别引用、不合并: `character#/char_4146_nymph/talents/0/candidates/0`, `character#/char_4146_nymph/talents/0/candidates/1`, `character#/char_4146_nymph/talents/1/candidates/0`, `character#/char_4146_nymph/talents/1/candidates/1`
- trait: `character#/char_4146_nymph/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4146_nymph/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 特克诺 — `char_4164_tecno`

- 配置: `character#/char_4164_tecno`；分类=`operator_config`；profession=`CASTER`；子职业=`soulcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4164_tecno/phases/0`; index=1 maxLevel=70 `character#/char_4164_tecno/phases/1`; index=2 maxLevel=80 `character#/char_4164_tecno/phases/2`
- displayTokenDict: `character#/char_4164_tecno/displayTokenDict` = `{'token_10042_tecno_puppet': True}`
- 共用技能升级项: `character#/char_4164_tecno/allSkillLvlup/0`, `character#/char_4164_tecno/allSkillLvlup/1`, `character#/char_4164_tecno/allSkillLvlup/2`, `character#/char_4164_tecno/allSkillLvlup/3`, `character#/char_4164_tecno/allSkillLvlup/4`, `character#/char_4164_tecno/allSkillLvlup/5`
- **S1 `skchr_tecno_1`** 绑定 `character#/char_4164_tecno/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_tecno_1/levels/0`; #2 `skill#/skchr_tecno_1/levels/1`; #3 `skill#/skchr_tecno_1/levels/2`; #4 `skill#/skchr_tecno_1/levels/3`; #5 `skill#/skchr_tecno_1/levels/4`; #6 `skill#/skchr_tecno_1/levels/5`; #7 `skill#/skchr_tecno_1/levels/6`; #8 `skill#/skchr_tecno_1/levels/7`; #9 `skill#/skchr_tecno_1/levels/8`; #10 `skill#/skchr_tecno_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4164_tecno/skills/0/levelUpCostCond/0`; #2 `character#/char_4164_tecno/skills/0/levelUpCostCond/1`; #3 `character#/char_4164_tecno/skills/0/levelUpCostCond/2`
- **S2 `skchr_tecno_2`** 绑定 `character#/char_4164_tecno/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_tecno_2/levels/0`; #2 `skill#/skchr_tecno_2/levels/1`; #3 `skill#/skchr_tecno_2/levels/2`; #4 `skill#/skchr_tecno_2/levels/3`; #5 `skill#/skchr_tecno_2/levels/4`; #6 `skill#/skchr_tecno_2/levels/5`; #7 `skill#/skchr_tecno_2/levels/6`; #8 `skill#/skchr_tecno_2/levels/7`; #9 `skill#/skchr_tecno_2/levels/8`; #10 `skill#/skchr_tecno_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4164_tecno/skills/1/levelUpCostCond/0`; #2 `character#/char_4164_tecno/skills/1/levelUpCostCond/1`; #3 `character#/char_4164_tecno/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_tecno` 特克诺证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_tecno`
  - 索引来源: `uniequip#/charEquip/char_4164_tecno/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1749096000`; uniEquipShowEnd=`1751947200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_tecno` 烧烤店官方优惠章** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_tecno`
  - 索引来源: `uniequip#/charEquip/char_4164_tecno/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_tecno/phases/0`; 阶段 2: `battle_equip#/uniequip_002_tecno/phases/1`; 阶段 3: `battle_equip#/uniequip_002_tecno/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1749096000`; uniEquipShowEnd=`1751947200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4164_tecno/talents` status=present；候选分别引用、不合并: `character#/char_4164_tecno/talents/0/candidates/0`, `character#/char_4164_tecno/talents/0/candidates/1`, `character#/char_4164_tecno/talents/0/candidates/2`, `character#/char_4164_tecno/talents/1/candidates/0`, `character#/char_4164_tecno/talents/2/candidates/0`
- trait: `character#/char_4164_tecno/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4164_tecno/description`
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_tecno/phases/1/parts/2/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenAttributeBlackboard_key]: `battle_equip#/uniequip_002_tecno/phases/1/tokenAttributeBlackboard/token_10042_tecno_puppet` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_tecno/phases/2/parts/2/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenAttributeBlackboard_key]: `battle_equip#/uniequip_002_tecno/phases/2/tokenAttributeBlackboard/token_10042_tecno_puppet` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [displayTokenDict_key]: `character#/char_4164_tecno/displayTokenDict/token_10042_tecno_puppet` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4164_tecno/talents/0/candidates/0/tokenKey` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4164_tecno/talents/0/candidates/1/tokenKey` → `character#/token_10042_tecno_puppet` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4164_tecno/talents/0/candidates/2/tokenKey` → `character#/token_10042_tecno_puppet` [resolved]
- 递归可达单位: `token_10042_tecno_puppet`；不声明运行依赖闭包。
- 范围引用 16 条，逐条来源和解析状态见 inventory.json 的 range_references。

### Miss.Christine — `char_4198_christ`

- 配置: `character#/char_4198_christ`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4198_christ/phases/0`; index=1 maxLevel=70 `character#/char_4198_christ/phases/1`; index=2 maxLevel=80 `character#/char_4198_christ/phases/2`
- displayTokenDict: `character#/char_4198_christ/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4198_christ/allSkillLvlup/0`, `character#/char_4198_christ/allSkillLvlup/1`, `character#/char_4198_christ/allSkillLvlup/2`, `character#/char_4198_christ/allSkillLvlup/3`, `character#/char_4198_christ/allSkillLvlup/4`, `character#/char_4198_christ/allSkillLvlup/5`
- **S1 `skchr_christ_1`** 绑定 `character#/char_4198_christ/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_christ_1/levels/0`; #2 `skill#/skchr_christ_1/levels/1`; #3 `skill#/skchr_christ_1/levels/2`; #4 `skill#/skchr_christ_1/levels/3`; #5 `skill#/skchr_christ_1/levels/4`; #6 `skill#/skchr_christ_1/levels/5`; #7 `skill#/skchr_christ_1/levels/6`; #8 `skill#/skchr_christ_1/levels/7`; #9 `skill#/skchr_christ_1/levels/8`; #10 `skill#/skchr_christ_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4198_christ/skills/0/levelUpCostCond/0`; #2 `character#/char_4198_christ/skills/0/levelUpCostCond/1`; #3 `character#/char_4198_christ/skills/0/levelUpCostCond/2`
- **S2 `skchr_christ_2`** 绑定 `character#/char_4198_christ/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_christ_2/levels/0`; #2 `skill#/skchr_christ_2/levels/1`; #3 `skill#/skchr_christ_2/levels/2`; #4 `skill#/skchr_christ_2/levels/3`; #5 `skill#/skchr_christ_2/levels/4`; #6 `skill#/skchr_christ_2/levels/5`; #7 `skill#/skchr_christ_2/levels/6`; #8 `skill#/skchr_christ_2/levels/7`; #9 `skill#/skchr_christ_2/levels/8`; #10 `skill#/skchr_christ_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4198_christ/skills/1/levelUpCostCond/0`; #2 `character#/char_4198_christ/skills/1/levelUpCostCond/1`; #3 `character#/char_4198_christ/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_christ` Miss.Christine证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_christ`
  - 索引来源: `uniequip#/charEquip/char_4198_christ/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_christ` “黑色”贩卖机** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_christ`
  - 索引来源: `uniequip#/charEquip/char_4198_christ/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_christ/phases/0`; 阶段 2: `battle_equip#/uniequip_002_christ/phases/1`; 阶段 3: `battle_equip#/uniequip_002_christ/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4198_christ/talents` status=present；候选分别引用、不合并: `character#/char_4198_christ/talents/0/candidates/0`, `character#/char_4198_christ/talents/0/candidates/1`, `character#/char_4198_christ/talents/0/candidates/2`, `character#/char_4198_christ/talents/0/candidates/3`
- trait: `character#/char_4198_christ/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4198_christ/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 真言 — `char_4204_mantra`

- 配置: `character#/char_4204_mantra`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4204_mantra/phases/0`; index=1 maxLevel=80 `character#/char_4204_mantra/phases/1`; index=2 maxLevel=90 `character#/char_4204_mantra/phases/2`
- displayTokenDict: `character#/char_4204_mantra/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4204_mantra/allSkillLvlup/0`, `character#/char_4204_mantra/allSkillLvlup/1`, `character#/char_4204_mantra/allSkillLvlup/2`, `character#/char_4204_mantra/allSkillLvlup/3`, `character#/char_4204_mantra/allSkillLvlup/4`, `character#/char_4204_mantra/allSkillLvlup/5`
- **S1 `skchr_mantra_1`** 绑定 `character#/char_4204_mantra/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_mantra_1/levels/0`; #2 `skill#/skchr_mantra_1/levels/1`; #3 `skill#/skchr_mantra_1/levels/2`; #4 `skill#/skchr_mantra_1/levels/3`; #5 `skill#/skchr_mantra_1/levels/4`; #6 `skill#/skchr_mantra_1/levels/5`; #7 `skill#/skchr_mantra_1/levels/6`; #8 `skill#/skchr_mantra_1/levels/7`; #9 `skill#/skchr_mantra_1/levels/8`; #10 `skill#/skchr_mantra_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4204_mantra/skills/0/levelUpCostCond/0`; #2 `character#/char_4204_mantra/skills/0/levelUpCostCond/1`; #3 `character#/char_4204_mantra/skills/0/levelUpCostCond/2`
- **S2 `skchr_mantra_2`** 绑定 `character#/char_4204_mantra/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_mantra_2/levels/0`; #2 `skill#/skchr_mantra_2/levels/1`; #3 `skill#/skchr_mantra_2/levels/2`; #4 `skill#/skchr_mantra_2/levels/3`; #5 `skill#/skchr_mantra_2/levels/4`; #6 `skill#/skchr_mantra_2/levels/5`; #7 `skill#/skchr_mantra_2/levels/6`; #8 `skill#/skchr_mantra_2/levels/7`; #9 `skill#/skchr_mantra_2/levels/8`; #10 `skill#/skchr_mantra_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4204_mantra/skills/1/levelUpCostCond/0`; #2 `character#/char_4204_mantra/skills/1/levelUpCostCond/1`; #3 `character#/char_4204_mantra/skills/1/levelUpCostCond/2`
- **S3 `skchr_mantra_3`** 绑定 `character#/char_4204_mantra/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_mantra_3/levels/0`; #2 `skill#/skchr_mantra_3/levels/1`; #3 `skill#/skchr_mantra_3/levels/2`; #4 `skill#/skchr_mantra_3/levels/3`; #5 `skill#/skchr_mantra_3/levels/4`; #6 `skill#/skchr_mantra_3/levels/5`; #7 `skill#/skchr_mantra_3/levels/6`; #8 `skill#/skchr_mantra_3/levels/7`; #9 `skill#/skchr_mantra_3/levels/8`; #10 `skill#/skchr_mantra_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4204_mantra/skills/2/levelUpCostCond/0`; #2 `character#/char_4204_mantra/skills/2/levelUpCostCond/1`; #3 `character#/char_4204_mantra/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_mantra` 真言证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_mantra`
  - 索引来源: `uniequip#/charEquip/char_4204_mantra/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1759964400`; uniEquipShowEnd=`1761951600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_mantra` 中枢神经探测模块** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_mantra`
  - 索引来源: `uniequip#/charEquip/char_4204_mantra/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_mantra/phases/0`; 阶段 2: `battle_equip#/uniequip_002_mantra/phases/1`; 阶段 3: `battle_equip#/uniequip_002_mantra/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1759964400`; uniEquipShowEnd=`1761951600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4204_mantra/talents` status=present；候选分别引用、不合并: `character#/char_4204_mantra/talents/0/candidates/0`, `character#/char_4204_mantra/talents/0/candidates/1`, `character#/char_4204_mantra/talents/0/candidates/2`, `character#/char_4204_mantra/talents/0/candidates/3`, `character#/char_4204_mantra/talents/1/candidates/0`
- trait: `character#/char_4204_mantra/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4204_mantra/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 维伊 — `char_4226_veen`

- 配置: `character#/char_4226_veen`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4226_veen/phases/0`; index=1 maxLevel=80 `character#/char_4226_veen/phases/1`; index=2 maxLevel=90 `character#/char_4226_veen/phases/2`
- displayTokenDict: `character#/char_4226_veen/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4226_veen/allSkillLvlup/0`, `character#/char_4226_veen/allSkillLvlup/1`, `character#/char_4226_veen/allSkillLvlup/2`, `character#/char_4226_veen/allSkillLvlup/3`, `character#/char_4226_veen/allSkillLvlup/4`, `character#/char_4226_veen/allSkillLvlup/5`
- **S1 `skchr_veen_1`** 绑定 `character#/char_4226_veen/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_veen_1/levels/0`; #2 `skill#/skchr_veen_1/levels/1`; #3 `skill#/skchr_veen_1/levels/2`; #4 `skill#/skchr_veen_1/levels/3`; #5 `skill#/skchr_veen_1/levels/4`; #6 `skill#/skchr_veen_1/levels/5`; #7 `skill#/skchr_veen_1/levels/6`; #8 `skill#/skchr_veen_1/levels/7`; #9 `skill#/skchr_veen_1/levels/8`; #10 `skill#/skchr_veen_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4226_veen/skills/0/levelUpCostCond/0`; #2 `character#/char_4226_veen/skills/0/levelUpCostCond/1`; #3 `character#/char_4226_veen/skills/0/levelUpCostCond/2`
- **S2 `skchr_veen_2`** 绑定 `character#/char_4226_veen/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_veen_2/levels/0`; #2 `skill#/skchr_veen_2/levels/1`; #3 `skill#/skchr_veen_2/levels/2`; #4 `skill#/skchr_veen_2/levels/3`; #5 `skill#/skchr_veen_2/levels/4`; #6 `skill#/skchr_veen_2/levels/5`; #7 `skill#/skchr_veen_2/levels/6`; #8 `skill#/skchr_veen_2/levels/7`; #9 `skill#/skchr_veen_2/levels/8`; #10 `skill#/skchr_veen_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4226_veen/skills/1/levelUpCostCond/0`; #2 `character#/char_4226_veen/skills/1/levelUpCostCond/1`; #3 `character#/char_4226_veen/skills/1/levelUpCostCond/2`
- **S3 `skchr_veen_3`** 绑定 `character#/char_4226_veen/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_veen_3/levels/0`; #2 `skill#/skchr_veen_3/levels/1`; #3 `skill#/skchr_veen_3/levels/2`; #4 `skill#/skchr_veen_3/levels/3`; #5 `skill#/skchr_veen_3/levels/4`; #6 `skill#/skchr_veen_3/levels/5`; #7 `skill#/skchr_veen_3/levels/6`; #8 `skill#/skchr_veen_3/levels/7`; #9 `skill#/skchr_veen_3/levels/8`; #10 `skill#/skchr_veen_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4226_veen/skills/2/levelUpCostCond/0`; #2 `character#/char_4226_veen/skills/2/levelUpCostCond/1`; #3 `character#/char_4226_veen/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_veen` 维伊证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_veen`
  - 索引来源: `uniequip#/charEquip/char_4226_veen/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1777590000`; uniEquipShowEnd=`1780268400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_veen` 军械库** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_veen`
  - 索引来源: `uniequip#/charEquip/char_4226_veen/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_veen/phases/0`; 阶段 2: `battle_equip#/uniequip_002_veen/phases/1`; 阶段 3: `battle_equip#/uniequip_002_veen/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1777590000`; uniEquipShowEnd=`1780268400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4226_veen/talents` status=present；候选分别引用、不合并: `character#/char_4226_veen/talents/0/candidates/0`, `character#/char_4226_veen/talents/0/candidates/1`, `character#/char_4226_veen/talents/0/candidates/2`, `character#/char_4226_veen/talents/0/candidates/3`, `character#/char_4226_veen/talents/1/candidates/0`
- trait: `character#/char_4226_veen/trait` status=present；候选分别引用、不合并: `character#/char_4226_veen/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4226_veen/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### GALLUS² — `char_4227_gallus`

- 配置: `character#/char_4227_gallus`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_1`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=30 `character#/char_4227_gallus/phases/0`
- displayTokenDict: `character#/char_4227_gallus/displayTokenDict` = `None`
- 共用技能升级项: 空列表/缺失见缺口
- 技能绑定: 无；不补造技能或专精。
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_4227_gallus/talents` status=present；候选分别引用、不合并: `character#/char_4227_gallus/talents/0/candidates/0`, `character#/char_4227_gallus/talents/0/candidates/1`, `character#/char_4227_gallus/talents/0/candidates/2`, `character#/char_4227_gallus/talents/0/candidates/3`, `character#/char_4227_gallus/talents/0/candidates/4`, `character#/char_4227_gallus/talents/0/candidates/5`
- trait: `character#/char_4227_gallus/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4227_gallus/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 1 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 谬因 — `char_4229_aphris`

- 配置: `character#/char_4229_aphris`；分类=`operator_config`；profession=`CASTER`；子职业=`blastcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4229_aphris/phases/0`; index=1 maxLevel=80 `character#/char_4229_aphris/phases/1`; index=2 maxLevel=90 `character#/char_4229_aphris/phases/2`
- displayTokenDict: `character#/char_4229_aphris/displayTokenDict` = `{'token_10070_aphris_pc': True}`
- 共用技能升级项: `character#/char_4229_aphris/allSkillLvlup/0`, `character#/char_4229_aphris/allSkillLvlup/1`, `character#/char_4229_aphris/allSkillLvlup/2`, `character#/char_4229_aphris/allSkillLvlup/3`, `character#/char_4229_aphris/allSkillLvlup/4`, `character#/char_4229_aphris/allSkillLvlup/5`
- **S1 `skchr_aphris_1`** 绑定 `character#/char_4229_aphris/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_aphris_1/levels/0`; #2 `skill#/skchr_aphris_1/levels/1`; #3 `skill#/skchr_aphris_1/levels/2`; #4 `skill#/skchr_aphris_1/levels/3`; #5 `skill#/skchr_aphris_1/levels/4`; #6 `skill#/skchr_aphris_1/levels/5`; #7 `skill#/skchr_aphris_1/levels/6`; #8 `skill#/skchr_aphris_1/levels/7`; #9 `skill#/skchr_aphris_1/levels/8`; #10 `skill#/skchr_aphris_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4229_aphris/skills/0/levelUpCostCond/0`; #2 `character#/char_4229_aphris/skills/0/levelUpCostCond/1`; #3 `character#/char_4229_aphris/skills/0/levelUpCostCond/2`
- **S2 `skchr_aphris_2`** 绑定 `character#/char_4229_aphris/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_aphris_2/levels/0`; #2 `skill#/skchr_aphris_2/levels/1`; #3 `skill#/skchr_aphris_2/levels/2`; #4 `skill#/skchr_aphris_2/levels/3`; #5 `skill#/skchr_aphris_2/levels/4`; #6 `skill#/skchr_aphris_2/levels/5`; #7 `skill#/skchr_aphris_2/levels/6`; #8 `skill#/skchr_aphris_2/levels/7`; #9 `skill#/skchr_aphris_2/levels/8`; #10 `skill#/skchr_aphris_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4229_aphris/skills/1/levelUpCostCond/0`; #2 `character#/char_4229_aphris/skills/1/levelUpCostCond/1`; #3 `character#/char_4229_aphris/skills/1/levelUpCostCond/2`
- **S3 `skchr_aphris_3`** 绑定 `character#/char_4229_aphris/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_aphris_3/levels/0`; #2 `skill#/skchr_aphris_3/levels/1`; #3 `skill#/skchr_aphris_3/levels/2`; #4 `skill#/skchr_aphris_3/levels/3`; #5 `skill#/skchr_aphris_3/levels/4`; #6 `skill#/skchr_aphris_3/levels/5`; #7 `skill#/skchr_aphris_3/levels/6`; #8 `skill#/skchr_aphris_3/levels/7`; #9 `skill#/skchr_aphris_3/levels/8`; #10 `skill#/skchr_aphris_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4229_aphris/skills/2/levelUpCostCond/0`; #2 `character#/char_4229_aphris/skills/2/levelUpCostCond/1`; #3 `character#/char_4229_aphris/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_aphris` 谬因证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_aphris`
  - 索引来源: `uniequip#/charEquip/char_4229_aphris/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1783638000`; uniEquipShowEnd=`1785538800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_aphris` 第三相态** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_aphris`
  - 索引来源: `uniequip#/charEquip/char_4229_aphris/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_aphris/phases/0`; 阶段 2: `battle_equip#/uniequip_002_aphris/phases/1`; 阶段 3: `battle_equip#/uniequip_002_aphris/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1783638000`; uniEquipShowEnd=`1785538800`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4229_aphris/talents` status=present；候选分别引用、不合并: `character#/char_4229_aphris/talents/0/candidates/0`, `character#/char_4229_aphris/talents/0/candidates/1`, `character#/char_4229_aphris/talents/0/candidates/2`, `character#/char_4229_aphris/talents/1/candidates/0`, `character#/char_4229_aphris/talents/1/candidates/1`
- trait: `character#/char_4229_aphris/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_4229_aphris/description`
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_aphris/phases/1/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_aphris/phases/2/parts/1/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [tokenAttributeBlackboard_key]: `battle_equip#/uniequip_002_aphris/phases/2/tokenAttributeBlackboard/token_10070_aphris_pc` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [displayTokenDict_key]: `character#/char_4229_aphris/displayTokenDict/token_10070_aphris_pc` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4229_aphris/talents/0/candidates/0/tokenKey` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4229_aphris/talents/0/candidates/1/tokenKey` → `character#/token_10070_aphris_pc` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_4229_aphris/talents/0/candidates/2/tokenKey` → `character#/token_10070_aphris_pc` [resolved]
- 递归可达单位: `token_10070_aphris_pc`；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 时隙 — `char_4236_tmslot`

- 配置: `character#/char_4236_tmslot`；分类=`operator_config`；profession=`CASTER`；子职业=`funnel`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_4236_tmslot/phases/0`; index=1 maxLevel=70 `character#/char_4236_tmslot/phases/1`; index=2 maxLevel=80 `character#/char_4236_tmslot/phases/2`
- displayTokenDict: `character#/char_4236_tmslot/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_4236_tmslot/allSkillLvlup/0`, `character#/char_4236_tmslot/allSkillLvlup/1`, `character#/char_4236_tmslot/allSkillLvlup/2`, `character#/char_4236_tmslot/allSkillLvlup/3`, `character#/char_4236_tmslot/allSkillLvlup/4`, `character#/char_4236_tmslot/allSkillLvlup/5`
- **S1 `skcom_atk_up[3]`** 绑定 `character#/char_4236_tmslot/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_atk_up[3]/levels/0`; #2 `skill#/skcom_atk_up[3]/levels/1`; #3 `skill#/skcom_atk_up[3]/levels/2`; #4 `skill#/skcom_atk_up[3]/levels/3`; #5 `skill#/skcom_atk_up[3]/levels/4`; #6 `skill#/skcom_atk_up[3]/levels/5`; #7 `skill#/skcom_atk_up[3]/levels/6`; #8 `skill#/skcom_atk_up[3]/levels/7`; #9 `skill#/skcom_atk_up[3]/levels/8`; #10 `skill#/skcom_atk_up[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4236_tmslot/skills/0/levelUpCostCond/0`; #2 `character#/char_4236_tmslot/skills/0/levelUpCostCond/1`; #3 `character#/char_4236_tmslot/skills/0/levelUpCostCond/2`
- **S2 `skchr_tmslot_2`** 绑定 `character#/char_4236_tmslot/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_tmslot_2/levels/0`; #2 `skill#/skchr_tmslot_2/levels/1`; #3 `skill#/skchr_tmslot_2/levels/2`; #4 `skill#/skchr_tmslot_2/levels/3`; #5 `skill#/skchr_tmslot_2/levels/4`; #6 `skill#/skchr_tmslot_2/levels/5`; #7 `skill#/skchr_tmslot_2/levels/6`; #8 `skill#/skchr_tmslot_2/levels/7`; #9 `skill#/skchr_tmslot_2/levels/8`; #10 `skill#/skchr_tmslot_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_4236_tmslot/skills/1/levelUpCostCond/0`; #2 `character#/char_4236_tmslot/skills/1/levelUpCostCond/1`; #3 `character#/char_4236_tmslot/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_tmslot` 时隙证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_tmslot`
  - 索引来源: `uniequip#/charEquip/char_4236_tmslot/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1785538800`; uniEquipShowEnd=`1788476400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_tmslot` 突发性创造思维** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_tmslot`
  - 索引来源: `uniequip#/charEquip/char_4236_tmslot/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_tmslot/phases/0`; 阶段 2: `battle_equip#/uniequip_002_tmslot/phases/1`; 阶段 3: `battle_equip#/uniequip_002_tmslot/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1785538800`; uniEquipShowEnd=`1788476400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_4236_tmslot/talents` status=present；候选分别引用、不合并: `character#/char_4236_tmslot/talents/0/candidates/0`, `character#/char_4236_tmslot/talents/0/candidates/1`, `character#/char_4236_tmslot/talents/0/candidates/2`, `character#/char_4236_tmslot/talents/0/candidates/3`
- trait: `character#/char_4236_tmslot/trait` status=present；候选分别引用、不合并: `character#/char_4236_tmslot/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_4236_tmslot/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 卡涅利安 — `char_426_billro`

- 配置: `character#/char_426_billro`；分类=`operator_config`；profession=`CASTER`；子职业=`phalanx`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_426_billro/phases/0`; index=1 maxLevel=80 `character#/char_426_billro/phases/1`; index=2 maxLevel=90 `character#/char_426_billro/phases/2`
- displayTokenDict: `character#/char_426_billro/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_426_billro/allSkillLvlup/0`, `character#/char_426_billro/allSkillLvlup/1`, `character#/char_426_billro/allSkillLvlup/2`, `character#/char_426_billro/allSkillLvlup/3`, `character#/char_426_billro/allSkillLvlup/4`, `character#/char_426_billro/allSkillLvlup/5`
- **S1 `skchr_billro_1`** 绑定 `character#/char_426_billro/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_billro_1/levels/0`; #2 `skill#/skchr_billro_1/levels/1`; #3 `skill#/skchr_billro_1/levels/2`; #4 `skill#/skchr_billro_1/levels/3`; #5 `skill#/skchr_billro_1/levels/4`; #6 `skill#/skchr_billro_1/levels/5`; #7 `skill#/skchr_billro_1/levels/6`; #8 `skill#/skchr_billro_1/levels/7`; #9 `skill#/skchr_billro_1/levels/8`; #10 `skill#/skchr_billro_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_426_billro/skills/0/levelUpCostCond/0`; #2 `character#/char_426_billro/skills/0/levelUpCostCond/1`; #3 `character#/char_426_billro/skills/0/levelUpCostCond/2`
- **S2 `skchr_billro_2`** 绑定 `character#/char_426_billro/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_billro_2/levels/0`; #2 `skill#/skchr_billro_2/levels/1`; #3 `skill#/skchr_billro_2/levels/2`; #4 `skill#/skchr_billro_2/levels/3`; #5 `skill#/skchr_billro_2/levels/4`; #6 `skill#/skchr_billro_2/levels/5`; #7 `skill#/skchr_billro_2/levels/6`; #8 `skill#/skchr_billro_2/levels/7`; #9 `skill#/skchr_billro_2/levels/8`; #10 `skill#/skchr_billro_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_426_billro/skills/1/levelUpCostCond/0`; #2 `character#/char_426_billro/skills/1/levelUpCostCond/1`; #3 `character#/char_426_billro/skills/1/levelUpCostCond/2`
- **S3 `skchr_billro_3`** 绑定 `character#/char_426_billro/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_billro_3/levels/0`; #2 `skill#/skchr_billro_3/levels/1`; #3 `skill#/skchr_billro_3/levels/2`; #4 `skill#/skchr_billro_3/levels/3`; #5 `skill#/skchr_billro_3/levels/4`; #6 `skill#/skchr_billro_3/levels/5`; #7 `skill#/skchr_billro_3/levels/6`; #8 `skill#/skchr_billro_3/levels/7`; #9 `skill#/skchr_billro_3/levels/8`; #10 `skill#/skchr_billro_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_426_billro/skills/2/levelUpCostCond/0`; #2 `character#/char_426_billro/skills/2/levelUpCostCond/1`; #3 `character#/char_426_billro/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_billro` 卡涅利安证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_billro`
  - 索引来源: `uniequip#/charEquip/char_426_billro/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_billro` 风信子与匕首** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_billro`
  - 索引来源: `uniequip#/charEquip/char_426_billro/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_billro/phases/0`; 阶段 2: `battle_equip#/uniequip_002_billro/phases/1`; 阶段 3: `battle_equip#/uniequip_002_billro/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1680753600`; uniEquipShowEnd=`1680753600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_billro` 乡音** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_billro`
  - 索引来源: `uniequip#/charEquip/char_426_billro/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_billro/phases/0`; 阶段 2: `battle_equip#/uniequip_003_billro/phases/1`; 阶段 3: `battle_equip#/uniequip_003_billro/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1701748800`; uniEquipShowEnd=`1706760000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_426_billro/talents` status=present；候选分别引用、不合并: `character#/char_426_billro/talents/0/candidates/0`, `character#/char_426_billro/talents/0/candidates/1`, `character#/char_426_billro/talents/0/candidates/2`, `character#/char_426_billro/talents/0/candidates/3`, `character#/char_426_billro/talents/1/candidates/0`
- trait: `character#/char_426_billro/trait` status=present；候选分别引用、不合并: `character#/char_426_billro/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_426_billro/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 阿罗玛 — `char_446_aroma`

- 配置: `character#/char_446_aroma`；分类=`operator_config`；profession=`CASTER`；子职业=`blastcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_446_aroma/phases/0`; index=1 maxLevel=70 `character#/char_446_aroma/phases/1`; index=2 maxLevel=80 `character#/char_446_aroma/phases/2`
- displayTokenDict: `character#/char_446_aroma/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_446_aroma/allSkillLvlup/0`, `character#/char_446_aroma/allSkillLvlup/1`, `character#/char_446_aroma/allSkillLvlup/2`, `character#/char_446_aroma/allSkillLvlup/3`, `character#/char_446_aroma/allSkillLvlup/4`, `character#/char_446_aroma/allSkillLvlup/5`
- **S1 `skchr_aroma_1`** 绑定 `character#/char_446_aroma/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_aroma_1/levels/0`; #2 `skill#/skchr_aroma_1/levels/1`; #3 `skill#/skchr_aroma_1/levels/2`; #4 `skill#/skchr_aroma_1/levels/3`; #5 `skill#/skchr_aroma_1/levels/4`; #6 `skill#/skchr_aroma_1/levels/5`; #7 `skill#/skchr_aroma_1/levels/6`; #8 `skill#/skchr_aroma_1/levels/7`; #9 `skill#/skchr_aroma_1/levels/8`; #10 `skill#/skchr_aroma_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_446_aroma/skills/0/levelUpCostCond/0`; #2 `character#/char_446_aroma/skills/0/levelUpCostCond/1`; #3 `character#/char_446_aroma/skills/0/levelUpCostCond/2`
- **S2 `skchr_aroma_2`** 绑定 `character#/char_446_aroma/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_aroma_2/levels/0`; #2 `skill#/skchr_aroma_2/levels/1`; #3 `skill#/skchr_aroma_2/levels/2`; #4 `skill#/skchr_aroma_2/levels/3`; #5 `skill#/skchr_aroma_2/levels/4`; #6 `skill#/skchr_aroma_2/levels/5`; #7 `skill#/skchr_aroma_2/levels/6`; #8 `skill#/skchr_aroma_2/levels/7`; #9 `skill#/skchr_aroma_2/levels/8`; #10 `skill#/skchr_aroma_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_446_aroma/skills/1/levelUpCostCond/0`; #2 `character#/char_446_aroma/skills/1/levelUpCostCond/1`; #3 `character#/char_446_aroma/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_aroma` 阿罗玛证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_aroma`
  - 索引来源: `uniequip#/charEquip/char_446_aroma/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1712808000`; uniEquipShowEnd=`1714536000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_aroma` 柠檬味的童年** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_aroma`
  - 索引来源: `uniequip#/charEquip/char_446_aroma/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_aroma/phases/0`; 阶段 2: `battle_equip#/uniequip_002_aroma/phases/1`; 阶段 3: `battle_equip#/uniequip_002_aroma/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1712808000`; uniEquipShowEnd=`1714536000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_446_aroma/talents` status=present；候选分别引用、不合并: `character#/char_446_aroma/talents/0/candidates/0`, `character#/char_446_aroma/talents/0/candidates/1`, `character#/char_446_aroma/talents/0/candidates/2`, `character#/char_446_aroma/talents/0/candidates/3`
- trait: `character#/char_446_aroma/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_446_aroma/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 死芒 — `char_450_necras`

- 配置: `character#/char_450_necras`；分类=`operator_config`；profession=`CASTER`；子职业=`soulcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_450_necras/phases/0`; index=1 maxLevel=80 `character#/char_450_necras/phases/1`; index=2 maxLevel=90 `character#/char_450_necras/phases/2`
- displayTokenDict: `character#/char_450_necras/displayTokenDict` = `{'token_10043_necras_skeltn': True}`
- 共用技能升级项: `character#/char_450_necras/allSkillLvlup/0`, `character#/char_450_necras/allSkillLvlup/1`, `character#/char_450_necras/allSkillLvlup/2`, `character#/char_450_necras/allSkillLvlup/3`, `character#/char_450_necras/allSkillLvlup/4`, `character#/char_450_necras/allSkillLvlup/5`
- **S1 `skchr_necras_1`** 绑定 `character#/char_450_necras/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_necras_1/levels/0`; #2 `skill#/skchr_necras_1/levels/1`; #3 `skill#/skchr_necras_1/levels/2`; #4 `skill#/skchr_necras_1/levels/3`; #5 `skill#/skchr_necras_1/levels/4`; #6 `skill#/skchr_necras_1/levels/5`; #7 `skill#/skchr_necras_1/levels/6`; #8 `skill#/skchr_necras_1/levels/7`; #9 `skill#/skchr_necras_1/levels/8`; #10 `skill#/skchr_necras_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_450_necras/skills/0/levelUpCostCond/0`; #2 `character#/char_450_necras/skills/0/levelUpCostCond/1`; #3 `character#/char_450_necras/skills/0/levelUpCostCond/2`
- **S2 `skchr_necras_2`** 绑定 `character#/char_450_necras/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_necras_2/levels/0`; #2 `skill#/skchr_necras_2/levels/1`; #3 `skill#/skchr_necras_2/levels/2`; #4 `skill#/skchr_necras_2/levels/3`; #5 `skill#/skchr_necras_2/levels/4`; #6 `skill#/skchr_necras_2/levels/5`; #7 `skill#/skchr_necras_2/levels/6`; #8 `skill#/skchr_necras_2/levels/7`; #9 `skill#/skchr_necras_2/levels/8`; #10 `skill#/skchr_necras_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_450_necras/skills/1/levelUpCostCond/0`; #2 `character#/char_450_necras/skills/1/levelUpCostCond/1`; #3 `character#/char_450_necras/skills/1/levelUpCostCond/2`
- **S3 `skchr_necras_3`** 绑定 `character#/char_450_necras/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_necras_3/levels/0`; #2 `skill#/skchr_necras_3/levels/1`; #3 `skill#/skchr_necras_3/levels/2`; #4 `skill#/skchr_necras_3/levels/3`; #5 `skill#/skchr_necras_3/levels/4`; #6 `skill#/skchr_necras_3/levels/5`; #7 `skill#/skchr_necras_3/levels/6`; #8 `skill#/skchr_necras_3/levels/7`; #9 `skill#/skchr_necras_3/levels/8`; #10 `skill#/skchr_necras_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_450_necras/skills/2/levelUpCostCond/0`; #2 `character#/char_450_necras/skills/2/levelUpCostCond/1`; #3 `character#/char_450_necras/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_necras` 死芒证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_necras`
  - 索引来源: `uniequip#/charEquip/char_450_necras/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1749096000`; uniEquipShowEnd=`1751947200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_necras` 未处理的遗产** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_necras`
  - 索引来源: `uniequip#/charEquip/char_450_necras/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_necras/phases/0`; 阶段 2: `battle_equip#/uniequip_002_necras/phases/1`; 阶段 3: `battle_equip#/uniequip_002_necras/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1749096000`; uniEquipShowEnd=`1751947200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_450_necras/talents` status=present；候选分别引用、不合并: `character#/char_450_necras/talents/0/candidates/0`, `character#/char_450_necras/talents/0/candidates/1`, `character#/char_450_necras/talents/0/candidates/2`, `character#/char_450_necras/talents/1/candidates/0`, `character#/char_450_necras/talents/1/candidates/1`, `character#/char_450_necras/talents/2/candidates/0`, `character#/char_450_necras/talents/3/candidates/0`
- trait: `character#/char_450_necras/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_450_necras/description`
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_necras/phases/1/parts/2/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10043_necras_skeltn` [resolved]
- 派生/单位引用 [tokenKey]: `battle_equip#/uniequip_002_necras/phases/2/parts/3/addOrOverrideTalentDataBundle/candidates/0/tokenKey` → `character#/token_10043_necras_skeltn` [resolved]
- 派生/单位引用 [displayTokenDict_key]: `character#/char_450_necras/displayTokenDict/token_10043_necras_skeltn` → `character#/token_10043_necras_skeltn` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_450_necras/talents/0/candidates/0/tokenKey` → `character#/token_10043_necras_skeltn` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_450_necras/talents/0/candidates/1/tokenKey` → `character#/token_10043_necras_skeltn` [resolved]
- 派生/单位引用 [tokenKey]: `character#/char_450_necras/talents/0/candidates/2/tokenKey` → `character#/token_10043_necras_skeltn` [resolved]
- 递归可达单位: `token_10043_necras_skeltn`；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 雪绒 — `char_466_qanik`

- 配置: `character#/char_466_qanik`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_466_qanik/phases/0`; index=1 maxLevel=70 `character#/char_466_qanik/phases/1`; index=2 maxLevel=80 `character#/char_466_qanik/phases/2`
- displayTokenDict: `character#/char_466_qanik/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_466_qanik/allSkillLvlup/0`, `character#/char_466_qanik/allSkillLvlup/1`, `character#/char_466_qanik/allSkillLvlup/2`, `character#/char_466_qanik/allSkillLvlup/3`, `character#/char_466_qanik/allSkillLvlup/4`, `character#/char_466_qanik/allSkillLvlup/5`
- **S1 `skchr_qanik_1`** 绑定 `character#/char_466_qanik/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_qanik_1/levels/0`; #2 `skill#/skchr_qanik_1/levels/1`; #3 `skill#/skchr_qanik_1/levels/2`; #4 `skill#/skchr_qanik_1/levels/3`; #5 `skill#/skchr_qanik_1/levels/4`; #6 `skill#/skchr_qanik_1/levels/5`; #7 `skill#/skchr_qanik_1/levels/6`; #8 `skill#/skchr_qanik_1/levels/7`; #9 `skill#/skchr_qanik_1/levels/8`; #10 `skill#/skchr_qanik_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_466_qanik/skills/0/levelUpCostCond/0`; #2 `character#/char_466_qanik/skills/0/levelUpCostCond/1`; #3 `character#/char_466_qanik/skills/0/levelUpCostCond/2`
- **S2 `skchr_qanik_2`** 绑定 `character#/char_466_qanik/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_qanik_2/levels/0`; #2 `skill#/skchr_qanik_2/levels/1`; #3 `skill#/skchr_qanik_2/levels/2`; #4 `skill#/skchr_qanik_2/levels/3`; #5 `skill#/skchr_qanik_2/levels/4`; #6 `skill#/skchr_qanik_2/levels/5`; #7 `skill#/skchr_qanik_2/levels/6`; #8 `skill#/skchr_qanik_2/levels/7`; #9 `skill#/skchr_qanik_2/levels/8`; #10 `skill#/skchr_qanik_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_466_qanik/skills/1/levelUpCostCond/0`; #2 `character#/char_466_qanik/skills/1/levelUpCostCond/1`; #3 `character#/char_466_qanik/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_qanik` 雪绒证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_qanik`
  - 索引来源: `uniequip#/charEquip/char_466_qanik/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_qanik` 自制登山杖** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_qanik`
  - 索引来源: `uniequip#/charEquip/char_466_qanik/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_qanik/phases/0`; 阶段 2: `battle_equip#/uniequip_002_qanik/phases/1`; 阶段 3: `battle_equip#/uniequip_002_qanik/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1673928000`; uniEquipShowEnd=`1673928000`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_466_qanik/talents` status=present；候选分别引用、不合并: `character#/char_466_qanik/talents/0/candidates/0`, `character#/char_466_qanik/talents/0/candidates/1`, `character#/char_466_qanik/talents/0/candidates/2`, `character#/char_466_qanik/talents/0/candidates/3`
- trait: `character#/char_466_qanik/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_466_qanik/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 深靛 — `char_469_indigo`

- 配置: `character#/char_469_indigo`；分类=`operator_config`；profession=`CASTER`；子职业=`mystic`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_469_indigo/phases/0`; index=1 maxLevel=60 `character#/char_469_indigo/phases/1`; index=2 maxLevel=70 `character#/char_469_indigo/phases/2`
- displayTokenDict: `character#/char_469_indigo/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_469_indigo/allSkillLvlup/0`, `character#/char_469_indigo/allSkillLvlup/1`, `character#/char_469_indigo/allSkillLvlup/2`, `character#/char_469_indigo/allSkillLvlup/3`, `character#/char_469_indigo/allSkillLvlup/4`, `character#/char_469_indigo/allSkillLvlup/5`
- **S1 `skchr_indigo_1`** 绑定 `character#/char_469_indigo/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_indigo_1/levels/0`; #2 `skill#/skchr_indigo_1/levels/1`; #3 `skill#/skchr_indigo_1/levels/2`; #4 `skill#/skchr_indigo_1/levels/3`; #5 `skill#/skchr_indigo_1/levels/4`; #6 `skill#/skchr_indigo_1/levels/5`; #7 `skill#/skchr_indigo_1/levels/6`; #8 `skill#/skchr_indigo_1/levels/7`; #9 `skill#/skchr_indigo_1/levels/8`; #10 `skill#/skchr_indigo_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_469_indigo/skills/0/levelUpCostCond/0`; #2 `character#/char_469_indigo/skills/0/levelUpCostCond/1`; #3 `character#/char_469_indigo/skills/0/levelUpCostCond/2`
- **S2 `skchr_indigo_2`** 绑定 `character#/char_469_indigo/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_indigo_2/levels/0`; #2 `skill#/skchr_indigo_2/levels/1`; #3 `skill#/skchr_indigo_2/levels/2`; #4 `skill#/skchr_indigo_2/levels/3`; #5 `skill#/skchr_indigo_2/levels/4`; #6 `skill#/skchr_indigo_2/levels/5`; #7 `skill#/skchr_indigo_2/levels/6`; #8 `skill#/skchr_indigo_2/levels/7`; #9 `skill#/skchr_indigo_2/levels/8`; #10 `skill#/skchr_indigo_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_469_indigo/skills/1/levelUpCostCond/0`; #2 `character#/char_469_indigo/skills/1/levelUpCostCond/1`; #3 `character#/char_469_indigo/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_indigo` 深靛证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_indigo`
  - 索引来源: `uniequip#/charEquip/char_469_indigo/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_indigo` 法杖保养套装** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_indigo`
  - 索引来源: `uniequip#/charEquip/char_469_indigo/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_indigo/phases/0`; 阶段 2: `battle_equip#/uniequip_002_indigo/phases/1`; 阶段 3: `battle_equip#/uniequip_002_indigo/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`40`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_469_indigo/talents` status=present；候选分别引用、不合并: `character#/char_469_indigo/talents/0/candidates/0`, `character#/char_469_indigo/talents/0/candidates/1`, `character#/char_469_indigo/talents/0/candidates/2`, `character#/char_469_indigo/talents/0/candidates/3`
- trait: `character#/char_469_indigo/trait` status=present；候选分别引用、不合并: `character#/char_469_indigo/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_469_indigo/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 异客 — `char_472_pasngr`

- 配置: `character#/char_472_pasngr`；分类=`operator_config`；profession=`CASTER`；子职业=`chain`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_472_pasngr/phases/0`; index=1 maxLevel=80 `character#/char_472_pasngr/phases/1`; index=2 maxLevel=90 `character#/char_472_pasngr/phases/2`
- displayTokenDict: `character#/char_472_pasngr/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_472_pasngr/allSkillLvlup/0`, `character#/char_472_pasngr/allSkillLvlup/1`, `character#/char_472_pasngr/allSkillLvlup/2`, `character#/char_472_pasngr/allSkillLvlup/3`, `character#/char_472_pasngr/allSkillLvlup/4`, `character#/char_472_pasngr/allSkillLvlup/5`
- **S1 `skchr_pasngr_1`** 绑定 `character#/char_472_pasngr/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_pasngr_1/levels/0`; #2 `skill#/skchr_pasngr_1/levels/1`; #3 `skill#/skchr_pasngr_1/levels/2`; #4 `skill#/skchr_pasngr_1/levels/3`; #5 `skill#/skchr_pasngr_1/levels/4`; #6 `skill#/skchr_pasngr_1/levels/5`; #7 `skill#/skchr_pasngr_1/levels/6`; #8 `skill#/skchr_pasngr_1/levels/7`; #9 `skill#/skchr_pasngr_1/levels/8`; #10 `skill#/skchr_pasngr_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_472_pasngr/skills/0/levelUpCostCond/0`; #2 `character#/char_472_pasngr/skills/0/levelUpCostCond/1`; #3 `character#/char_472_pasngr/skills/0/levelUpCostCond/2`
- **S2 `skchr_pasngr_2`** 绑定 `character#/char_472_pasngr/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_pasngr_2/levels/0`; #2 `skill#/skchr_pasngr_2/levels/1`; #3 `skill#/skchr_pasngr_2/levels/2`; #4 `skill#/skchr_pasngr_2/levels/3`; #5 `skill#/skchr_pasngr_2/levels/4`; #6 `skill#/skchr_pasngr_2/levels/5`; #7 `skill#/skchr_pasngr_2/levels/6`; #8 `skill#/skchr_pasngr_2/levels/7`; #9 `skill#/skchr_pasngr_2/levels/8`; #10 `skill#/skchr_pasngr_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_472_pasngr/skills/1/levelUpCostCond/0`; #2 `character#/char_472_pasngr/skills/1/levelUpCostCond/1`; #3 `character#/char_472_pasngr/skills/1/levelUpCostCond/2`
- **S3 `skchr_pasngr_3`** 绑定 `character#/char_472_pasngr/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_pasngr_3/levels/0`; #2 `skill#/skchr_pasngr_3/levels/1`; #3 `skill#/skchr_pasngr_3/levels/2`; #4 `skill#/skchr_pasngr_3/levels/3`; #5 `skill#/skchr_pasngr_3/levels/4`; #6 `skill#/skchr_pasngr_3/levels/5`; #7 `skill#/skchr_pasngr_3/levels/6`; #8 `skill#/skchr_pasngr_3/levels/7`; #9 `skill#/skchr_pasngr_3/levels/8`; #10 `skill#/skchr_pasngr_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_472_pasngr/skills/2/levelUpCostCond/0`; #2 `character#/char_472_pasngr/skills/2/levelUpCostCond/1`; #3 `character#/char_472_pasngr/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_pasngr` 异客证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_pasngr`
  - 索引来源: `uniequip#/charEquip/char_472_pasngr/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_pasngr` 电磁调节器** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_pasngr`
  - 索引来源: `uniequip#/charEquip/char_472_pasngr/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_pasngr/phases/0`; 阶段 2: `battle_equip#/uniequip_002_pasngr/phases/1`; 阶段 3: `battle_equip#/uniequip_002_pasngr/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1635739200`; uniEquipShowEnd=`1635739200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_003_pasngr` 王权金币** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_003_pasngr`
  - 索引来源: `uniequip#/charEquip/char_472_pasngr/2`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_003_pasngr/phases/0`; 阶段 2: `battle_equip#/uniequip_003_pasngr/phases/1`; 阶段 3: `battle_equip#/uniequip_003_pasngr/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1654747200`; uniEquipShowEnd=`1654747200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_004_pasngr` 异客特限证章** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_004_pasngr`
  - 索引来源: `uniequip#/charEquip/char_472_pasngr/3`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_004_pasngr/phases/0`; 阶段 2: `battle_equip#/uniequip_004_pasngr/phases/1`; 阶段 3: `battle_equip#/uniequip_004_pasngr/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1770678000`; uniEquipShowEnd=`1773097200`; isSpecialEquip=`True`; specialEquipDesc=`适配限定模式`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/0/parts/1/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/1/parts/1/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/1/parts/3/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/1/parts/4/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/2/parts/1/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/2/parts/3/validInGameTag`=`sandbox`
  - 未解释限制: `battle_equip#/uniequip_004_pasngr/phases/2/parts/4/validInGameTag`=`sandbox`
- talents: `character#/char_472_pasngr/talents` status=present；候选分别引用、不合并: `character#/char_472_pasngr/talents/0/candidates/0`, `character#/char_472_pasngr/talents/0/candidates/1`, `character#/char_472_pasngr/talents/0/candidates/2`, `character#/char_472_pasngr/talents/0/candidates/3`, `character#/char_472_pasngr/talents/1/candidates/0`, `character#/char_472_pasngr/talents/1/candidates/1`
- trait: `character#/char_472_pasngr/trait` status=present；候选分别引用、不合并: `character#/char_472_pasngr/trait/candidates/0`, `character#/char_472_pasngr/trait/candidates/1`
- 描述/trait 文本入口: `character#/char_472_pasngr/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `special_module_scope_not_audited`: `uniequip#/equipDict/uniequip_004_pasngr` — 特殊模组限制未核对，不能直接当作普通场景合法候选。

### 蚀清 — `char_489_serum`

- 配置: `character#/char_489_serum`；分类=`operator_config`；profession=`CASTER`；子职业=`blastcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_489_serum/phases/0`; index=1 maxLevel=70 `character#/char_489_serum/phases/1`; index=2 maxLevel=80 `character#/char_489_serum/phases/2`
- displayTokenDict: `character#/char_489_serum/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_489_serum/allSkillLvlup/0`, `character#/char_489_serum/allSkillLvlup/1`, `character#/char_489_serum/allSkillLvlup/2`, `character#/char_489_serum/allSkillLvlup/3`, `character#/char_489_serum/allSkillLvlup/4`, `character#/char_489_serum/allSkillLvlup/5`
- **S1 `skchr_serum_1`** 绑定 `character#/char_489_serum/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_serum_1/levels/0`; #2 `skill#/skchr_serum_1/levels/1`; #3 `skill#/skchr_serum_1/levels/2`; #4 `skill#/skchr_serum_1/levels/3`; #5 `skill#/skchr_serum_1/levels/4`; #6 `skill#/skchr_serum_1/levels/5`; #7 `skill#/skchr_serum_1/levels/6`; #8 `skill#/skchr_serum_1/levels/7`; #9 `skill#/skchr_serum_1/levels/8`; #10 `skill#/skchr_serum_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_489_serum/skills/0/levelUpCostCond/0`; #2 `character#/char_489_serum/skills/0/levelUpCostCond/1`; #3 `character#/char_489_serum/skills/0/levelUpCostCond/2`
- **S2 `skchr_serum_2`** 绑定 `character#/char_489_serum/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_serum_2/levels/0`; #2 `skill#/skchr_serum_2/levels/1`; #3 `skill#/skchr_serum_2/levels/2`; #4 `skill#/skchr_serum_2/levels/3`; #5 `skill#/skchr_serum_2/levels/4`; #6 `skill#/skchr_serum_2/levels/5`; #7 `skill#/skchr_serum_2/levels/6`; #8 `skill#/skchr_serum_2/levels/7`; #9 `skill#/skchr_serum_2/levels/8`; #10 `skill#/skchr_serum_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_489_serum/skills/1/levelUpCostCond/0`; #2 `character#/char_489_serum/skills/1/levelUpCostCond/1`; #3 `character#/char_489_serum/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_serum` 蚀清证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_serum`
  - 索引来源: `uniequip#/charEquip/char_489_serum/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1678161600`; uniEquipShowEnd=`1678161600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_serum` 无可抹消** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_serum`
  - 索引来源: `uniequip#/charEquip/char_489_serum/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_serum/phases/0`; 阶段 2: `battle_equip#/uniequip_002_serum/phases/1`; 阶段 3: `battle_equip#/uniequip_002_serum/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1678161600`; uniEquipShowEnd=`1678161600`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_489_serum/talents` status=present；候选分别引用、不合并: `character#/char_489_serum/talents/0/candidates/0`, `character#/char_489_serum/talents/0/candidates/1`, `character#/char_489_serum/talents/0/candidates/2`, `character#/char_489_serum/talents/0/candidates/3`
- trait: `character#/char_489_serum/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_489_serum/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 折光 — `char_499_kaitou`

- 配置: `character#/char_499_kaitou`；分类=`operator_config`；profession=`CASTER`；子职业=`primcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_499_kaitou/phases/0`; index=1 maxLevel=70 `character#/char_499_kaitou/phases/1`; index=2 maxLevel=80 `character#/char_499_kaitou/phases/2`
- displayTokenDict: `character#/char_499_kaitou/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_499_kaitou/allSkillLvlup/0`, `character#/char_499_kaitou/allSkillLvlup/1`, `character#/char_499_kaitou/allSkillLvlup/2`, `character#/char_499_kaitou/allSkillLvlup/3`, `character#/char_499_kaitou/allSkillLvlup/4`, `character#/char_499_kaitou/allSkillLvlup/5`
- **S1 `skchr_kaitou_1`** 绑定 `character#/char_499_kaitou/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_kaitou_1/levels/0`; #2 `skill#/skchr_kaitou_1/levels/1`; #3 `skill#/skchr_kaitou_1/levels/2`; #4 `skill#/skchr_kaitou_1/levels/3`; #5 `skill#/skchr_kaitou_1/levels/4`; #6 `skill#/skchr_kaitou_1/levels/5`; #7 `skill#/skchr_kaitou_1/levels/6`; #8 `skill#/skchr_kaitou_1/levels/7`; #9 `skill#/skchr_kaitou_1/levels/8`; #10 `skill#/skchr_kaitou_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_499_kaitou/skills/0/levelUpCostCond/0`; #2 `character#/char_499_kaitou/skills/0/levelUpCostCond/1`; #3 `character#/char_499_kaitou/skills/0/levelUpCostCond/2`
- **S2 `skchr_kaitou_2`** 绑定 `character#/char_499_kaitou/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_kaitou_2/levels/0`; #2 `skill#/skchr_kaitou_2/levels/1`; #3 `skill#/skchr_kaitou_2/levels/2`; #4 `skill#/skchr_kaitou_2/levels/3`; #5 `skill#/skchr_kaitou_2/levels/4`; #6 `skill#/skchr_kaitou_2/levels/5`; #7 `skill#/skchr_kaitou_2/levels/6`; #8 `skill#/skchr_kaitou_2/levels/7`; #9 `skill#/skchr_kaitou_2/levels/8`; #10 `skill#/skchr_kaitou_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_499_kaitou/skills/1/levelUpCostCond/0`; #2 `character#/char_499_kaitou/skills/1/levelUpCostCond/1`; #3 `character#/char_499_kaitou/skills/1/levelUpCostCond/2`
- **模组 `uniequip_001_kaitou` 折光证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_kaitou`
  - 索引来源: `uniequip#/charEquip/char_499_kaitou/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_kaitou` 凡石** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_kaitou`
  - 索引来源: `uniequip#/charEquip/char_499_kaitou/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_kaitou/phases/0`; 阶段 2: `battle_equip#/uniequip_002_kaitou/phases/1`; 阶段 3: `battle_equip#/uniequip_002_kaitou/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`50`; uniEquipGetTime=`1754107200`; uniEquipShowEnd=`1756958400`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_499_kaitou/talents` status=present；候选分别引用、不合并: `character#/char_499_kaitou/talents/0/candidates/0`, `character#/char_499_kaitou/talents/0/candidates/1`, `character#/char_499_kaitou/talents/0/candidates/2`, `character#/char_499_kaitou/talents/0/candidates/3`
- trait: `character#/char_499_kaitou/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_499_kaitou/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 杜林 — `char_501_durin`

- 配置: `character#/char_501_durin`；分类=`operator_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_2`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=30 `character#/char_501_durin/phases/0`
- displayTokenDict: `character#/char_501_durin/displayTokenDict` = `None`
- 共用技能升级项: 空列表/缺失见缺口
- 技能绑定: 无；不补造技能或专精。
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_501_durin/talents` status=present；候选分别引用、不合并: `character#/char_501_durin/talents/0/candidates/0`
- trait: `character#/char_501_durin/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_501_durin/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 1 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 预备干员-术师 — `char_505_rcast`

- 配置: `character#/char_505_rcast`；分类=`unobtainable_char_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_3`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=40 `character#/char_505_rcast/phases/0`; index=1 maxLevel=55 `character#/char_505_rcast/phases/1`
- displayTokenDict: `character#/char_505_rcast/displayTokenDict` = `None`
- 共用技能升级项: 空列表/缺失见缺口
- 技能绑定: 无；不补造技能或专精。
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_505_rcast/talents` status=null；候选分别引用、不合并: 无 candidates
- trait: `character#/char_505_rcast/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_505_rcast/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 2 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `unobtainable_char_scope_unresolved`: `character#/char_505_rcast` — char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。

### Pith — `char_509_acast`

- 配置: `character#/char_509_acast`；分类=`unobtainable_char_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_509_acast/phases/0`; index=1 maxLevel=70 `character#/char_509_acast/phases/1`; index=2 maxLevel=80 `character#/char_509_acast/phases/2`
- displayTokenDict: `character#/char_509_acast/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_509_acast/allSkillLvlup/0`, `character#/char_509_acast/allSkillLvlup/1`, `character#/char_509_acast/allSkillLvlup/2`, `character#/char_509_acast/allSkillLvlup/3`, `character#/char_509_acast/allSkillLvlup/4`, `character#/char_509_acast/allSkillLvlup/5`
- **S1 `skchr_acast_1`** 绑定 `character#/char_509_acast/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_acast_1/levels/0`; #2 `skill#/skchr_acast_1/levels/1`; #3 `skill#/skchr_acast_1/levels/2`; #4 `skill#/skchr_acast_1/levels/3`; #5 `skill#/skchr_acast_1/levels/4`; #6 `skill#/skchr_acast_1/levels/5`; #7 `skill#/skchr_acast_1/levels/6`; #8 `skill#/skchr_acast_1/levels/7`; #9 `skill#/skchr_acast_1/levels/8`; #10 `skill#/skchr_acast_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_509_acast/skills/0/levelUpCostCond/0`; #2 `character#/char_509_acast/skills/0/levelUpCostCond/1`; #3 `character#/char_509_acast/skills/0/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_509_acast/talents` status=present；候选分别引用、不合并: `character#/char_509_acast/talents/0/candidates/0`, `character#/char_509_acast/talents/0/candidates/1`
- trait: `character#/char_509_acast/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_509_acast/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `unobtainable_char_scope_unresolved`: `character#/char_509_acast` — char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。

### 预备干员-术师 — `char_604_ccast`

- 配置: `character#/char_604_ccast`；分类=`unobtainable_char_config`；profession=`CASTER`；子职业=`corecaster`；rarity=`TIER_4`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=45 `character#/char_604_ccast/phases/0`; index=1 maxLevel=60 `character#/char_604_ccast/phases/1`; index=2 maxLevel=70 `character#/char_604_ccast/phases/2`
- displayTokenDict: `character#/char_604_ccast/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_604_ccast/allSkillLvlup/0`, `character#/char_604_ccast/allSkillLvlup/1`, `character#/char_604_ccast/allSkillLvlup/2`, `character#/char_604_ccast/allSkillLvlup/3`, `character#/char_604_ccast/allSkillLvlup/4`, `character#/char_604_ccast/allSkillLvlup/5`
- **S1 `skcom_magic_rage[1]`** 绑定 `character#/char_604_ccast/skills/0`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[1]/levels/0`; #2 `skill#/skcom_magic_rage[1]/levels/1`; #3 `skill#/skcom_magic_rage[1]/levels/2`; #4 `skill#/skcom_magic_rage[1]/levels/3`; #5 `skill#/skcom_magic_rage[1]/levels/4`; #6 `skill#/skcom_magic_rage[1]/levels/5`; #7 `skill#/skcom_magic_rage[1]/levels/6`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- **S2 `skcom_magic_rage[2]`** 绑定 `character#/char_604_ccast/skills/1`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[2]/levels/0`; #2 `skill#/skcom_magic_rage[2]/levels/1`; #3 `skill#/skcom_magic_rage[2]/levels/2`; #4 `skill#/skcom_magic_rage[2]/levels/3`; #5 `skill#/skcom_magic_rage[2]/levels/4`; #6 `skill#/skcom_magic_rage[2]/levels/5`; #7 `skill#/skcom_magic_rage[2]/levels/6`; #8 `skill#/skcom_magic_rage[2]/levels/7`; #9 `skill#/skcom_magic_rage[2]/levels/8`; #10 `skill#/skcom_magic_rage[2]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_604_ccast/skills/1/levelUpCostCond/0`; #2 `character#/char_604_ccast/skills/1/levelUpCostCond/1`; #3 `character#/char_604_ccast/skills/1/levelUpCostCond/2`
- **S3 `skcom_magic_rage[3]`** 绑定 `character#/char_604_ccast/skills/2`
  - 所有实际 levels: #1 `skill#/skcom_magic_rage[3]/levels/0`; #2 `skill#/skcom_magic_rage[3]/levels/1`; #3 `skill#/skcom_magic_rage[3]/levels/2`; #4 `skill#/skcom_magic_rage[3]/levels/3`; #5 `skill#/skcom_magic_rage[3]/levels/4`; #6 `skill#/skcom_magic_rage[3]/levels/5`; #7 `skill#/skcom_magic_rage[3]/levels/6`; #8 `skill#/skcom_magic_rage[3]/levels/7`; #9 `skill#/skcom_magic_rage[3]/levels/8`; #10 `skill#/skcom_magic_rage[3]/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_604_ccast/skills/2/levelUpCostCond/0`; #2 `character#/char_604_ccast/skills/2/levelUpCostCond/1`; #3 `character#/char_604_ccast/skills/2/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/char_604_ccast/talents` status=present；候选分别引用、不合并: `character#/char_604_ccast/talents/0/candidates/0`, `character#/char_604_ccast/talents/0/candidates/1`
- trait: `character#/char_604_ccast/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/char_604_ccast/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `unobtainable_char_scope_unresolved`: `character#/char_604_ccast` — char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。

### Pith — `char_612_accast`

- 配置: `character#/char_612_accast`；分类=`unobtainable_char_config`；profession=`CASTER`；子职业=`splashcaster`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/char_612_accast/phases/0`; index=1 maxLevel=80 `character#/char_612_accast/phases/1`; index=2 maxLevel=90 `character#/char_612_accast/phases/2`
- displayTokenDict: `character#/char_612_accast/displayTokenDict` = `None`
- 共用技能升级项: `character#/char_612_accast/allSkillLvlup/0`, `character#/char_612_accast/allSkillLvlup/1`, `character#/char_612_accast/allSkillLvlup/2`, `character#/char_612_accast/allSkillLvlup/3`, `character#/char_612_accast/allSkillLvlup/4`, `character#/char_612_accast/allSkillLvlup/5`
- **S1 `skchr_accast_1`** 绑定 `character#/char_612_accast/skills/0`
  - 所有实际 levels: #1 `skill#/skchr_accast_1/levels/0`; #2 `skill#/skchr_accast_1/levels/1`; #3 `skill#/skchr_accast_1/levels/2`; #4 `skill#/skchr_accast_1/levels/3`; #5 `skill#/skchr_accast_1/levels/4`; #6 `skill#/skchr_accast_1/levels/5`; #7 `skill#/skchr_accast_1/levels/6`; #8 `skill#/skchr_accast_1/levels/7`; #9 `skill#/skchr_accast_1/levels/8`; #10 `skill#/skchr_accast_1/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_612_accast/skills/0/levelUpCostCond/0`; #2 `character#/char_612_accast/skills/0/levelUpCostCond/1`; #3 `character#/char_612_accast/skills/0/levelUpCostCond/2`
- **S2 `skchr_accast_2`** 绑定 `character#/char_612_accast/skills/1`
  - 所有实际 levels: #1 `skill#/skchr_accast_2/levels/0`; #2 `skill#/skchr_accast_2/levels/1`; #3 `skill#/skchr_accast_2/levels/2`; #4 `skill#/skchr_accast_2/levels/3`; #5 `skill#/skchr_accast_2/levels/4`; #6 `skill#/skchr_accast_2/levels/5`; #7 `skill#/skchr_accast_2/levels/6`; #8 `skill#/skchr_accast_2/levels/7`; #9 `skill#/skchr_accast_2/levels/8`; #10 `skill#/skchr_accast_2/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_612_accast/skills/1/levelUpCostCond/0`; #2 `character#/char_612_accast/skills/1/levelUpCostCond/1`; #3 `character#/char_612_accast/skills/1/levelUpCostCond/2`
- **S3 `skchr_accast_3`** 绑定 `character#/char_612_accast/skills/2`
  - 所有实际 levels: #1 `skill#/skchr_accast_3/levels/0`; #2 `skill#/skchr_accast_3/levels/1`; #3 `skill#/skchr_accast_3/levels/2`; #4 `skill#/skchr_accast_3/levels/3`; #5 `skill#/skchr_accast_3/levels/4`; #6 `skill#/skchr_accast_3/levels/5`; #7 `skill#/skchr_accast_3/levels/6`; #8 `skill#/skchr_accast_3/levels/7`; #9 `skill#/skchr_accast_3/levels/8`; #10 `skill#/skchr_accast_3/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/char_612_accast/skills/2/levelUpCostCond/0`; #2 `character#/char_612_accast/skills/2/levelUpCostCond/1`; #3 `character#/char_612_accast/skills/2/levelUpCostCond/2`
- **模组 `uniequip_001_accast` Pith证章** type=`INITIAL`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_001_accast`
  - 索引来源: `uniequip#/charEquip/char_612_accast/0`
  - battle_equip=absent；没有阶段记录（不推断效果）
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_0`; unlockLevel=`0`; uniEquipGetTime=`1731657600`; uniEquipShowEnd=`1733371200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- **模组 `uniequip_002_accast` Pith证章** type=`ADVANCED`；索引归属确认候选=True；可用性未审计；`uniequip#/equipDict/uniequip_002_accast`
  - 索引来源: `uniequip#/charEquip/char_612_accast/1`
  - battle_equip=present；阶段 1: `battle_equip#/uniequip_002_accast/phases/0`; 阶段 2: `battle_equip#/uniequip_002_accast/phases/1`; 阶段 3: `battle_equip#/uniequip_002_accast/phases/2`
  - 解锁/日期/限制字段（仅配置值）: unlockEvolvePhase=`PHASE_2`; unlockLevel=`60`; uniEquipGetTime=`1731657600`; uniEquipShowEnd=`1733371200`; isSpecialEquip=`False`; specialEquipDesc=`None`
- talents: `character#/char_612_accast/talents` status=present；候选分别引用、不合并: `character#/char_612_accast/talents/0/candidates/0`, `character#/char_612_accast/talents/0/candidates/1`, `character#/char_612_accast/talents/0/candidates/2`, `character#/char_612_accast/talents/1/candidates/0`
- trait: `character#/char_612_accast/trait` status=present；候选分别引用、不合并: `character#/char_612_accast/trait/candidates/0`
- 描述/trait 文本入口: `character#/char_612_accast/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 6 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `unobtainable_char_scope_unresolved`: `character#/char_612_accast` — char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。


## 递归取得的非 CASTER 关联单位（不作为术师干员计数）

### 沙之碑 — `token_10011_beewax_oblisk`

- 配置: `character#/token_10011_beewax_oblisk`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10011_beewax_oblisk/phases/0`; index=1 maxLevel=70 `character#/token_10011_beewax_oblisk/phases/1`; index=2 maxLevel=80 `character#/token_10011_beewax_oblisk/phases/2`
- displayTokenDict: `character#/token_10011_beewax_oblisk/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10011_beewax_oblisk/allSkillLvlup/0`, `character#/token_10011_beewax_oblisk/allSkillLvlup/1`, `character#/token_10011_beewax_oblisk/allSkillLvlup/2`, `character#/token_10011_beewax_oblisk/allSkillLvlup/3`, `character#/token_10011_beewax_oblisk/allSkillLvlup/4`, `character#/token_10011_beewax_oblisk/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10011_beewax_oblisk/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10011_beewax_oblisk/skills/0/levelUpCostCond/0`; #2 `character#/token_10011_beewax_oblisk/skills/0/levelUpCostCond/1`; #3 `character#/token_10011_beewax_oblisk/skills/0/levelUpCostCond/2`
- **S2 `sktok_beewax`** 绑定 `character#/token_10011_beewax_oblisk/skills/1`
  - 所有实际 levels: #1 `skill#/sktok_beewax/levels/0`; #2 `skill#/sktok_beewax/levels/1`; #3 `skill#/sktok_beewax/levels/2`; #4 `skill#/sktok_beewax/levels/3`; #5 `skill#/sktok_beewax/levels/4`; #6 `skill#/sktok_beewax/levels/5`; #7 `skill#/sktok_beewax/levels/6`; #8 `skill#/sktok_beewax/levels/7`; #9 `skill#/sktok_beewax/levels/8`; #10 `skill#/sktok_beewax/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10011_beewax_oblisk/skills/1/levelUpCostCond/0`; #2 `character#/token_10011_beewax_oblisk/skills/1/levelUpCostCond/1`; #3 `character#/token_10011_beewax_oblisk/skills/1/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10011_beewax_oblisk/talents` status=present；候选分别引用、不合并: `character#/token_10011_beewax_oblisk/talents/0/candidates/0`
- trait: `character#/token_10011_beewax_oblisk/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10011_beewax_oblisk/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 13 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10011_beewax_oblisk/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

### “小自在” — `token_10015_dusk_drgn`

- 配置: `character#/token_10015_dusk_drgn`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10015_dusk_drgn/phases/0`; index=1 maxLevel=80 `character#/token_10015_dusk_drgn/phases/1`; index=2 maxLevel=90 `character#/token_10015_dusk_drgn/phases/2`
- displayTokenDict: `character#/token_10015_dusk_drgn/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10015_dusk_drgn/allSkillLvlup/0`, `character#/token_10015_dusk_drgn/allSkillLvlup/1`, `character#/token_10015_dusk_drgn/allSkillLvlup/2`, `character#/token_10015_dusk_drgn/allSkillLvlup/3`, `character#/token_10015_dusk_drgn/allSkillLvlup/4`, `character#/token_10015_dusk_drgn/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10015_dusk_drgn/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10015_dusk_drgn/skills/0/levelUpCostCond/0`; #2 `character#/token_10015_dusk_drgn/skills/0/levelUpCostCond/1`; #3 `character#/token_10015_dusk_drgn/skills/0/levelUpCostCond/2`
- **S2 `None`** 绑定 `character#/token_10015_dusk_drgn/skills/1`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10015_dusk_drgn/skills/1/levelUpCostCond/0`; #2 `character#/token_10015_dusk_drgn/skills/1/levelUpCostCond/1`; #3 `character#/token_10015_dusk_drgn/skills/1/levelUpCostCond/2`
- **S3 `None`** 绑定 `character#/token_10015_dusk_drgn/skills/2`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10015_dusk_drgn/skills/2/levelUpCostCond/0`; #2 `character#/token_10015_dusk_drgn/skills/2/levelUpCostCond/1`; #3 `character#/token_10015_dusk_drgn/skills/2/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10015_dusk_drgn/talents` status=present；候选分别引用、不合并: `character#/token_10015_dusk_drgn/talents/0/candidates/0`, `character#/token_10015_dusk_drgn/talents/0/candidates/1`
- trait: `character#/token_10015_dusk_drgn/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10015_dusk_drgn/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 5 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10015_dusk_drgn/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10015_dusk_drgn/skills/1/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10015_dusk_drgn/skills/2/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

### 旧日残影 — `token_10024_ebnhlz_rcube`

- 配置: `character#/token_10024_ebnhlz_rcube`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10024_ebnhlz_rcube/phases/0`; index=1 maxLevel=80 `character#/token_10024_ebnhlz_rcube/phases/1`; index=2 maxLevel=90 `character#/token_10024_ebnhlz_rcube/phases/2`
- displayTokenDict: `character#/token_10024_ebnhlz_rcube/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10024_ebnhlz_rcube/allSkillLvlup/0`, `character#/token_10024_ebnhlz_rcube/allSkillLvlup/1`, `character#/token_10024_ebnhlz_rcube/allSkillLvlup/2`, `character#/token_10024_ebnhlz_rcube/allSkillLvlup/3`, `character#/token_10024_ebnhlz_rcube/allSkillLvlup/4`, `character#/token_10024_ebnhlz_rcube/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10024_ebnhlz_rcube/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10024_ebnhlz_rcube/skills/0/levelUpCostCond/0`; #2 `character#/token_10024_ebnhlz_rcube/skills/0/levelUpCostCond/1`; #3 `character#/token_10024_ebnhlz_rcube/skills/0/levelUpCostCond/2`
- **S2 `sktok_ebnhlz_token`** 绑定 `character#/token_10024_ebnhlz_rcube/skills/1`
  - 所有实际 levels: #1 `skill#/sktok_ebnhlz_token/levels/0`; #2 `skill#/sktok_ebnhlz_token/levels/1`; #3 `skill#/sktok_ebnhlz_token/levels/2`; #4 `skill#/sktok_ebnhlz_token/levels/3`; #5 `skill#/sktok_ebnhlz_token/levels/4`; #6 `skill#/sktok_ebnhlz_token/levels/5`; #7 `skill#/sktok_ebnhlz_token/levels/6`; #8 `skill#/sktok_ebnhlz_token/levels/7`; #9 `skill#/sktok_ebnhlz_token/levels/8`; #10 `skill#/sktok_ebnhlz_token/levels/9`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10024_ebnhlz_rcube/skills/1/levelUpCostCond/0`; #2 `character#/token_10024_ebnhlz_rcube/skills/1/levelUpCostCond/1`; #3 `character#/token_10024_ebnhlz_rcube/skills/1/levelUpCostCond/2`
- **S3 `None`** 绑定 `character#/token_10024_ebnhlz_rcube/skills/2`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10024_ebnhlz_rcube/skills/2/levelUpCostCond/0`; #2 `character#/token_10024_ebnhlz_rcube/skills/2/levelUpCostCond/1`; #3 `character#/token_10024_ebnhlz_rcube/skills/2/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10024_ebnhlz_rcube/talents` status=present；候选分别引用、不合并: `character#/token_10024_ebnhlz_rcube/talents/0/candidates/0`
- trait: `character#/token_10024_ebnhlz_rcube/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10024_ebnhlz_rcube/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10024_ebnhlz_rcube/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10024_ebnhlz_rcube/skills/2/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

### 木偶舞者 — `token_10042_tecno_puppet`

- 配置: `character#/token_10042_tecno_puppet`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_5`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10042_tecno_puppet/phases/0`; index=1 maxLevel=70 `character#/token_10042_tecno_puppet/phases/1`; index=2 maxLevel=80 `character#/token_10042_tecno_puppet/phases/2`
- displayTokenDict: `character#/token_10042_tecno_puppet/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10042_tecno_puppet/allSkillLvlup/0`, `character#/token_10042_tecno_puppet/allSkillLvlup/1`, `character#/token_10042_tecno_puppet/allSkillLvlup/2`, `character#/token_10042_tecno_puppet/allSkillLvlup/3`, `character#/token_10042_tecno_puppet/allSkillLvlup/4`, `character#/token_10042_tecno_puppet/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10042_tecno_puppet/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10042_tecno_puppet/skills/0/levelUpCostCond/0`; #2 `character#/token_10042_tecno_puppet/skills/0/levelUpCostCond/1`; #3 `character#/token_10042_tecno_puppet/skills/0/levelUpCostCond/2`
- **S2 `None`** 绑定 `character#/token_10042_tecno_puppet/skills/1`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10042_tecno_puppet/skills/1/levelUpCostCond/0`; #2 `character#/token_10042_tecno_puppet/skills/1/levelUpCostCond/1`; #3 `character#/token_10042_tecno_puppet/skills/1/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10042_tecno_puppet/talents` status=null；候选分别引用、不合并: 无 candidates
- trait: `character#/token_10042_tecno_puppet/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10042_tecno_puppet/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10042_tecno_puppet/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10042_tecno_puppet/skills/1/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

### 悲叹的仆役 — `token_10043_necras_skeltn`

- 配置: `character#/token_10043_necras_skeltn`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10043_necras_skeltn/phases/0`; index=1 maxLevel=80 `character#/token_10043_necras_skeltn/phases/1`; index=2 maxLevel=90 `character#/token_10043_necras_skeltn/phases/2`
- displayTokenDict: `character#/token_10043_necras_skeltn/displayTokenDict` = `None`
- 共用技能升级项: 空列表/缺失见缺口
- **S1 `sktok_necras_skeltn_1`** 绑定 `character#/token_10043_necras_skeltn/skills/0`
  - 所有实际 levels: #1 `skill#/sktok_necras_skeltn_1/levels/0`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- **S2 `sktok_necras_skeltn_2`** 绑定 `character#/token_10043_necras_skeltn/skills/1`
  - 所有实际 levels: #1 `skill#/sktok_necras_skeltn_2/levels/0`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- **S3 `sktok_necras_skeltn_3`** 绑定 `character#/token_10043_necras_skeltn/skills/2`
  - 所有实际 levels: #1 `skill#/sktok_necras_skeltn_3/levels/0`
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: 空列表/缺失见缺口
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10043_necras_skeltn/talents` status=null；候选分别引用、不合并: 无 candidates
- trait: `character#/token_10043_necras_skeltn/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10043_necras_skeltn/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 4 条，逐条来源和解析状态见 inventory.json 的 range_references。

### 保护目标（冻结状态） — `token_10058_sbell2_icetgt`

- 配置: `character#/token_10058_sbell2_icetgt`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10058_sbell2_icetgt/phases/0`; index=1 maxLevel=80 `character#/token_10058_sbell2_icetgt/phases/1`; index=2 maxLevel=90 `character#/token_10058_sbell2_icetgt/phases/2`
- displayTokenDict: `character#/token_10058_sbell2_icetgt/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10058_sbell2_icetgt/allSkillLvlup/0`, `character#/token_10058_sbell2_icetgt/allSkillLvlup/1`, `character#/token_10058_sbell2_icetgt/allSkillLvlup/2`, `character#/token_10058_sbell2_icetgt/allSkillLvlup/3`, `character#/token_10058_sbell2_icetgt/allSkillLvlup/4`, `character#/token_10058_sbell2_icetgt/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10058_sbell2_icetgt/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10058_sbell2_icetgt/skills/0/levelUpCostCond/0`; #2 `character#/token_10058_sbell2_icetgt/skills/0/levelUpCostCond/1`; #3 `character#/token_10058_sbell2_icetgt/skills/0/levelUpCostCond/2`
- **S2 `None`** 绑定 `character#/token_10058_sbell2_icetgt/skills/1`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10058_sbell2_icetgt/skills/1/levelUpCostCond/0`; #2 `character#/token_10058_sbell2_icetgt/skills/1/levelUpCostCond/1`; #3 `character#/token_10058_sbell2_icetgt/skills/1/levelUpCostCond/2`
- **S3 `None`** 绑定 `character#/token_10058_sbell2_icetgt/skills/2`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10058_sbell2_icetgt/skills/2/levelUpCostCond/0`; #2 `character#/token_10058_sbell2_icetgt/skills/2/levelUpCostCond/1`; #3 `character#/token_10058_sbell2_icetgt/skills/2/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10058_sbell2_icetgt/talents` status=null；候选分别引用、不合并: 无 candidates
- trait: `character#/token_10058_sbell2_icetgt/trait` status=present；候选分别引用、不合并: `character#/token_10058_sbell2_icetgt/trait/candidates/0`, `character#/token_10058_sbell2_icetgt/trait/candidates/1`, `character#/token_10058_sbell2_icetgt/trait/candidates/2`
- 描述/trait 文本入口: `character#/token_10058_sbell2_icetgt/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10058_sbell2_icetgt/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10058_sbell2_icetgt/skills/1/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10058_sbell2_icetgt/skills/2/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

### 中继器 — `token_10070_aphris_pc`

- 配置: `character#/token_10070_aphris_pc`；分类=`derived_token`；profession=`TOKEN`；子职业=`notchar1`；rarity=`TIER_6`
- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。
- 阶段: index=0 maxLevel=50 `character#/token_10070_aphris_pc/phases/0`; index=1 maxLevel=80 `character#/token_10070_aphris_pc/phases/1`; index=2 maxLevel=90 `character#/token_10070_aphris_pc/phases/2`
- displayTokenDict: `character#/token_10070_aphris_pc/displayTokenDict` = `None`
- 共用技能升级项: `character#/token_10070_aphris_pc/allSkillLvlup/0`, `character#/token_10070_aphris_pc/allSkillLvlup/1`, `character#/token_10070_aphris_pc/allSkillLvlup/2`, `character#/token_10070_aphris_pc/allSkillLvlup/3`, `character#/token_10070_aphris_pc/allSkillLvlup/4`, `character#/token_10070_aphris_pc/allSkillLvlup/5`
- **S1 `None`** 绑定 `character#/token_10070_aphris_pc/skills/0`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10070_aphris_pc/skills/0/levelUpCostCond/0`; #2 `character#/token_10070_aphris_pc/skills/0/levelUpCostCond/1`; #3 `character#/token_10070_aphris_pc/skills/0/levelUpCostCond/2`
- **S2 `None`** 绑定 `character#/token_10070_aphris_pc/skills/1`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10070_aphris_pc/skills/1/levelUpCostCond/0`; #2 `character#/token_10070_aphris_pc/skills/1/levelUpCostCond/1`; #3 `character#/token_10070_aphris_pc/skills/1/levelUpCostCond/2`
- **S3 `None`** 绑定 `character#/token_10070_aphris_pc/skills/2`
  - 所有实际 levels: 未取得
  - levelUpCostCond 训练/专精配置项（不推断等级映射）: #1 `character#/token_10070_aphris_pc/skills/2/levelUpCostCond/0`; #2 `character#/token_10070_aphris_pc/skills/2/levelUpCostCond/1`; #3 `character#/token_10070_aphris_pc/skills/2/levelUpCostCond/2`
- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。
- talents: `character#/token_10070_aphris_pc/talents` status=present；候选分别引用、不合并: `character#/token_10070_aphris_pc/talents/0/candidates/0`, `character#/token_10070_aphris_pc/talents/0/candidates/1`, `character#/token_10070_aphris_pc/talents/0/candidates/2`
- trait: `character#/token_10070_aphris_pc/trait` status=null；候选分别引用、不合并: 无 candidates
- 描述/trait 文本入口: `character#/token_10070_aphris_pc/description`
- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。
- 递归可达单位: 无；不声明运行依赖闭包。
- 范围引用 3 条，逐条来源和解析状态见 inventory.json 的 range_references。
- 缺口 `null_skill_id_unresolved`: `character#/token_10070_aphris_pc/skills/0/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10070_aphris_pc/skills/1/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- 缺口 `null_skill_id_unresolved`: `character#/token_10070_aphris_pc/skills/2/skillId` — 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

## 完整局部缺口

- `char_002_amiya` `module_association_unconfirmed` `uniequip#/equipDict/uniequip_001_amiya2`: charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- `char_002_amiya` `missing_reference` `uniequip#/equipDict/uniequip_001_amiya2/tmplId`: character#char_1001_amiya2 未找到有效对象。
- `char_002_amiya` `module_association_unconfirmed` `uniequip#/equipDict/uniequip_001_amiya3`: charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- `char_002_amiya` `missing_reference` `uniequip#/equipDict/uniequip_001_amiya3/tmplId`: character#char_1037_amiya3 未找到有效对象。
- `char_002_amiya` `module_association_unconfirmed` `uniequip#/equipDict/uniequip_002_amiya2`: charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- `char_002_amiya` `missing_reference` `uniequip#/equipDict/uniequip_002_amiya2/tmplId`: character#char_1001_amiya2 未找到有效对象。
- `char_002_amiya` `module_association_unconfirmed` `uniequip#/equipDict/uniequip_002_amiya3`: charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。
- `char_002_amiya` `missing_reference` `uniequip#/equipDict/uniequip_002_amiya3/tmplId`: character#char_1037_amiya3 未找到有效对象。
- `char_2015_dusk` `special_module_scope_not_audited` `uniequip#/equipDict/uniequip_004_dusk`: 特殊模组限制未核对，不能直接当作普通场景合法候选。
- `char_4027_heyak` `special_module_scope_not_audited` `uniequip#/equipDict/uniequip_004_heyak`: 特殊模组限制未核对，不能直接当作普通场景合法候选。
- `char_472_pasngr` `special_module_scope_not_audited` `uniequip#/equipDict/uniequip_004_pasngr`: 特殊模组限制未核对，不能直接当作普通场景合法候选。
- `char_505_rcast` `unobtainable_char_scope_unresolved` `character#/char_505_rcast`: char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。
- `char_509_acast` `unobtainable_char_scope_unresolved` `character#/char_509_acast`: char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。
- `char_604_ccast` `unobtainable_char_scope_unresolved` `character#/char_604_ccast`: char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。
- `char_612_accast` `unobtainable_char_scope_unresolved` `character#/char_612_accast`: char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。
- `token_10011_beewax_oblisk` `null_skill_id_unresolved` `character#/token_10011_beewax_oblisk/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10015_dusk_drgn` `null_skill_id_unresolved` `character#/token_10015_dusk_drgn/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10015_dusk_drgn` `null_skill_id_unresolved` `character#/token_10015_dusk_drgn/skills/1/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10015_dusk_drgn` `null_skill_id_unresolved` `character#/token_10015_dusk_drgn/skills/2/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10024_ebnhlz_rcube` `null_skill_id_unresolved` `character#/token_10024_ebnhlz_rcube/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10024_ebnhlz_rcube` `null_skill_id_unresolved` `character#/token_10024_ebnhlz_rcube/skills/2/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10042_tecno_puppet` `null_skill_id_unresolved` `character#/token_10042_tecno_puppet/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10042_tecno_puppet` `null_skill_id_unresolved` `character#/token_10042_tecno_puppet/skills/1/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10058_sbell2_icetgt` `null_skill_id_unresolved` `character#/token_10058_sbell2_icetgt/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10058_sbell2_icetgt` `null_skill_id_unresolved` `character#/token_10058_sbell2_icetgt/skills/1/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10058_sbell2_icetgt` `null_skill_id_unresolved` `character#/token_10058_sbell2_icetgt/skills/2/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10070_aphris_pc` `null_skill_id_unresolved` `character#/token_10070_aphris_pc/skills/0/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10070_aphris_pc` `null_skill_id_unresolved` `character#/token_10070_aphris_pc/skills/1/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。
- `token_10070_aphris_pc` `null_skill_id_unresolved` `character#/token_10070_aphris_pc/skills/2/skillId`: 技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。

## 复现

同一脚本与同一输入产生确定性 JSON/Markdown（不嵌入当前时间或输出路径）。必须指定新的不存在的输出目录；即使已有空目录也拒绝。

```text
"E:\project\arkskill\.venv\Scripts\python.exe" -I "E:/project/arkskill/tools/inventory_casters.py" --snapshot "E:/project/arkskill/runs/2026-10-30-source-validation/gamedata" --out "<NEW_OUTPUT_DIRECTORY>" --survey-root "E:/project/arkskill/runs"
```

后续快照通过 --snapshot 显式指定；必须仍提供同 commit、同 repo/server 的五表 manifest 和匹配 SHA256。来源格式不兼容或校验失败时停止，不下载、不跨提交拼接、不修改原始文件。
