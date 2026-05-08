# `dslsp2p/transport/rate_limiter.py`

## 文件概述

速率限制器。`TokenBucket`（令牌桶算法）、`RateLimiter`（双维度限流：按 session_id 和按对端地址分别限流）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `TokenBucket(rate, burst)` | 令牌桶：每秒生成 rate 个令牌，上限 burst |
| `TokenBucket.consume(n)` | 消耗 n 个令牌，返回 True/False |
| `RateLimiter(session_rate, session_burst, peer_rate, peer_burst)` | 双维度限流器 |
| `RateLimiter.allow_session(session_id)` | 按 session 检查（例如 10 包/秒，突发 20） |
| `RateLimiter.allow_peer(peer_addr)` | 按对端检查（例如 50 包/秒，突发 100） |
| `RateLimiter.allow(session_id, peer_addr)` | 同时检查两个维度 |
| `RateLimiter.cleanup(max_idle)` | 清理超过 max_idle 秒未活动的桶 |

## 对外接口

**被调用**: `P2PNode._on_message()`（每个消息）
