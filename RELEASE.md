**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

## Windows 1.6.1 · 隐私更新

- 移除聊天记录开关、查看入口和收发时的正文记录。加密后未发送的草稿也不会进入备份。
- 云端只保留可选的个人通讯录同步和加密身份备份。私钥备份默认关闭，需要单独确认。
- 群聊与名单管理继续在本机使用，群名单不再同步。换电脑后请重新导入群主最新的完整名单。
- 如果在 1.6.0 开启过记录，请升级所有设备。升级不会主动联网删除旧数据。正常同步成功后，新快照不含群聊和聊天记录。也可以在「我的账号」删除整份云端备份并退出所有设备，操作前请另存密钥。

Windows 1.6.1 removes chat history. Optional sync covers personal contacts and encrypted identity backups only. Group lists remain local.

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-Crypto/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/LICENSE)
