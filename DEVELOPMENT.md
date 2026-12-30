# 密笺开发指南

[HTTP API](docs/API.md) · [桌面端接口索引](docs/INTERFACES.md) · [发布指南](PUBLISH.md)

Windows 下在仓库根目录创建并激活 Python 3.12 虚拟环境，执行 `python -m pip install -r requirements.txt`，然后用 `python app.py` 启动。运行 `python checks.py` 检查桌面流程。服务端本地检查使用 `node directory/test.mjs` 和 `node sync/r2/test.mjs`。接口签名变更后用 `python docs/interface_index.py` 更新索引。

这份指南说明当前桌面客户端的代码边界、模块接口和日常改动流程。目标是让后续功能能在明确的所有权边界内演进，避免界面、密码学、网络和本地数据互相穿透。

## 从功能定位代码

从仓库根目录启动 app.py。入口会把 desktop_app 加入搜索路径，模块间沿用顶层导入。App 创建窗口、持有运行状态并保留旧的回调签名。页面函数第一个参数 self 是同一个 App 实例。后台进程通过管道返回结果，Tk 控件由主进程更新。

| 想改什么 | 界面或操作入口 | 规则与实现 |
| --- | --- | --- |
| 首页、导航、语言 | shell_view | ui_widgets、compact_widgets、i18n |
| 托盘、全局快捷键、剪贴板 | desktop_events、shortcut_settings | shortcuts、toolbar、app_platform、tray、mac_native |
| 写信、读信、选人 | message_actions、inputbar、recipient_scan | message_codec、contact_rules、notes |
| 通讯录和上次收件人 | contact_page、contactlist | contact_store、contact_rules |
| 名片、换钥、密钥迁移 | identity_page、transferwindow、qrshare | identity_keys、migration |
| 群成员和群消息 | group_page、groupview、groupcard | group_session、groupmail、roster_protocol |
| 在线公钥目录 | keyshare | directory_client、http_transport |
| 登录和云同步 | account、account_worker | cloud、sync_client、sync_merge、snapshot_codec |
| 离线、应用锁、启动项 | preferences_page | network、applock、hello、startup |
| 版本检查和安装 | update_actions | network、upgrade |
| 账户读写 | core.State | local_storage、mac_store |

## 接口与数据所有权

**保存数据**　State 管理 data、book 和 me。改联系人、群名单或身份时，先复制需要变化的嵌套数据，构造完整候选账户，再调用 State.commit(account)。该方法先准备身份，再通过 local_storage 写临时文件并替换原文件，成功后更新内存引用。写盘失败向调用方抛出异常。提前原地修改的字典无法通过 commit 回滚。旧的 save() 仍用于保存当前状态。

**例子**　给已有联系人加一个本地备注时，可按下面的方式构造新记录。备注要参与同步时，还需要明确同步字段、合并规则和旧版本行为。

```python
book = dict(st.book)
book[name] = dict(book[name], note=note)
st.commit(dict(st.data, book=book))
```

**消息与群聊**　message_codec.seal 返回个人密文。message_codec.read 返回正文和发件人名片，State.decrypt 返回显示名称和正文，顺序不同。group_session.open_message 返回显示名称、正文和可回复的群对象，第三项为空时不提供直接回复。名单更新由 roster_protocol.receive 调用上层提供的确认函数。协议模块不创建窗口。

**同步**　account_worker.worker 在子进程处理账户副本。cloud.sync 普通模式返回账户数据，恢复模式返回加密迁移包。主进程在应用结果前检查锁定状态和本地变更。同步冲突由 sync_merge 处理，快照由 snapshot_codec 封装，HTTP 状态由 sync_client 转换为业务错误。目录和同步共用 http_transport.open_request，禁止跳转。服务端接口见 [HTTP API](docs/API.md)。

**兼容入口**　已有代码可以继续使用 App、core.State、core.seal、groupview.Group、keyshare.request 和 cloud.wrap。新增功能直接导入负责实现的模块。接口索引按定义位置生成，兼容导出的别名不会单独列出。

## 修改功能的步骤

1. 找入口和所有调用方：用 `rg` 搜索函数名、状态字段和相关协议前缀，先确认数据由哪个模块拥有。
2. 写清楚模块契约：输入、返回值、异常、状态副作用、网络访问和数据格式。界面模块负责交互，功能模块负责规则。
3. 在现有边界内做最小变更。只有两个或更多模块确实共享同一规则时才提取公共模块；不要为“分层”而增加代理层或通用框架。
4. 更新对应使用说明和 `DEVELOPMENT.md` 中受影响的接口。涉及导入格式、密文前缀、名片、云同步结构时，补充兼容性说明和旧数据迁移策略。
5. 检查变更差异，确认没有把私钥、正文或验证码写入日志，也没有意外扩大网络访问。运行仓库已有的对应检查/打包流程，并记录未覆盖的平台。

## 当前边界约定

- 网络访问必须经过显式的功能调用，并遵守 `network.blocked`；模块导入时不得联网。
- 不同服务的业务错误由各服务模块解释。`http_transport` 只管传输行为，不认识目录、登录或同步业务。
- 私钥只由本地状态和明确的迁移/同步代码处理。UI 传递最少必要字段；网络同步快照由 `cloud` 加密封装。
- `cloud` 同步联系人、群名单和用户明确启用的身份备份，不新增聊天记录同步。
- 联系人公钥变更需要保持人工核验路径；自动同步或目录查询不能静默覆盖不一致的密钥。
- 网络客户端的超时、响应大小限制、HTTP 状态映射和离线行为属于服务模块的接口契约，调整时要检查对应调用方。
- 更新、存储或名片格式变更前，先明确版本兼容范围；不要复用或悄悄改变已有格式标识。
