# `dslsp2p/dht/storage.py`

## 文件概述

DHT 值存储。`DHTValue`（带签名和 TTL 的值）、`EncryptedAddress`（加密地址）、`DHTStorage`（键值存储、地址存储、信誉/黑名单管理）。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `DHTValue` | DHT 存储的值：key/value/ttl/timestamp/signature/public_key |
| `EncryptedAddress` | 加密地址：encrypted_data/publisher_signature/target_node_id |
| `DHTStorage.store(key, value)` | 存储值（验证签名、检查黑名单、容量上限 100K） |
| `DHTStorage.retrieve(key)` | 检索值（检查过期） |
| `DHTStorage.store_encrypted_address(address)` | 存储加密地址 |
| `DHTStorage.decrypt_address(encrypted)` | 解密并验证地址 |
| `DHTStorage.update_reputation(node_id, delta)` | 更新信誉分（<100 自动加入黑名单） |

## 对外接口

**调用**: `NodeIdentity.verify()` / `NodeIdentity.decrypt()`
**被调用**: `KademliaDHT`（RPC 处理）
