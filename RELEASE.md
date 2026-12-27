**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

**1.4.2 手动框选收件人**

- 按 **Alt + W** 框选一行姓名或完整邮箱。密笺只对本次选区做本地 OCR。唯一匹配后打开写信栏，地址重复或未能匹配时请手选。
- 如果 Alt + W 已被占用，启动时会尝试 **Alt + Shift + W**。首页会显示实际快捷键，也可用小栏「••• → 框选姓名或邮箱写信」。
- 默认写信键改为 **Ctrl + Alt + V**，保留自定义组合。直接写信会预选上次联系人。写到一半也可框选换人，取消会保留草稿。
- 移除固定微信姓名区域、自动标题识别与自动填入。请确认收件人，按 **Ctrl + Enter** 加密复制，回到聊天软件按 **Ctrl + V** 粘贴并自行发送。
- 双方先互换名片。安全码核对可选，建议当面或通话比对。收到消息后，复制完整密文并按 **Ctrl + Alt + C** 读信。

[密笺官网](https://mijian.fun/)

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-for-Win/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-for-Win/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-for-Win/blob/main/LICENSE)
