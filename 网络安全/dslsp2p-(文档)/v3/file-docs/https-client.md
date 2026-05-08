# `dslsp2p/https/client.py`

## 文件概述

HTTPS 请求客户端 `HTTPSClientProcessor`，通过匿名中继网络发送 HTTPS 请求。源节点发送 URL + 分片配置到出口节点，出口节点用 HTTP Range 分片获取数据并独立加密返回。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `fetch(url, total_hops)` | 通过中继网络抓取 URL。选择中继路径 → 探测 URL 大小 → 决定分片 → 创建 session → 构建 HTTPS_TASK 消息 → 通过中继链发送 |
| `_probe_url(url)` | 使用 HTTP HEAD 探测 Content-Length 和 Range 支持 |
| `_handle_response(data)` | 解码单块 DATA_RETURN（非分片路径） |
| `handle_data_return(msg_type, payload)` | 处理异步 DATA_RETURN，添加到 session 重组 |
| `handle_error(payload)` | 处理错误消息 |

## 关键流程

`fetch()`：选择中继路径（total_hops-1 个）→ HEAD 探测 → 计算分片数（>64KB 触发分片）→ 创建 session → 通过 QUICTransport.send_message 发送经过中继链的 HTTPS_TASK → 分片时异步等待重组，不分片时同步解码响应

## 对外接口

**调用**: `KademliaDHT`、`RelayTable.select_path()`、`BlindSender`、`QUICTransport`、`MessageProtocol`、`HTTPSRequestSession`
**被调用**: `P2PNode`（`node.client.fetch(url)`）
