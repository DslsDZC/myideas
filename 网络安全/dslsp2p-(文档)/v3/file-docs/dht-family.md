# `dslsp2p/dht/family.py`

## 文件概述

I2P Router Family 防御系统移植。通过可选的密码学声明机制防御 Sybil 攻击：同一运营者的所有节点共享一个 ECDSA P-256 签名的 family 标识，路由选择时同一 family 的节点不会同时被选中。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `RouterFamily` | Family 定义（名称、ID、ECDSA P-256 公钥 PEM） |
| `FamilySignature` | 节点在 RouterInfo 中的 family 签名数据 |
| `FamilyManager` | 管理 family 注册和验证 |
| `FamilyManager.register_family(name, pubkey_pem)` | 注册新 family |
| `FamilyManager.verify_family(family_name, node_id_hex, signature_b64)` | 验证 family 签名（未知 family 默认通过） |
| `FamilyManager.load_certificates(cert_dir)` | 从目录加载证书（对应 i2pd `LoadCertificates()`） |
| `ContactFamilyInfo` | Contact 的 family 信息快照 |
| `ContactFamilyInfo.has_conflict(selected, candidate)` | 判断同族冲突 |

## 对外接口

**被调用**: `RoutingTable.find_close_nodes_family_diverse()` 使用 family 过滤
