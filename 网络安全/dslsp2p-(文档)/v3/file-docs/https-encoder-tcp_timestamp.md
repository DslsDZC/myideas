# `dslsp2p/https/encoder/tcp_timestamp_builder.py`

## 文件概述

TCP 时间戳选项构建器/解析器。将 Compact32 编码的路由信息嵌入 TCP 选项（kind=8）的 TSval 字段。

## 函数

| 函数 | 用途 |
|------|------|
| `build_timestamp_option(total_hops, current_hop, fragment_index, use_real_time)` | 构建 TCP 时间戳选项字节（`>BBII` 格式） |
| `parse_timestamp_option(data)` | 解析 TCP 时间戳选项并解码路由信息 |

## 对外接口

**被调用**: 需要在 TCP 而非 QUIC 上传输时使用
