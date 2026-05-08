# `dslsp2p/transport/quic_transport.py`

## 文件概述

QUIC 传输层，系统的核心主信道。使用 aioquic 提供 async/await QUIC 协议支持。`RoutingHeader`（传输层路由元数据）、`QUICTransport`（QUIC 连接管理与消息收发）、自签名证书生成。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `RoutingHeader` | 传输层路由元数据，含 session_id/total_hops/current_hop/fragment_index/path/source_addr。JSON 编码，线格式为 `[4B 长度][JSON]` |
| `RoutingHeader.is_terminal()` | 当前跳 >= total_hops - 1 即为终端跳 |
| `RoutingHeader.pop_relay_path()` | 弹出路径中下一个中继地址 |
| `RoutingHeader.to_forward()` | 跳数 +1 的副本 |
| `QUICTransport.__init__(node_id_hex, delay_manager)` | 创建 server/client QUIC 配置，生成自签名证书 |
| `QUICTransport.listen(host, port, on_message, on_routed)` | 启动 QUIC 服务器 |
| `QUICTransport.send_message(addr, data, timeout, routing)` | 通过 QUIC 流发送数据，可选携带 RoutingHeader |
| `QUICTransport.send_return(session_id, data)` | 沿记录的返回路径发送数据 |
| `QUICTransport._relay_forward(routing, payload)` | 盲转发核心：解析路由 → 获取下一跳 → 注入主动延迟 → 连接下一跳 → 转发 → 等待响应 |
| `QUICTransport._process_stream(reader, writer, peer)` | 服务端流处理：解码 RoutingHeader → 非终端跳转发 / 终端跳调用 on_routed / 直连消息调用 on_message |
| `QUICTransport.close()` | 关闭所有连接 |

## 关键流程

`_process_stream()` 收到数据 → `RoutingHeader.decode()` → `routing.is_terminal()`？→ 是：`self._on_routed(payload)` → 否：`self._relay_forward(routing, payload)` → 无 routing header：`self._on_message(payload)`

`_relay_forward()` → 获取下一跳地址 → 设置 source_addr 为本机 → `to_forward()` 增量 → `self._delay.apply()` 注入时序混淆 → `_connect_to()` 持久连接 → `create_stream()` 发送 → 等待响应并返回

## 对外接口

**调用**: aioquic、cryptography（证书生成）
**被调用**: 几乎所有需要网络通信的模块
