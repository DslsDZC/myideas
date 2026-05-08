# `dslsp2p/dht/node.py`

## 文件概述

DHT 网络节点 `DHTNode`，封装了 KademliaDHT 和维护循环（心跳、刷新、清理、复制、floodfill 声明广播）。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `start()` | 启动所有后台维护任务（心跳/5s、刷新/1h、清理/1m、复制/1h、floodfill 声明/30m） |
| `stop()` | 取消所有任务 |
| `handle_message(data, sender_addr)` | 委托给 `kademlia.handle_rpc()` |
| `bootstrap(bootstrap_nodes)` | 连接 bootstrap 节点并扩展路由表 |

## 后台循环

| 循环 | 间隔 | 行为 |
|------|------|------|
| `_heartbeat_loop` | 5s | PING 最近 5 个邻居 |
| `_refresh_loop` | 1h | 检查桶中所有联系人的活性 |
| `_cleanup_loop` | 1m | 清理过期 DHT 条目 |
| `_replication_loop` | 1h | 复制本地存储到最近节点 |
| `_floodfill_announce_loop` | 30m | 发送 floodfill 声明广播 |

## 对外接口

**被调用**: `P2PNode`
