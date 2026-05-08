# `dslsp2p/transport/delay.py`

## 文件概述

主动延迟管理器 `DelayManager`，在转发时注入随机延迟，混淆入站和出站流量的时序关联。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `apply()` | `asyncio.sleep(random.uniform(min_ms, max_ms) / 1000)`；0/0 时跳过 |
| `enabled` | 属性，min>0 或 max>0 时为真 |

## 对外接口

**被调用**: `QUICTransport._relay_forward()`（转发前调用 `self._delay.apply()`）
