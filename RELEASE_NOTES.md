## PyHIDS 1.3.1

- 修复 Windows 控制台重定向时中文或符号导致程序退出的问题。
- 新增 Windows x64 桌面包，首次安装默认监测 Windows hosts 文件。已有配置保持不变。
- 仪表盘支持按摘要搜索和导出当前页 JSON，改进分页与日志展示。
- 优化 SSH 与提权事件的时间窗口检测。在两个平台上启动打包后的应用并验证文件变更是否出现在本地 API 中。

## 下载与启动

| 平台 | 安装包 | 使用方法 |
| --- | --- | --- |
| Windows x64 | [PyHIDS-Windows.zip](https://github.com/MattTride/PyHIDS/releases/download/v1.3.1/PyHIDS-Windows.zip) | 完整解压，保留 `_internal`，运行 `PyHIDS.exe`。按 Ctrl+C 停止 |
| macOS Apple Silicon | [PyHIDS-macOS.zip](https://github.com/MattTride/PyHIDS/releases/download/v1.3.1/PyHIDS-macOS.zip) | 解压后打开 `PyHIDS.app` |

首次启动自动建立基线并打开本地仪表盘，无需安装 Python。两个 ZIP 都附有同名的 `.sha256` 文件。应用未使用开发者证书签名，macOS 版本未经 Apple 公证。

## English

PyHIDS now ships for Windows x64 and Apple Silicon Macs. This release adds dashboard search and JSON export, improves pagination and accelerates detection on large logs. Extract the full ZIP before launching. On Windows, keep the console open and press Ctrl+C to stop. The archives include Python and have SHA-256 checksums. They have no publisher signature or Apple notarization.
