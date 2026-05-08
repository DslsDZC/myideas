# `dslsp2p/dht/routing_table.py`

## 文件概述

Kademlia 路由表实现。`Contact`（节点联系信息）、`KBucket`（k-桶，最多 k=20 个活跃联系人 + 替换缓存）、`RoutingTable`（160 个桶覆盖 160 位地址空间）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `Contact` | 节点联系信息（node_id、公钥、地址、最后可见、失败计数、信誉分、encrypted_address、family 信息） |
| `KBucket(min_key, max_key, k)` | Kademlia k-桶，维护活跃联系人和替换缓存 |
| `KBucket.add_contact(contact)` | 添加或更新联系人（桶满时放入替换缓存） |
| `KBucket.split(local_node_id)` | 当桶范围覆盖本节点 ID 时分裂 |
| `RoutingTable.local_node_id` | 本节点 ID |
| `RoutingTable.add_contact(contact)` | 添加联系人，必要时分裂桶 |
| `RoutingTable.find_close_nodes(target, count)` | 按 XOR 距离查找最近的 N 个联系人 |
| `RoutingTable.find_close_nodes_family_diverse(target, count)` | Sybil 防御版：同一 family 最多选一个 |
| `RoutingTable.all_contacts()` | 返回所有联系人 |

## 关键流程

`add_contact()`：找桶 → 已存在则更新 → 桶未满则添加 → 桶满且覆盖本地 ID 则分裂 → 仍满则放入替换缓存

## 对外接口

**被调用**: `KademliaDHT`、`DHTNode`、`P2PNode`、`NodeDiscovery`
