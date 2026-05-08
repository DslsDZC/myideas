# `dslsp2p/https/session.py`

## 文件概述

HTTPS 请求会话管理 `HTTPSRequestSession`，处理分片结果的接收、校验和重组。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `FragmentResult` | 单个分片结果（task_id/data/range/checksum），支持 `verify()` 校验 |
| `HTTPSRequestSession.__init__(url, expected_tasks, timeout)` | 创建 session，生成 UUID session_id |
| `add_task_result(task_id, data, range_start, range_end, checksum)` | 添加分片（校验 checksum），完成后设置 `completion_event` |
| `add_error(task_id, message)` | 记录错误 |
| `reassemble()` | 按 range_start 排序拼接所有分片 |
| `wait_for_completion(timeout)` | 等待所有分片到达，超时返回已有数据 |

## 对外接口

**被调用**: `HTTPSClientProcessor`（存储分片结果和错误）
