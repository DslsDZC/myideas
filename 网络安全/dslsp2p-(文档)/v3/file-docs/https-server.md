# `dslsp2p/https/server.py`

## 文件概述

HTTPS 请求处理服务端 `HTTPSRequestHandler`，运行在出口（终端跳）节点。接收 HTTPS_TASK → 执行 HTTP 请求（单块或 Range 分片）→ 用源节点公钥加密 → 通过中继链返回。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `handle_message(data, sender_addr)` | 消息分发到对应处理器 |
| `_handle_https_task(payload, sender_addr)` | 执行 HTTPS 请求。分片时异步并发获取所有 Range 并独立返回；不分片时同步获取并返回 |
| `_fetch_all_ranges(url, session_id, pubkey, size, count)` | 并发获取所有 Range 分片 |
| `_fetch_one_range(url, session_id, pubkey, idx, start, end)` | 获取单个 Range，加密，通过 `send_return` 返回 |
| `_execute_http(url, range_start, range_end)` | 执行 HTTP GET（含 Range 头部） |
| `_encrypt_response(data, source_pubkey)` | 用源节点 KYBER 公钥加密响应数据 |
| `_handle_heartbeat` | 返回心跳 |
| `_handle_discovery` | 返回本节点身份 |
| `_handle_timestamp_sync` | 返回时间戳同步 |

## 关键流程

`_handle_https_task()`：解析 payload → 分片？→ 是：创建 asyncio.gather 并发获取所有 Range，各分片独立加密后 `send_return` 返回，同步通道立即关闭（return None）→ 否：执行 HTTP，加密，返回完整 DATA_RETURN

## 对外接口

**调用**: `aiohttp`（HTTP 请求）、`NodeIdentity.encrypt_for()`（加密）、`QUICTransport.send_return()`（返回路径）、`MessageProtocol`、`TimestampValidator`
**被调用**: `P2PNode._on_message()`（收到 HTTPS_TASK 时转发）
