# `dslsp2p/https/message_protocol.py`

## 文件概述

控制平面消息编码/解码。线格式为 `[4B MessageType][4B 载荷长度][JSON 体]`。

## 核心类/方法

| 静态方法 | 用途 |
|---------|------|
| `encode(msg_type, payload)` | 编码消息 |
| `decode(data)` | 解码消息，返回 `(MessageType, dict)` |
| `build_discovery(node_id, public_key, port)` | 构建 DISCOVERY 消息 |
| `build_https_task(session_id, url, fragment_index, ...)` | 构建 HTTPS_TASK 消息（含分片和密钥参数） |
| `build_data_return(session_id, fragment_index, data_hex, checksum, ...)` | 构建 DATA_RETURN 消息 |
| `build_heartbeat(node_id)` | 构建 HEARTBEAT |
| `build_error(session_id, code, message)` | 构建 ERROR 消息 |

## 对外接口

**被调用**: 所有需要发送控制消息的模块（`NodeDiscovery`、`HTTPSClientProcessor`、`HTTPSRequestHandler`）
