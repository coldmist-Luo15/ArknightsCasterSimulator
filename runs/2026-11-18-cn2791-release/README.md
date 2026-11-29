# 国服 Android 2.7.91 的脚本与热更新来源

## 客户端和公开配置

从完整 [官方 APK](../2026-11-18-core-cn2791/client.apk) 读取 Android 二进制清单根节点，包名为 com.hypergryph.arknights，versionName 为 2.7.91，versionCode 为 210。[解析字段](apk/manifest-fields.json)和[原始清单](apk/AndroidManifest.xml)已归档。另对 APK 内 Android AB 目录之外的全部文件、包内热更清单和两个基础索引共 1,364 项逐项读取，验证 ZIP CRC 并记录大小和 SHA-256。[逐文件索引](apk/entry-index.json)

包内基础目录版本为 26-10-20-02-58-35-26979014，manifestVersion 为 V079。官网当次返回的 Android 热更目录版本为 26-11-13-06-37-23-89286612，manifestVersion 同为 V079。两个目录应分别查阅。[基础资源目录](apk/assets/AB/Android/hot_update_list.json) · [热更资源目录](../2026-11-18-core-cn2791/hot_update_list.json)

归档了官网 network_config 原文、解出的 content、该配置明确指向的 Android/version 和 remote_config。公开配置中的 hv 指向版本，hu 指向资源 CDN，rc 指向远程开关。当次 rc 给出七个设置，含下载、日志、滚动公告与战斗摄像机分辨率参数。上述配置没有提供另一个独立战斗逻辑补丁目录；其余认证、游戏服务和网页入口不用于此次静态资料读取。外层 sign 保留在原文，未验证签名。network_config 的 funcVer V070 与 Lua 内的兼容号 V079 来自不同对象。[原始网络响应与哈希](network/sources.json) · [网络配置原文](network/network_config.json) · [远程配置](network/remote_config.json)

## 官方脚本包

使用现有 UnityPy 和仓库现有 LZ4AK 解码器静态读取 94 个基础匿名包、152 个热更匿名包的逻辑容器名。两份清单分别找到一个逻辑名为 init/gamedata/[uc]lua.ab 的包。基础包是 APK 内的 assets/AB/Android/anon/9da5fe1703aecc8e37cff7bd6d9568d5.bin；热更包是 [anon_29783e6c311da03533d56788397b6774.dat](../2026-11-18-core-cn2791/hot-update/anon_29783e6c311da03533d56788397b6774.dat)。热更包的 ZIP 成员名、目录长度、容器大小与官方清单相符，解压时通过 ZIP CRC。逐个 TextAsset 读取逻辑名、对象 ID 及完整 m_Script 字段哈希。[基础匿名包索引](base-anon-index.json) · [热更匿名包索引](hot-anon-index.json) · [热更脚本逐条映射](official-lua-bridge.json)

基础包 391 条，热更包 411 条。391 个共享路径中有 389 个序列化脚本字段字节相同，另两个变化的是 hotfixes/definedfix.lua 和 feature/operation/openserverv3/openserverv3maindlg.lua；还新增 20 个路径。比较对象是同一路径的实际载荷，未使用文件名变化推断规则改变。[逐项差异](lua-update-delta.json)

## 可读代码和适用边界

社区 ArknightsGameResource 固定提交 18e73996a5a16f78a0af7773a2d2a0f4991ac6ba 的 version 文件与官方热更版本字符串相同。其完整 Git 树声明未截断。已归档 gamedata/[uc]lua 下全部 639 个文件，逐个通过该提交 Git blob SHA-1、file_dict 中的 MD5，并记录本地 SHA-256。全部 411 个官方路径都能对应社区明文；其余 228 条只出现在社区导出，已分列。官方字段和社区文本是两种编码，本次未独立验证解码后的逐字节等同，也未检查游戏运行时启用状态。[社区清单](community/lua-manifest.json) · [官方路径和社区多出项](module-scope.json)

社区可读入口 entry.lua 先比较 Lua 与 C# 的 CUR_FUNC_VER，兼容后经初始化读取 DefinedFix，并交给 HotfixProcesser 加载。其中列出的 22 个修复模块在官方热更容器中都能按路径找到。例：EnemyHotfixer 有 HOTFIX_ENABLE 条件，其 Spawn 处理涉及出生地块的 mapLayer；MapHotfixer 涉及空缓存情况下的地图地块列表。对出生、地图、动作推演可据此复查具体入口。模块列入清单、运行时执行、影响特定关卡这三步仍须分别取证。[加载入口](community/gamedata/%5Buc%5Dlua/entry.lua) · [22 个模块](community/gamedata/%5Buc%5Dlua/hotfixes/definedfix.lua) · [启用条件](community/gamedata/%5Buc%5Dlua/hotfixes/enemyhotfixer.lua)

本记录覆盖本次读取的国服 Android 官方配置、已归档客户端和该版本匿名热更文件。独立的服务器实现、开发者工程及全套人类可读原始源码没有在这些来源中得到验证。
