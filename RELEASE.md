**Windows 10 / 11 · 64 位 · 公开测试版**

第一次使用请在下方 **Assets** 点 **MiJian-Setup.exe**。双击安装向导里的「安装并打开」，可选创建桌面快捷方式。已有运行中的版本请先从托盘退出。无需安装 Python 或 Git。

| 文件 | 用途 |
| --- | --- |
| **MiJian-Setup.exe** | 推荐下载，含桌面入口和卸载程序 |
| MiJian.exe | 免安装主程序，与安装包使用同一版本 |
| MiJian-Reader.html | 用浏览器离线阅读给自己的 MJN1. 备忘录 |
| SHA256SUMS.txt | 两个 EXE 和离线阅读页的校验值 |
| version.json、version.sig | 在线更新清单与 Ed25519 签名 |

## Windows 1.6.9 · 邮箱登录恢复备份与首次使用提示

安装向导和便携版首次启动会提示阅读[用户协议](https://mijian.fun/terms/)、[隐私政策](https://mijian.fun/privacy/)和[法律文件](https://mijian.fun/legal/)。安装时已展示的提示不会在首次启动时重复出现。之后可在「设置与更新」中查看。

已安装早期 1.6.9 的用户可重新下载本页的安装包或便携版。版本号相同，自动更新不会重复安装。

新电脑用同一邮箱验证码登录即可访问已升级的云端备份。已备份私钥的用户可点「恢复云端身份」，核对安全码后确认。未备份私钥时，请先从原电脑导入密钥。

**已登录的旧用户**请保留登录状态，升级后在原电脑打开「我的账号」，点「立即同步」并确认升级。退出登录会清除本机保存的旧恢复码。如果原电脑没有旧码，请在读到旧备份提示后点「导入旧码」。升级完成后，其他同步设备也需使用 1.6.9 或更高版本。

云端服务可以解密备份。能登录该邮箱的人也能恢复已备份的私钥。私钥备份仍需单独授权，同步默认关闭。

## Windows 1.6.8 · 拖动并记住窗口位置

按住左侧图标、「密笺」或栏内空白处拖动，松手后自动保存位置。私聊和群聊共用写信栏的位置，读信栏单独记忆。右键点击图标或「密笺」，选择「恢复自动定位」即可取消固定。

修复了点击「回复」后写信栏向右漂移的问题。未固定写信栏时，回复会沿用读信栏的位置。

## Windows 1.6.7 · 私信回复

私信读完点「回复 姓名」即可写信。收到陌生名片时，点「添加联系人并回复」，填写备注后选择「保存并回复」。已有草稿会保留，切换收件人前会请你确认。

## Windows 1.6.6 · 给自己读信

在收发首页点「应用锁」即可设置密码或 Windows Hello。「给自己」新增读信页，可直接粘贴密文，解密后按设置中的读信时间隐藏。写信加密后也可以直接试读。

## Windows 1.6.5 · 长信与群聊

- 首页点「写信」可搜索个人或群聊。切换应用复制资料时，草稿留在写信栏，按 Ctrl + Enter 加密，直接回车换行。复制成功后密文显示 10 秒，复制失败时保留窗口。离开电脑前请关闭明文窗口或上锁。
- 「设置与更新」可调整读信时间、字号及密文长度。默认 60 秒，也可手动关闭。Alt + E 开关全局加密栏，快捷键可以自定义。
- 「通讯录 → 群聊」管理名单，选群后发给全群。换钥更新包含旧安全码与新名片的对应关系，建议全群先升级到 1.6.5。此前版本无法导入这种更新，也可能无法读取超过 1,200 字节的正文。
- 邮箱登录不会自动发布公钥。打开「我的账号」或「我的名片」中的「分享和查找公钥」，可发布、续期、撤回或按邮箱查询。也可访问 [在线公钥目录](https://mijian.fun/key/)。

## Windows 1.6.4 · 桌面端模块拆分

- 拆分消息收发、联系人、群聊、账户同步和更新模块。
- 统一账户保存流程，写入成功后再切换密钥和通讯录。
- 更新 [开发指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.4/DEVELOPMENT.md)、[HTTP API](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.4/docs/API.md) 和 [桌面接口索引](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/v1.6.4/docs/INTERFACES.md)。

This release separates desktop features and centralizes account writes. Existing keys and message formats remain compatible.

**升级会保留身份和通讯录。** 已有联系人时默认在托盘运行，点密笺图标打开管理页。旧版用户也可在「设置与更新」检查更新。

框选识别可能出错，发送前请检查微信窗口和姓名。尚未完成真实微信场景验收或独立安全审计，请使用非敏感例句测试。安装程序未使用 Windows Authenticode 发布者证书，密笺的更新签名用于验证更新包。

[完整使用指南](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/GUIDE.md) · [反馈问题](https://github.com/ByteZenith-cpu/MiJian-Crypto/issues) · [MIT 许可证](https://github.com/ByteZenith-cpu/MiJian-Crypto/blob/main/LICENSE)
