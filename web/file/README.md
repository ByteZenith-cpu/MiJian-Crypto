# 文件解密网页

在本目录运行 `npm ci` 和 `npm run build`。将 index.html、file.js、file.css 和 licenses.txt 放入网站的 /file/ 目录。页面使用网站根目录下的 policy.js、policy.css、icon.png 和 favicon.ico。

MJF1 使用大端序。固定头为 5 字节 MJF1.、1 字节模式 S 或 P、8 字节正文长度、8 字节随机 nonce 前缀、2 字节原文件名 UTF-8 长度。S 模式附 16 字节盐，PBKDF2-HMAC-SHA256 600000 轮。P 模式附 32 字节 X25519 封装值及 48 字节 HPKE 密文。HPKE 基础模式使用 X25519、HKDF-SHA256、AES-256-GCM，info 为 MiJian/MJF1/file-key。

记录 0 为文件名，后续记录为最多 1 MiB 的数据块。每条记录使用 AES-256-GCM，nonce 为前缀加 4 字节记录序号，附加认证数据为完整头部加同一序号，标签为 16 字节。文件大小必须与声明的长度精确一致。
