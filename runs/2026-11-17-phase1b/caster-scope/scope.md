# 术师范围补充核对

国服配置提交 `7e560050b03c34661db1d322d008733072352b2a`。
在角色补充表中找到 4 条此前缺失引用的目标，尚待解析 0 条。

## 模板模组归属

逐项比对模组自身 ID、角色补表中的模板归属，以及模组索引所列的模板。

| 名称 | 模组 ID | 模板 ID | 模板职业 | 术师配置范围 |
| --- | --- | --- | --- | --- |
| 阿米娅证章（医疗） | `uniequip_001_amiya3` | `char_1037_amiya3` | MEDIC | 其他职业模板 |
| 带有灼痕的裙子 | `uniequip_002_amiya3` | `char_1037_amiya3` | MEDIC | 其他职业模板 |
| 阿米娅证章（近卫） | `uniequip_001_amiya2` | `char_1001_amiya2` | WARRIOR | 其他职业模板 |
| 待调弦的怒火 | `uniequip_002_amiya2` | `char_1001_amiya2` | WARRIOR | 其他职业模板 |

## 特限模组的逐部分条件

### 夕特限证章（`uniequip_004_dusk`）

| 等级 | 干员阶段属性 | 游戏标签 / 地图标签 / 部件目标（条数） |
| --- | --- | --- |
| 1 | atk=48.0、attack_speed=5.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TALENT` ×1 |
| 2 | atk=62.0、attack_speed=8.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TALENT` ×3、`无 / 无 / TALENT_DATA_ONLY` ×1 |
| 3 | atk=74.0、attack_speed=10.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TALENT` ×4、`无 / 无 / TALENT_DATA_ONLY` ×1 |

### 霍尔海雅特限证章（`uniequip_004_heyak`）

| 等级 | 干员阶段属性 | 游戏标签 / 地图标签 / 部件目标（条数） |
| --- | --- | --- |
| 1 | max_hp=100.0、atk=55.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TRAIT` ×1 |
| 2 | max_hp=120.0、atk=70.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TRAIT` ×1、`无 / 无 / TALENT_DATA_ONLY` ×1、`roguelike / 无 / TALENT` ×1 |
| 3 | max_hp=130.0、atk=80.0 | `无 / 无 / DISPLAY` ×1、`roguelike / 无 / TRAIT` ×1、`无 / 无 / TALENT_DATA_ONLY` ×1、`roguelike / 无 / TALENT` ×2 |

### 异客特限证章（`uniequip_004_pasngr`）

| 等级 | 干员阶段属性 | 游戏标签 / 地图标签 / 部件目标（条数） |
| --- | --- | --- |
| 1 | max_hp=100.0、atk=70.0 | `无 / 无 / DISPLAY` ×1、`sandbox / 无 / TALENT` ×1 |
| 2 | max_hp=130.0、atk=80.0 | `无 / 无 / DISPLAY` ×1、`sandbox / 无 / TALENT` ×3、`无 / 无 / TALENT_DATA_ONLY` ×1 |
| 3 | max_hp=150.0、atk=90.0 | `无 / 无 / DISPLAY` ×1、`sandbox / 无 / TALENT` ×3、`无 / 无 / TALENT_DATA_ONLY` ×1 |


## 未解项

- 本次解析的是此前盘点列为缺失的引用。模板职业归属来自配置。活动开放情况、装备解锁和战斗行为仍待验证。
- 模式条件位于部件，attributeBlackboard 位于阶段。两者在运行时如何共同应用尚待确认。
- 逐部件记录 DISPLAY、TALENT_DATA_ONLY 和资源引用，可按 JSON 中的 ref 回查原表。
- 限定模式外的装备资格、阶段属性和无标签部件的生效情况均待验证。
