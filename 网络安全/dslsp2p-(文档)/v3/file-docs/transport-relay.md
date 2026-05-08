# `dslsp2p/transport/relay.py`

## 文件概述

中继系统。`LatencyTracker`（延迟采样）、`RelayNode`（中继节点描述）、`RelayTable`（加权路径选择，权重=延迟+信誉+带宽）、`BlindForwarder`（盲转发逻辑，永不查看负载）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `LatencyTracker` | 每节点 RTT 样本追踪（最多 N 个），提供平均值和百分位 |
| `RelayNode` | 中继节点描述（node_id/address/latency/score/bandwidth_class/congested） |
| `RelayTable.__init__(weight_latency, weight_reputation, weight_bandwidth, min_relay_score, ...)` | 初始化加权参数 |
| `RelayTable.add_relay(relay)` | 添加/更新中继节点 |
| `RelayTable._calculate_weight(relay)` | 计算综合权重：`w_lat * lat_score + w_rep * rep_score + w_bw * bw_score`，拥塞节点 x0.1 |
| `RelayTable.select_path(count, exclude)` | 两轮选路：严格筛选（排除拥塞+低信誉）→ 放宽（允许拥塞但权重已降）。使用 Efraimidis-Spirakis 加权随机采样 |
| `RelayTable.select_paths(count, path_count)` | 选择多条不相交路径 |
| `RelayTable.record_result(node_id, success, latency)` | 记录中继结果（成功/失败），同步到 LocalReputation |
| `BlindForwarder.__init__(relay_table, on_packet)` | 初始化盲转发器 |
| `BlindForwarder.process_packet(packet, routing)` | 处理盲转发包：终端跳触发回调并返回 None；非终端跳跳数+1，选择下一跳 |

## 关键流程

`select_path()` 两轮选路：
- 第一轮（严格）：信誉 >= min_relay_score AND 非拥塞 → 够 count 个则加权采样返回
- 第二轮（放宽）：信誉 >= min_relay_score → 允许拥塞节点（权重已自动 x0.1）
- 加权采样算法：Efraimidis & Spirakis (2006) — `key = random ** (1/weight)`，取 top k

## 对外接口

**调用**: `BandwidthClass`、`CongestionTracker`、`LocalReputation`
**被调用**: `P2PNode`、`HTTPSClientProcessor`、`BlindSender`、`CoverTrafficGenerator`
