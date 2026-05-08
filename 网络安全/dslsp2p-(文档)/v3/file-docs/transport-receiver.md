# `dslsp2p/transport/receiver.py`

## 文件概述

盲接收器 `BlindReceiver`，收集通过盲中继传输的分片包，完成后通知。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `FragmentBuffer` | 会话级分片缓冲区 |
| `FragmentBuffer.add_fragment(packet)` | 添加分片 |
| `FragmentBuffer.reassemble()` | 按分片索引排序重组 |
| `FragmentBuffer.missing_fragments()` | 返回缺失分片索引列表 |
| `BlindReceiver.__init__(on_complete)` | 初始化，设置完成回调 |
| `BlindReceiver.receive_packet(packet)` | 处理收到包：创建/更新 FragmentBuffer，完成时触发回调并返回重组数据 |
| `BlindReceiver.cleanup_expired()` | 清理超时缓冲区 |

## 对外接口

**被调用**: `P2PNode`（消息处理流程中）
