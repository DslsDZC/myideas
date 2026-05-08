# `dslsp2p/https/encoder/network_params.py`

## 文件概述

网络参数管理器 `NetworkParamsManager`，管理会话级的跳数、分片数、分片大小、超时等参数。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `for_session(total_hops, total_fragments, fragment_size, timeout)` | 创建会话级参数管理器 |
| `encode_to_value()` | 序列化为 dict |
| `from_value(data)` | 从 dict 恢复 |
| `is_expired()` | 检查是否超时 |
