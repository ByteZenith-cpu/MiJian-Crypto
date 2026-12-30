**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

## Windows 1.6.2 · 群聊名单同步

两台 Windows 电脑都升级到 1.6.2 并恢复同一身份后，在「我的账号」分别勾选「群聊名单」。先在有最新名单的电脑点「立即同步」，再到另一台同步并确认。发送前核对群成员。

- 默认关闭，独立于个人通讯录和身份备份。仅同步密笺保存的群名单，不读取微信群成员。
- 较新的完整名单优先，同版本成员冲突时停止合并。请用群主最新的 MGC2 更新。
- 继续保留 1.6.1 的隐私保护，不记录或同步聊天正文和草稿。
- 请勿混用 1.6.1 同步，该版本写入时会移除云端群名单。

Optional group roster sync is back. Update all PCs to 1.6.2 before syncing. No chat history or drafts are backed up.

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-Crypto/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/LICENSE)
