# 术师技能启动、技力与持续参数盘点

配置提交：`7e560050b03c34661db1d322d008733072352b2a`。
60 名候选，134 个技能槽、1334 条按槽计的等级行。去重后为 124 个技能 ID、1234 行。
空技能数组（保留干员）：12F、GALLUS²、杜林。

## 测试分组（配置形状，不代表行为等价）

18 组；10 个技能槽的分组随等级变化。组内槽数去重，跨组不能相加当作总槽数。序号从 1 开始，指原表行而非已确认可用专精。

| skillType | spType | durationType | duration 符号 | increment | maxChargeTime | 槽数 | 示例（表内等级序号） |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `AUTO` | `INCREASE_WHEN_ATTACK` | `NONE` | `negative` | `1.0` | `1` | 1 | 真言 S1 (1–10) |
| `AUTO` | `INCREASE_WHEN_ATTACK` | `NONE` | `zero` | `1.0` | `1` | 1 | 史都华德 S1 (1–7) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `0.0` | `1` | 1 | 玛露西尔 S2 (1–10) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `1` | 13 | 烛煌 S1 (1–10)、圣聆初雪 S2 (1–10)、夜魔 S2 (1–10) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `2` | 7 | 伊芙利特 S2 (1–6)、艾雅法拉 S2 (4–7)、刻俄柏 S1 (7–8) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `3` | 5 | 伊芙利特 S2 (7–10)、艾雅法拉 S2 (8–10)、刻俄柏 S1 (9–10) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `positive` | `1.0` | `1` | 2 | 阿米娅 S2 (1–10)、维伊 S1 (1–10) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `zero` | `1.0` | `1` | 3 | 星源 S1 (1–6)、至简 S2 (1–3)、苦艾 S1 (1–10) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `zero` | `1.0` | `2` | 3 | 星源 S1 (7–7)、协律 S1 (1–10)、至简 S2 (4–6) |
| `AUTO` | `INCREASE_WITH_TIME` | `NONE` | `zero` | `1.0` | `3` | 2 | 星源 S1 (8–10)、至简 S2 (7–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `AMMO` | `negative` | `1.0` | `1` | 3 | 烛煌 S3 (1–10)、维伊 S3 (1–10)、谬因 S3 (1–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `0.0` | `1` | 2 | 玛露西尔 S1 (1–10)、玛露西尔 S3 (1–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `1` | 7 | 荒芜拉普兰德 S1 (1–10)、莱恩哈特 S2 (1–3)、复奏 S2 (1–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `2` | 4 | 圣聆初雪 S1 (1–10)、莱恩哈特 S2 (4–7)、妮芙 S2 (7–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `negative` | `1.0` | `3` | 1 | 莱恩哈特 S2 (8–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `positive` | `1.0` | `1` | 91 | 阿米娅 S1 (1–10)、阿米娅 S3 (1–10)、炎狱炎熔 S1 (1–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `positive` | `1.0` | `2` | 4 | 温米 S2 (1–10)、卡涅利安 S1 (1–10)、卡涅利安 S2 (1–10) |
| `MANUAL` | `INCREASE_WITH_TIME` | `NONE` | `zero` | `1.0` | `1` | 1 | 爱丽丝 S2 (1–10) |

## 与历史配置的结构化比较

对照提交：`4c1010e9f40c4b33c995ffc32656175c618f25f6`。只比较各自术师候选引用的配置。

- 各干员的完整 skills 数组：共有且相同 58 条；共有但不同 0 条；仅当前有 2 条；仅对照有 0 条。
- 所绑定的完整技能记录（含说明与黑板）：共有且相同 118 条；共有但不同 2 条；仅当前有 4 条；仅对照有 0 条。
  - `skchr_aroma_2`：10 处，首处 `skill#/skchr_aroma_2/levels/0/description`；其余位置见 JSON。
  - `skchr_sbell2_2`：10 处，首处 `skill#/skchr_sbell2_2/levels/0/description`；其余位置见 JSON。

逐等级原始参数、技能绑定覆盖键、各组的完整成员和版本来源见同目录 `skills.json`。

本清单没有计算技能可用帧。持续值非正、技力类型、次数上限均不能单独决定触发、扣费、锁技力或结束规则；即使两份技能表记录相同，也未比较角色的其他属性、能力脚本、模组、预制体或热更新。
