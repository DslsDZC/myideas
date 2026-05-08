# `dslsp2p/https/encoder/timestamp_validator.py`

## 文件概述

时间戳验证器 `TimestampValidator`，对 Compact32 编码进行版本检查、跳数合理性、时间窗口验证（±60 秒）和防重放。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `is_plausible_timestamp(encoded_timestamp)` | 完整校验：版本=1 → 跳数合理 → 时间窗口 → 防重放 |
| `_reconstruct_timestamp(encoded, reference_time)` | 从编码低 16 位 + 参考时间重建完整时间戳 |
| `is_replay(encoded_timestamp)` | 检查编码是否已见过 |

## 对外接口

**被调用**: `HTTPSRequestHandler`（消息验证时使用）
