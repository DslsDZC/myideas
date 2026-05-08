# `dslsp2p/dht/floodfill.py`

## 文件概述

I2P Floodfill 高冗余 DHT 存储移植。`FloodfillNode`（自愿声明的高冗余节点）、`FloodfillTable`（按 XOR 距离查找的 floodfill 节点注册表，上限 2000 节点）、`FloodfillStorage`（专为 floodfill 优化的 LFU 淘汰大数据量存储）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `FloodfillNode` | 远程 floodfill 节点描述（node_id/address/capacity/active） |
| `FloodfillTable` | Floodfill 节点注册表 |
| `FloodfillTable.find_closest(target_id, count, predicate)` | 查找 XOR 距离最近的活跃 floodfill |
| `FloodfillTable.add_or_update(node)` | 添加或更新节点 |
| `FloodfillTable.remove_expired()` | 清理过期条目 |
| `FloodfillStorage` | 高冗余存储（500K 上限、3 天 TTL、LFU 淘汰） |
| `FloodfillStorage.store(key, value)` | 存储值（满时 `_evict_one()` LFU 淘汰） |
| `FloodfillStorage.retrieve(key)` | 检索值（更新访问计数） |

## 对比 DHTStorage

| 属性 | DHTStorage | FloodfillStorage |
|------|-----------|-----------------|
| 最大条目 | 100,000 | 500,000 |
| 默认 TTL | 1 天 | 3 天 |
| 淘汰策略 | 先进先出 | LFU |

## 对外接口

**被调用**: `KademliaDHT._handle_floodfill_announce`、`KademliaDHT._broadcast_store_to_floodfills()`
