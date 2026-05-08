# `dslsp2p/node.py`

## 文件概述

核心编排器 `P2PNode`，组装所有模块（DHT、传输、中继、HTTPS 处理器、信誉系统、拥塞控制、覆盖流量等），提供 `start()` / `stop()` 生命周期管理。同时包含 `TransportRelayNode` 适配器。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `P2PNode.__init__(config_path)` | 加载配置，生成 `NodeIdentity`，构造所有子模块并组装 |
| `P2PNode.start()` | 启动 QUIC 传输、DHT 维护循环、bootstrap、覆盖流量（如启用） |
| `P2PNode.stop()` | 停止覆盖流量、DHT 节点、关闭传输 |
| `P2PNode._on_message(data, sender_addr)` | 处理消息：速率限制 → 按 MessageType 分发（ERROR/DATA_RETURN/HTTPS_TASK/HEARTBEAT/DISCOVERY）→ DHT RPC |
| `P2PNode._on_routed_message(payload, peer, routing)` | 终端跳中继消息处理：委托给 `_on_message` |
| `TransportRelayNode` | 从 `Contact` 到 `RelayNode` 的适配器 |

## 关键流程

1. 启动：加载配置 → 生成身份 → 构造子模块 → 启动传输（注册 on_message 和 on_routed 回调）→ 启动 DHT → bootstrap → 填充中继表
2. 消息处理：速率限制双重检查（对端 + session）→ 消息类型路由 → ERROR/DATA_RETURN 转客户端 / HTTPS_TASK 转服务端 / 其他转 DHT

## 对外接口

**调用**: 所有子模块（ConfigParser, NodeIdentity, RoutingTable, KademliaDHT, QUICTransport, RelayTable, BlindSender, BlindReceiver, DelayManager, CoverTrafficGenerator, HTTPSRequestHandler, HTTPSClientProcessor, NodeDiscovery, PerformanceMonitor, LocalReputation, CongestionTracker, RateLimiter, DHTNode, FloodfillTable, FloodfillStorage）
**被调用**: `main.py`
