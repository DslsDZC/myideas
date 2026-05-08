# `dslsp2p/transport/sender.py`

## 文件概述

盲发送器 `BlindSender`，通过中继路径发送分片数据。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `send_fragment(packet)` | 发送单个盲数据包（通过 `next_hop_hint` 地址） |
| `send_to_target(session_id, payload, target_relays, fragment_index, total_fragments)` | 通过指定中继节点列表发送数据，构造 `BlindPacket` 并设置 `next_hop_hint` 为首个中继 |

## 对外接口

**调用**: `PacketBuilder`、`QUICTransport`
**被调用**: `HTTPSClientProcessor`
