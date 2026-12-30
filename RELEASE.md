**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

## Windows 1.6.3 · 模块重构与接口文档

- 公钥目录与云同步共用禁止 HTTP 跳转的规则，各自处理服务错误。
- 统一账户、二维码和群聊界面的中英文文字选择。
- 公开 [开发指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.3/DEVELOPMENT.md)、[HTTP API](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.3/docs/API.md) 和 [桌面接口索引](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.3/docs/INTERFACES.md)。

This maintenance release shares language and redirect handling across modules and documents the desktop and HTTP interfaces. Existing keys and message formats remain compatible.

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-Crypto/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/LICENSE)
