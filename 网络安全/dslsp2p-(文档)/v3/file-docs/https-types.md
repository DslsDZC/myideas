# `dslsp2p/https/types/enums.py`

## 文件概述

枚举类型定义。

## 枚举

| 枚举 | 值 | 用途 |
|------|-----|------|
| `MessageType` | DISCOVERY=1, HTTPS_TASK=2, DATA_RETURN=3, HEARTBEAT=4, ERROR=5, TIMESTAMP_SYNC=6 | 控制消息类型 |
| `NodeType` | PUBLIC_PORT=1, INTERNAL=2 | 节点角色类型 |
| `FragmentPriority` | LOW=0, NORMAL=1, HIGH=2 | 分片优先级 |
| `RequestType` | FULL=0, RANGE=1 | 请求类型 |

# `dslsp2p/https/types/dataclasses.py`

## 文件概述

HTTPS 模块的数据结构定义。

## 数据类

| 类 | 用途 |
|----|------|
| `NodeInfo` | 节点信息（node_id、公钥、地址、是否公网） |
| `HTTPSRequest` | HTTP 请求描述（URL、方法、头部、体、Range） |
| `TaskAssignment` | 分片任务分派信息 |
| `FragmentData` | 分片数据（含优先级） |
| `EncodedRoutingInfo` | 编码后的路由信息 |
| `NetworkParams` | 网络参数（跳数、分片数、分片大小、超时） |
