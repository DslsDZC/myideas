# DslsP2P 文档索引

## 根模块

| 文件 | 文档 | 一句话描述 |
|------|------|-----------|
| `dslsp2p/__init__.py` | — | 包标记文件 |
| `dslsp2p/main.py` | [文件文档](file-docs/main.md) | CLI 入口，命令行参数解析与节点启动 |
| `dslsp2p/node.py` | [文件文档](file-docs/node.md) | P2PNode 编排器，组装所有模块 |
| `dslsp2p/discovery.py` | [文件文档](file-docs/discovery.md) | 节点发现，bootstrap 与邻居扩展 |
| `dslsp2p/performance.py` | [文件文档](file-docs/performance.md) | 性能监控，延迟/成功率/错误采集 |
| `dslsp2p/reputation.py` | [文件文档](file-docs/reputation.md) | i2pd 信誉系统移植，PeerProfile + LocalReputation |

## 配置模块 (config/)

| 文件 | 文档 | 一句话描述 |
|------|------|-----------|
| `dslsp2p/config/__init__.py` | — | 包标记文件 |
| `dslsp2p/config/config_parser.py` | [文件文档](file-docs/config_parser.md) | .dpdsls 配置解析，环境变量展开与类型推断 |

## DHT 模块 (dht/)

| 文件 | 文档 | 一句话描述 |
|------|------|-----------|
| `dslsp2p/dht/__init__.py` | — | 包标记文件 |
| `dslsp2p/dht/node_id.py` | [文件文档](file-docs/dht-node_id.md) | 后量子身份：NodeID + NodeIdentity (Dilithium + KYBER) |
| `dslsp2p/dht/routing_table.py` | [文件文档](file-docs/dht-routing_table.md) | Kademlia 路由表：KBucket + RoutingTable + Contact |
| `dslsp2p/dht/storage.py` | [文件文档](file-docs/dht-storage.md) | DHT 值存储，加密地址，信誉与黑名单 |
| `dslsp2p/dht/kademlia.py` | [文件文档](file-docs/dht-kademlia.md) | Kademlia 协议实现，迭代查找，RPC 处理 |
| `dslsp2p/dht/node.py` | [文件文档](file-docs/dht-node.md) | DHT 节点：维护循环（心跳/刷新/清理/复制/floodfill） |
| `dslsp2p/dht/family.py` | [文件文档](file-docs/dht-family.md) | I2P Router Family Sybil 防御 |
| `dslsp2p/dht/floodfill.py` | [文件文档](file-docs/dht-floodfill.md) | Floodfill 高冗余存储：FloodfillTable + FloodfillStorage |

## HTTPS 通信模块 (https/)

| 文件 | 文档 | 一句话描述 |
|------|------|-----------|
| `dslsp2p/https/__init__.py` | — | 包标记文件 |
| `dslsp2p/https/client.py` | [文件文档](file-docs/https-client.md) | HTTPS 请求客户端，通过中继网络抓取 URL |
| `dslsp2p/https/server.py` | [文件文档](file-docs/https-server.md) | HTTPS 请求服务端，出口节点执行 HTTP + 加密返回 |
| `dslsp2p/https/message_protocol.py` | [文件文档](file-docs/https-message_protocol.md) | 控制消息协议：类型+长度+JSON 编码 |
| `dslsp2p/https/session.py` | [文件文档](file-docs/https-session.md) | 会话管理：分片接收、校验、重组 |
| `dslsp2p/https/types/enums.py` | [文件文档](file-docs/https-types.md) | 枚举定义（MessageType/NodeType/FragmentPriority/RequestType） |
| `dslsp2p/https/types/dataclasses.py` | [文件文档](file-docs/https-types.md) | 数据结构（NodeInfo/HTTPSRequest/TaskAssignment/FragmentData等） |
| `dslsp2p/https/types/__init__.py` | — | 包标记文件 |
| `dslsp2p/https/encoder/__init__.py` | — | 包标记文件 |
| `dslsp2p/https/encoder/compact32_encoder.py` | [文件文档](file-docs/https-encoder-compact32.md) | Compact32 位字段编码/解码（嵌入路由信息到 32 位） |
| `dslsp2p/https/encoder/tcp_timestamp_builder.py` | [文件文档](file-docs/https-encoder-tcp_timestamp.md) | TCP 时间戳选项构建/解析 |
| `dslsp2p/https/encoder/timestamp_validator.py` | [文件文档](file-docs/https-encoder-timestamp_validator.md) | 时间戳验证：版本/跳数/时间窗口/防重放 |
| `dslsp2p/https/encoder/network_params.py` | [文件文档](file-docs/https-encoder-network_params.md) | 网络参数管理（跳数/分片/超时） |

## 传输模块 (transport/)

| 文件 | 文档 | 一句话描述 |
|------|------|-----------|
| `dslsp2p/transport/__init__.py` | — | 导出所有传输类 |
| `dslsp2p/transport/quic_transport.py` | [文件文档](file-docs/transport-quic.md) | QUIC 传输层：主信道 + 盲转发 + RoutingHeader |
| `dslsp2p/transport/packet.py` | [文件文档](file-docs/transport-packet.md) | BlindPacket 定义与序列化 |
| `dslsp2p/transport/relay.py` | [文件文档](file-docs/transport-relay.md) | 中继表 + 加权路径选择 + LatencyTracker |
| `dslsp2p/transport/sender.py` | [文件文档](file-docs/transport-sender.md) | 盲发送器，通过中继路径发送分片 |
| `dslsp2p/transport/receiver.py` | [文件文档](file-docs/transport-receiver.md) | 盲接收器，分片收集与重组 |
| `dslsp2p/transport/rate_limiter.py` | [文件文档](file-docs/transport-rate_limiter.md) | 令牌桶双维度限流器 |
| `dslsp2p/transport/congestion.py` | [文件文档](file-docs/transport-congestion.md) | 拥塞管理与状态跟踪 |
| `dslsp2p/transport/bandwidth.py` | [文件文档](file-docs/transport-bandwidth.md) | I2P 带宽等级枚举与权重系数 |
| `dslsp2p/transport/delay.py` | [文件文档](file-docs/transport-delay.md) | 主动随机延迟，混淆时序关联 |
| `dslsp2p/transport/cover.py` | [文件文档](file-docs/transport-cover.md) | 覆盖流量生成，掩码流量模式 |
