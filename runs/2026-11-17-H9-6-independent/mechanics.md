# 机制取证记录

范围：H9-6，望 S3 X3、结城理 S3 Y3，其余满配。完整覆盖清单见项目根目录 `mechanics/h9-6.json`，目前仍有缺口。这里记录实际取得的证据，不把字段名当成执行逻辑。

## 来源与版本

- 配置表提交：`fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad`。原始路径与哈希见 `sources.json`。
- 关卡来自 lutonada 快照，未提供可与客户端绑定的版本声明。当前不能宣称地图、配置表、APK、热更新完全匹配。
- APK：官方 78.0.0 Android 分发文件，完整包 1,861,585,573 字节。采用 HTTP Range 提取选定 ZIP 条目，未保存完整 APK，完整包 SHA-256 为 `null`，不能用条目校验替代整包哈希。
- `apk-native/manifest.json` 和 `apk-operators/manifest.json` 记录 URL、ETag、下载范围和解压条目的 SHA-256、CRC 校验。原件不修改。
- 基础原生程序 `libil2cpp.so`：SHA-256 `53c12224664f6fd4265905d12f5aaf74e315bc76584a5399d68c68defee14d2b`。
- 原始元数据：SHA-256 `48b712f1664a0a686fd26dfe981da52cc9741899c98e63548f3d76133f10b3fa`。

## 取得的结构证据

`tools/index_metadata.py` 仅支持上述元数据快照，先核对哈希，再对观察到的稀疏 XOR 区间作分析。没有伪造标准 magic/version，没有输出声称“完整解密”的元数据。首个受保护 literal 区间 `0x1000..0x5000` 仍未恢复；所用名称和成员表不在该区间。

通过的结构检查：所有头部区段位于文件内；名称有终止符且为有效 UTF-8；成员 token 类型正确；所有方法的声明类型与所属类型的范围一致；所有字段均有唯一所属类型。

结果保存在 `native-index-verified/`：49,681 个类型、301,881 个方法、364,690 个字段。`symbols.sqlite` 可本地查询，`battle-symbols.json` 保存重点条目，`manifest.json` 保存解析脚本哈希和限制。**这些是定义和符号，不是方法体。** 类型记录偏移 `+64` 的字段含义未确定。

参考的工具格式说明来自 [Il2CppDumper 原项目](https://github.com/Perfare/Il2CppDumper)。本包结构与标准布局有差异；未通过改写版本头强行导入。下载的工具和格式参考位于 `native-analysis/`。后续另行解析了 ELF 重定位，原生方法候选见下一节。

## 原生方法候选与算术对照

`tools/disassemble_battle.py` 检查库文件哈希后，解析 ELF64 的程序头和 `R_AARCH64_RELATIVE` 重定位；分别按程序集的方法 token 数量定位方法表。必须区分程序集：`GlobalConsts` 和 `FP` 位于 `Torappu.Common.dll`，不能用 `Assembly-CSharp.dll` 的 token 表去查它们。

第一版两个程序集取得唯一的数量匹配候选，映射到 215,855 个非零可执行地址，并导出 60 个重点方法的 ARM64 指令清单，保存在 `native-methods/`。当时未恢复模块名；后续的模块名证据见下一节。清单结束位置是下一已映射方法地址或 16 KiB 上限，不是已经证明的所有函数边界。

第一版 60 份清单中，候选 `BattleController.get_deltaPlayTimeFP`（`0x259a3dc`，136 字节）无法直接按 ARM64 解码，清单只有头部，`decoded_bytes=0`。本轮静态还原后该入口已可完整解码，旧清单保留为原始字节证据，不再代表当前进度。

已经能看到 `BattleController.OnTick` 的帧计数递增、费用更新、地图更新、玩家/回放输入、环境系统更新等调用；`WangStoneTriggerManager.OnTick` 中存在读取 `fixedFrameCnt` 后进行生成/引爆调度的路径。这比字段名提供了更强证据，但还未恢复完整调用图、分支条件、所有成员偏移和热更新实际覆盖，不能直接宣告时间语义已完整实现。

第一组实现是 `arkengine/fixed.py`：64 位有符号 Q32.32 原始值的加、减、乘和整数转换。针对提取出的四个叶子函数，校验机器码哈希后，仅把对应指令载入 ARM64 CPU 模拟器，执行边界值和固定种子的随机输入，与 Python 输出逐项比较。

| 运算 | 元数据方法 ID | 原生候选地址 | 输入数 | 差异数 |
| --- | --- | --- | --- | --- |
| 加 | 220487 | `0x9510114` | 10,256 | 0 |
| 减 | 220490 | `0x95101ac` | 10,256 | 0 |
| 乘 | 220494 | `0x9510260` | 10,256 | 0 |
| 整数转换 | 220519 | `0x9510e6c` | 10,016 | 0 |

合计 40,784 个输入对照。乘法中的负数低位截断和 64 位溢出按原生指令处理，不使用 Python 浮点近似。报告见 `native-fixed-validation.json`；复现命令为 `python tools/verify_native_fixed.py`，默认每项运算 10,000 个随机输入并补充边界值。

验证依据使用 [Capstone](https://www.capstone-engine.org/lang_python.html) 反汇编和 [Unicorn](https://www.unicorn-engine.org/docs/tutorial.html) 执行 ARM64 指令。此结果证明这些输入上 Python 与选定机器码一致，不证明全部 64 位输入已穷举，也不证明完整游戏一致。浮点转换补充见下节；除法、其他转换、实际战斗调用和热更新仍未验证。

## 本轮代码恢复、时间基准与棋子调度

`tools/native_code_view.py` 只对当前哈希绑定的库提供只读分析视图，原件保持不变。代码段完整八块组的起点为 `0x2490000`，每块 64 KiB；块内 `0xa000..0xe000` 片段经过 XOR `0xad` 和组内重排。目标块到源块的映射为 `[5,0,6,7,4,2,3,1]`，其他已检查片段按原字节读取。最后不完整组中的受保护片段明确拒绝恢复，不外推规则。

利用指向四个公共原生辅助函数的相对调用进行交叉检查，1,832 个具有至少 10 处支持调用的块均符合该排列，支持调用总数 316,080。报告保存在 `native-time-v1/manifest.json`，包含各方法原始区段、转换后的哈希和分析工具哈希。不能用调用一致性检查替代运行时还原证明。

`Torappu.Common.dll` 和 `UnityEngine.CoreModule.dll` 的方法表同时匹配原生明文模块名；`Assembly-CSharp.dll` 的名称从 `0x9c6f804` 经 XOR 恢复，与方法表名指针 `0x9c7f804` 对应的推测位置一致。后者仍保留静态候选限定，尚未实现通用 rodata 还原。最新映射涵盖三个模块的 219,569 个非零方法地址，69 份选定指令清单均完整解码。

时间路径的当前证据：

- `GlobalConsts..cctor` 调用已绑定的 `UnityEngine.Time.get_fixedDeltaTime`（`0x97ab574`），经 `FP.op_Implicit` 存入 `FIXED_DELTA_TIME_FP`。
- `get_deltaPlayTimeFP` 返回 `BattleController` 静态字段偏移 `0x48` 的值；`get_deltaPlayTime` 经 `FP.AsFloat` 转换。同一 `OnTick` 中既有定点时间累加，也有浮点时间累加，不能笼统说所有逻辑都用定点数。
- `DefaultGameMode.Tick` 的基础分支在允许时调用一次传入的 tick 回调；`set_timeScale` 的未暂停基础分支转到 Unity 的时间缩放接口。
- `OnTick` 中可看到帧号递增、费用、角色卡组、对象、地图、动作执行器、输入、环境系统和 late update 等阶段。仍需补齐虚调用模块顺序、分支及额外帧行为。

`FP` 的 float32 转换方法 ID 为 220521，地址 `0x950ffe8`。新增实现 `from_float32_bits`，以整数拆解 IEEE-754 位模式，覆盖截向零、饱和、NaN、无穷及原生代码额外的正无穷分支。13,073 个输入在 ARM64 CPU 模拟器默认 FPCR=0 下与原生 40 字节指令一致；见 `native-float-validation.json`。未测量游戏进程的 FPCR，也未做全输入穷举。

**用户最新精度决定优先：排轴固定采用 30 个逻辑帧/秒、整数帧操作时刻，不要求还原时间步长的浮点小数误差。** 已记录在 `mechanics/timebase.json` 和目标文档。上述转换证据保留，不继续以亚帧精度研究延后战斗机制实现。

`tools/extract_timing_evidence.py` 从原生注册结构读取选定类型的字段偏移，确认棋子管理器的 `_stoneBuildDelay / _tokenStoneExplodeDelay / _projectileStoneExplodeDelay` 分别位于实例偏移 `0x40 / 0x44 / 0x48`。对应代码分别把它们与 `fixedFrameCnt` 相加，保存调度截止帧；`OnTick` 在截止帧不大于当前帧时尝试执行。当前配置值为 4/30/30，因此单位确认为**逻辑帧**，不再只是字段名推测。字段表和代码片段哈希分别保存于 `native-time-v1/field-offsets.json` 和 `stone-timing-evidence.json`。

这些调度时间从方法触发时开始计算，不能直接从玩家点击时开始加 4 或 30 帧。跟子前置延迟、弹道、筛选、失败重试、库存、连线和伤害结算仍需串联；基础程序、配置和实际热更新的版本适配也仍未证明。

## 对建模有直接影响的发现

| 对象 | 实际证据 | 不能据此直接认定的事 |
| --- | --- | --- |
| `Torappu.Battle.BattleController` | 固定帧计数、固定时间、`randomImp`/`randomTrivial`、操作队列、额外帧、`ManualFrameTick`、`FixedUpdate`、`OnTick` 等定义 | 不足以确定逻辑频率、同帧顺序、实际选用哪个随机源 |
| `Torappu.FP` | 存在独立数值类型、运算方法和定点常量定义 | 不足以认定所有路径均使用该类型，更不能猜测乘除舍入和溢出行为 |
| `Torappu.GlobalConsts` | `FIXED_DELTA_TIME_FP`、`HALF_FIXED_DELTA_TIME_FP` 等字段 | 相应静态初始化值不在常量表中；不能把渲染 FPS 当逻辑频率 |
| `WangStoneTriggerManager` | 生成序列、行列候选、连续棋子过滤、激活与引爆方法 | 方法名不揭示同帧顺序和伤害快照时点 |
| 棋子环境配置 | 配置为 4/30/30；原生字段偏移与加当前帧号的指令相互印证单位为逻辑帧 | 不能等同玩家点击到生效的总延迟；完整前置流程和版本适配仍待核对 |
| 技能内跟子选择器 | `input/007-[uc]skills.ab.wang.json` 中 `_alwaysRandomInTheEnd=1`，生成前延迟和间隔字段为 `0.25` | 不能只凭该标记认定“对所有相邻格完全随机”，排序过滤和生成拓扑待查 |
| 两名干员资源 | Unity 资源导出成功，配置包含碰撞组件与技能/替身引用 | 配置里的碰撞组件不等于所有攻击、阻挡都用同一个半径 |
| 热更新入口 | 战斗控制器、棋子管理器等有 `__Hotfix...` 字段 | 只能说明存在入口，不能说明某方法实际上已被替换，或基础包已经足够 |

## 已退休的探索模型

`model-opening-v2.py`、`opening-v2-baseline.json` 保留第二版开局搜索的源代码和结果哈希。更早的 `initial-v1-*` 为初版结果，初版瞬时引爆等假设已被取证发现的问题否定；没有据此生成正式通关轴。

旧模的 0.1 秒步长、碰撞半径、攻击/切换前摇、寻路、事件顺序和随机处理均未与游戏校准。地图机关、后半场敌人和首领没有完整实现。排除支柱交互、只在空库存开望技能等策略限制，也不能充当机制实现。

当前 `model.py` 的严格入口拒绝执行；显式开启探索模式才允许运行，并将 `reproducible_in_game` 和 `complete_clear` 固定为 `false`。这是一项研究边界检查，不是完整引擎。

在保留的最佳配置上运行至 135.4 秒的检查，实际在 135.3 秒第一只未实现石像将生成时停止：59 个已生成、58 个击杀、1 个存活、0 漏怪。结果见 `guarded-exploration.json`，事件见 `guarded-events.jsonl`。不能据此声称开局在实机成立。

## 已执行的验证

执行 `tools/verify_research.py` 可重做原始元数据校验、单字节篡改拒绝、成员关系校验、严格 CLI/API 拒绝和探索模式停止检查。报告为 `validation-report.json`。算术代码对照单独使用 `tools/verify_native_fixed.py` 和 `native-fixed-validation.json`，不与游戏内校准混称。

尚未完成：完整原生调用图及关键语义恢复、热更新适配、精确战斗内核、H9-6 完整模拟、游戏内对照与可复现通关轴。
