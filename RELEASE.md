**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

**Windows 1.5.4 · 离线群聊与成员换钥**

- 3–5 人或 3–10 人共享一条加密消息。群名片独立保存在群聊通讯录。
- 群主每次发布完整名单，支持跨版本更新。回复旧群信时使用本机已确认的新名单。
- 成员可私发换钥申请，群主核对后再向全群发布完整名单。
- 全员需使用支持群聊的 Windows 版。离线名单不会随微信退群自动同步。群聊功能尚未经过独立安全审计。
- Windows group messaging for 3–10 people. Owners share full roster updates. Members can request key changes. Verify recipients before sending.

[群聊图文说明](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.5.4/docs/GROUP-154.md) · [密笺官网](https://mijian.fun/)

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-Crypto/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/LICENSE)
