# `dslsp2p/dht/kademlia.py`

## 文件概述

Kademlia DHT 协议实现。定义 RPC 命令（PING/STORE/FIND_NODE/FIND_VALUE/STORE_ADDRESS/GET_ADDRESS/RELAY/FLOODFILL_ANNOUNCE/FLOODFILL_STORE），提供 alpha=3 并行迭代查找、RPC 消息构建/解析、广播存储（含 floodfill 高冗余推送）。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `build_rpc_message(command, payload)` | 构建 `[4B 命令][4B 长度][JSON 体]` RPC 消息 |
| `parse_rpc_message(data)` | 解析 RPC 消息 |
| `ping(contact, transport)` | PING RPC |
| `store(contact, key, value, transport)` | STORE RPC |
| `find_node(contact, target_id, transport)` | FIND_NODE RPC |
| `find_value(contact, key, transport)` | FIND_VALUE RPC |
| `iterative_find_node(target_id, transport)` | α=3 并行迭代查找 |
| `iterative_find_value(key, transport)` | 迭代查找值 |
| `broadcast_store(key, value, transport)` | 广播存储到 K 个最近节点 + floodfill 节点 |
| `handle_rpc(data, sender_addr, response_callback)` | 分发 RPC 到对应处理器 |
| `send_floodfill_announce(transport, is_floodfill, capacity)` | 广播 floodfill 状态声明 |

## RPC 处理器

| 处理器 | 处理命令 |
|---------|---------|
| `_handle_ping` | PING |
| `_handle_store` | STORE（验证签名后存储） |
| `_handle_find_node` | FIND_NODE（返回最近节点） |
| `_handle_find_value` | FIND_VALUE（找到返回值，否则返回最近节点） |
| `_handle_store_address` | STORE_ADDRESS |
| `_handle_get_address` | GET_ADDRESS |
| `_handle_floodfill_announce` | FF_ANNOUNCE（更新 floodfill 表） |
| `_handle_floodfill_store` | FF_STORE（floodfill 节点存储） |

## 关键流程

`iterative_find_node()`：从路由表取 α 个最近节点 → 并行 send_find_node → 收集响应中更近的节点 → 重复直到无法更近 → 返回路由表中最近节点

## 对外接口

**调用**: `RoutingTable`、`DHTStorage`、`NodeIdentity`、`FloodfillTable`(可选)
**被调用**: `DHTNode`、`NodeDiscovery`、`HTTPSClientProcessor`
