# 涤墨 815 录像的历史编队与开局落点

结算帧可辨认 12 名自带干员和 1 名助战的技能、模组型号及模组等级。按当期国服数据，13 人均为精英二满级。逻各斯和妮芙的技能数值分别只匹配专三。13 人的潜能与信赖均留空。 [结算画面](../video-config/frame-012.png) · [出战编队](../video-config/frame-011.png) · [逐项记录与哈希](roster.json)

## 实际出战配置

表中顺序与结算画面一致。每位干员的技能图标都与当期各个技能槽的图标逐项比对，共 38 个候选。模组根据结算卡上的型号和数字 3 读取，名称取自同一历史提交的模组表。逻各斯的界面标记 Δ 对应表内代号 D。 [技能图标对照](skill-comparison.png) · [逐图出处及哈希](skill-comparison.sources.json)

| 干员 | 结算显示等级 | 携带技能 | 携带模组（均为三级） |
| --- | ---: | --- | --- |
| 荒芜拉普兰德 | 90 | S3 终幕·浩劫 | FUN-X 狼时 |
| 莫斯提马 | 90 | S3 序时之匙 | SPC-Y 锁与匙之家 |
| 圣聆初雪 | 90 | S3 群山俯首 | PLX-Y 千分之一的心 |
| 死芒 | 90 | S2 折朽 | SOC-X 未处理的遗产 |
| 烛煌 | 90 | S3 众恶的焚场 | PRI-X 热切的期盼 |
| 逻各斯 | 90 | S2 提喻，专三 | CCR-Δ 来自河谷的笔盒 |
| 澄闪 | 90 | S3 澄净闪耀 | FUN-Y 梦想终将实现 |
| 玛露西尔 | 90 | S3 爆破魔法 | SPC-Y 才女的藏书 |
| 妮芙（助战） | 90 | S2 怵然震爆，专三 | PRI-Y 烦恼问诊匣 |
| 夕 | 90 | S2 泼墨淋漓 | SPC-Y “终夜无寐” |
| 和弦 | 80 | S2 沉溺之灾 | MSC-X 情报人员资料夹 |
| 真言 | 90 | S3 无言为真 | PRI-X 中枢神经探测模块 |
| 艾雅法拉 | 90 | S2 点燃 | CCR-X “错过的声音” |

其余 11 人的技能旁同样可见三枚白点。当前记录保留这个徽标，以下两人另有数值可独立区分专精。

- 逻各斯开局面板显示「提喻」、持续 20 秒、法术抗性 +70、每 0.5 秒造成 75% 攻击力的伤害。在历史表 `skchr_logos_2` 中，10 个等级里仅第 10 级同时满足。 [开局面板，视频 41.375 秒](../video-opening-all-frames/frame-153.png)
- 妮芙助战页选中第二技能和 PRI-Y 三级，所选技能显示初始技力 9、消耗 12。在同版本 `skchr_nymph_2` 的 10 组数值中仅第 10 级匹配。 [助战面板，视频 10 秒](../video-config/frame-010.png)

图标对照采用另一份国服资源镜像，固定在 7 月 3 日提交 `55e3811c3b21775d3917679b6e9c3036e0a6a595`。每张原图均逐字节校验了固定提交下的 Git blob SHA-1 和长度。来源清单同时记录每项 SHA-256、固定下载地址及录像裁切坐标。 [资源仓库固定提交](https://github.com/yuanyan3060/ArknightsGameResource/commit/55e3811c3b21775d3917679b6e9c3036e0a6a595) · [来源清单](skill-comparison.sources.json)

## 逻各斯的开局落点

历史地图为 8 行 × 12 列。按完整地图数组从上到下、从左到右零起计数，上方蓝门在 `[0][5]`，下方蓝门与红门在 `[6][4]`、`[6][6]`。以这三个地标对齐部署后的画面，逻各斯位于左上两连高台的右格 `[2][3]`，即 `mapData.tiles[63]`，属性为 `tile_wall / RANGED / HIGHLAND`。换算成路线从下往上的行号，位置为 `row=5, col=3`。选向框和落地圆环的箭头均朝右。 [选向](../video-opening-all-frames/frame-163.png) · [落地圆环](../video-opening-all-frames/frame-166.png) · [部署后全景](../video-opening-all-frames/frame-178.png) · [历史关卡](../dimo-stage-historical/level.json)

## 版本与失败重试

结算落款为 2026/07/08 03:07:17。按北京时间解释，截止于 7 月 7 日 19:07:17 UTC 的国服仓库 master 返回 7 月 3 日提交 `4c1010e9f40c4b33c995ffc32656175c618f25f6`。提交说明为客户端 2.7.41、数据 26-07-01-15-26-52_d3376d。录像未显示客户端构建或热更新哈希，日期相符的历史提交仍属于候选。 [截止查询](../historical-ref-before-recording/manifest.json) · [固定提交](https://github.com/Kengxxiao/ArknightsGameData/commit/4c1010e9f40c4b33c995ffc32656175c618f25f6)

角色、技能、模组、战斗模组、范围、关卡六份文件均通过冻结清单的 SHA-256、该提交 Git 树的 blob SHA-1 和字节数校验。首次角色文件只有 13,822,784 字节，是正确文件的前缀，短 224,607 字节，JSON 未闭合。同提交重试所得 14,047,391 字节与原源角色 blob `07f4395e09d0889931d0ad38cf6ef330cfb97925` 一致。历史关卡 blob 为 `b5bd6c7261fc0bfec1e4eeaad67f7b1362e5a2af`。 [失败记录](../gamedata-historical/manifest.json) · [角色文件元数据](../historical-character-integrity/response.json) · [六文件校验记录](roster.json)

将 11 月固定提交与 7 月历史关卡解析为 JSON 后逐字段比较，只有 `options` 和 `enemyDbRefs` 两个顶层字段的内容有差别，`mapData` 完全相同。部署对应的逻辑帧、运行时伤害和整局重放仍待验证。 [较晚关卡快照](../dimo-stage-pinned/manifest.json)
