# 密笺 HTTP API

本文对应仓库中的 [公钥目录](../directory/worker.mjs) 和 [R2 同步服务](../sync/r2/worker.mjs)。实际部署可能另有网页验证规则。桌面端见 [Python 接口索引](INTERFACES.md)。

两项服务都支持 `GET /health`，返回 service 和 version。其余操作使用 POST，发送 `Content-Type: application/json`，请求体均包含字符串 email。下表只列额外字段。失败时读取 HTTP 状态和 JSON 中的 error。网关错误可能没有 JSON 正文。

## 公钥目录 · https://api.mijian.fun

| 路径 | 额外字段 | 成功响应 |
|---|---|---|
| /v2/lookup | 无 | email、pub、expiry，查无记录返回 404 |
| /v2/request | action、pub | sent 为 true |
| /v2/confirm | 相同的 action、pub 和八位字符串 code | action、expiry |

发布或续期用 `publish`，pub 填原始公钥的 Base64 编码。撤回用 `revoke`，pub 填空字符串。验证码绑定协议版本、邮箱、操作和公钥。expiry 为 Unix 秒，发布、续期和换钥从验证确认起统一有效 180 天（15,552,000 秒），撤回返回 0。查询结果需要核对邮箱、公钥格式和有效期。公钥有变化时请先与本人核对。

完整邮箱精确查询。无自选期限。既有 30 天记录保留原 expiry。v1 仍可撤回、查询剩余不超过 31 天的记录。v1 发布、续期和查询超过校验上限的记录返回 HTTP 409，error 为 upgrade。旧客户端可能只显示通用错误。验证码 600 秒有效，版本间不可复用。

网页 GET /v2/web 获取 version、sitekey、management。POST /v2/web 查询，POST /v2/web/request 与 /v2/web/confirm 管理。每次 POST 另传独立 Turnstile token，来源 https://mijian.fun，action 分别为 lookup 和 manage_key。旧网页同路径 v1 遵循旧版限制。

## 云同步 · https://sync.mijian.fun

| 路径 | 额外字段 | 成功响应 |
|---|---|---|
| /request | 无 | sent 为 true，至少间隔 60 秒再申请 |
| /login | 八位字符串 code | token、limit |
| /get | schema 为数字 3，可传上次的 etag | etag、size、limit，版本不同且有备份时附 blob。托管备份返回 backupKey，旧备份返回 legacy 为 true |
| /put | schema 为数字 3、etag、blob、backupKey | etag、size、limit |
| /others | 无 | ok 为 true，注销其他会话 |
| /logout | 无 | ok 为 true，注销当前会话 |
| /delete | 无 | ok 为 true，删除备份并注销全部会话 |

从 /get 到 /delete 的五项操作都要带 `Authorization: Bearer <token>`。令牌与邮箱绑定，有效期 30 天。size 和 limit 以字节计。首次写入传空字符串 etag，之后传读取时得到的值。遇到 409 重新读取并合并，避免覆盖其他设备的修改。空 etag 表示没有备份，非空且没有 blob 表示版本未变。

blob 使用 [cloud.wrap](../desktop_app/cloud.py) 生成的 `MJS1.` 加密快照。只同步选中的通讯录、群名单和加密身份备份。服务端用独立的 SYNC_WRAP_KEY 加密 backupKey，与快照一起写入 R2。升级前的旧快照没有托管密钥。旧协议仅能访问未升级的备份。不要提交聊天正文或未加密私钥。401 需重新登录，403 需检查验证码或网关，413 表示请求过大，426 需要升级协议，429 表示限流。
