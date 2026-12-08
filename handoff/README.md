# 弧光主图攻关接续包

[下载 arkskill-handoff.zip](arkskill-handoff.zip?raw=1)。解压后在含 `AGENTS.md` 的目录打开 Codex，从 `docs/跨机接续.md` 接着做。普通模拟使用 Python 3.14 标准库，可离线运行。

此包取自 2026 年 12 月 8 日的实际工作区。保留根目录协议和原稿、三个项目 Skill 的完整正文和引用文件、术师手札、项目机制文档、当前引擎和工具源码，以及弧光攻关日志、滚动样本和 165 份压缩回放。包内 `SHA256SUMS.txt` 可核对每个文件。

```powershell
py -3.14 -m tools.run_caster_model --request runs/2026-12-08-arclight-825/162-hullandcars825-request.json --output replay.json
py -3.14 -m tools.diagnose_replay --replay replay.json --format markdown
```

第 162 轴的复现结果为 825 分词条、F6515 败局、27 杀。固定战斗种子 17、地图种子 51，完整回放与归档逐字段一致。

压缩包共 30,975,993 字节。SHA-256 为 `98fb6afd71d906aacb376e53fbe838814d86ce0e3f6596e29859477716cf9381`。
