# `dslsp2p/discovery.py`

## 文件概述

节点发现模块 `NodeDiscovery`，负责通过 bootstrap 节点接入网络、主动发现更多对等节点、向已知节点广播发现消息。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `bootstrap(bootstrap_addrs)` | 连接 bootstrap 节点，交换身份信息，填充路由表，然后执行迭代查找扩展邻居 |
| `discover_peers(target_count)` | 以随机目标 ID 执行迭代查找，收集未知节点 |
| `send_discovery_broadcast(port)` | 向所有已知节点广播本节点身份信息 |

## 对外接口

**调用**: `DHTNode.routing_table`、`Kademlia.iterative_find_node`、`MessageProtocol.build_discovery`
**被调用**: `P2PNode.start()`
