# `dslsp2p/performance.py`

## 文件概述

性能监控 `PerformanceMonitor`，收集请求延迟、成功率、错误记录，提供统计报告。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `record_request(url, duration, success, size)` | 记录一次请求（URL、时长、成功/失败、大小） |
| `record_latency(peer_id, latency_ms)` | 记录到某节点的延迟 |
| `record_error(error_type, details)` | 记录错误事件 |
| `record_node_result(peer_id, success)` | 记录节点级成功/失败 |
| `get_stats()` | 返回聚合统计（运行时间、总请求数、成功率、平均延迟、错误数、RPM、连接节点数） |
| `get_node_stats(peer_id)` | 返回某节点的详细性能数据 |

## 对外接口

**被调用**: `P2PNode` 记录错误和延迟
