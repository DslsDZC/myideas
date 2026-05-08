# `dslsp2p/transport/packet.py`

## 文件概述

盲数据包定义。`BlindPacket`（中继数据包）、`PacketBuilder`（序列化/反序列化）、`RoutingInfo`（从 QUIC CID 或 TCP 时间戳提取的路由信息）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `BlindPacket` | 盲中继数据包（relay_id/payload/hops/fragment/session/next_hop_hint/checksum） |
| `PacketBuilder.build(session_id, payload, ...)` | 构建 BlindPacket |
| `PacketBuilder.to_bytes(packet)` | 序列化：结构化头部 + payload + next_hop_hint |
| `PacketBuilder.from_bytes(data)` | 反序列化 |
| `RoutingInfo` | 路由信息（session_id/total_hops/current_hop/fragment），从 QUIC CID 或 TCP 时间戳提取 |
| `RoutingInfo.is_terminal()` | 终端跳判断 |
| `RoutingInfo.increment_hop()` | 跳数增量副本 |

## 对外接口

**被调用**: `BlindSender`、`BlindReceiver`、`BlindForwarder`
