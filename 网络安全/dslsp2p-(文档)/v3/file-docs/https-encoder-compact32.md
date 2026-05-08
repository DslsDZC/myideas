# `dslsp2p/https/encoder/compact32_encoder.py`

## 文件概述

Compact32 编码器。将路由信息（总跳数、当前跳、分片索引）打包到 32 位字段中，可嵌入 TCP 时间戳 TSval 的低 16 位。QUIC 连接 ID 作为主信道，Compact32 作为非 QUIC 环境的后备。

## 位布局

```
31       | 30-28    | 27-24     | 23-16        | 15-0
version  | hop_high | frag_high | mixed_enc    | timestamp_low

mixed_enc: 7-6=hop_low, 5-2=cur_hop, 1-0=frag_low

约束: total_hops 1-16, current_hop 0-15, fragment 0-63
```

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `encode(real_ts, total_hops, current_hop, fragment_index)` | 编码为 32 位整数 |
| `decode(encoded)` | 解码为 dict（version/total_hops/current_hop/fragment_index/timestamp_low） |
| `increment_hop(encoded, new_ts_low)` | 跳数 +1 并返回新编码 |
| `is_plausible(encoded)` | 检查编码是否合法 |

## 对外接口

**被调用**: `tcp_timestamp_builder.py`、`timestamp_validator.py`
