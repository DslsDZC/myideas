# `dslsp2p/transport/congestion.py`

## 文件概述

拥塞管理。本地负载状态跟踪（队列深度/CPU/内存），自动切换拥塞状态（NORMAL/WARNING/CONGESTED/OVERLOADED），通过 DHT RouterInfo 属性广播。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `CongestionState` | 拥塞状态枚举（NORMAL/WARNING/CONGESTED/OVERLOADED） |
| `CongestionThresholds` | 阈值配置（队列高水位 100/低水位 50、CPU 80%、内存 85%、冷却 30s） |
| `CongestionTracker` | 拥塞状态跟踪器 |
| `CongestionTracker.update(queue_depth, cpu_percent, mem_percent)` | 更新指标并重新判定状态（水位线防抖动 + 冷却期） |
| `CongestionTracker.is_congested` | 是否处于 CONGESTED 或 OVERLOADED |
| `congestion_flag_value(state)` | 编码为属性字符串 |
| `parse_congestion_flag(value)` | 解析属性字符串为状态 |

## 关键流程

`update()` → 队列 >= high_water → CONGESTED（立即）→ CPU/内存超阈值 → WARNING → 队列 <= low_water 且 CPU/内存正常且超过冷却期 → 降级 NORMAL

## 对外接口

**被调用**: `P2PNode`、`RelayTable`（权重计算中的拥塞惩罚）
