# `dslsp2p/transport/bandwidth.py`

## 文件概述

I2P 带宽等级移植。枚举类型 `BandwidthClass` 对应 i2pd 的 7 级带宽（K=最低 ~ X=极速），提供带宽估算和路由权重系数。

## 核心枚举

| 等级 | 范围 | 权重系数 |
|------|------|---------|
| K (LOWEST) | < 12 KBps | 0.2 |
| L (LOW) | 12-48 KBps | 0.4 |
| M (MEDIUM_LOW) | 48-64 KBps | 0.6 |
| N (MEDIUM) | 64-128 KBps | 0.8 |
| O (HIGH) | 128-256 KBps | 1.0 |
| P (EXTRA_HIGH) | 256-2048 KBps | 1.5 |
| X (EXTREME) | > 2048 KBps | 2.0 |

## 方法

| 方法 | 用途 |
|------|------|
| `bandwidth_kbps()` | 返回近似带宽（KBps） |
| `weight_factor()` | 返回路由权重系数 |
| `from_cap_char(cap)` | 从标志字符创建枚举 |

## 对外接口

**被调用**: `RelayTable._calculate_weight()`
