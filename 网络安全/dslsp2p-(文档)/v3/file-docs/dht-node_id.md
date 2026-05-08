# `dslsp2p/dht/node_id.py`

## 文件概述

核心身份模块。包含 `NodeID`（160 位节点标识符）和 `NodeIdentity`（后量子密码学公私钥对 + 签名/加密能力）。密码学路线：Dilithium-3 (ML-DSA-65) 签名 + KYBER-768 (ML-KEM-768) 密钥封装 + AES-256-GCM 对称加密。

## 核心类

| 类/方法 | 用途 |
|---------|------|
| `NodeID(value)` | 160 位节点 ID，SHA-512(Dilithium 公钥)[:20] |
| `NodeID.xor_distance(other)` | XOR 距离计算（Kademlia 核心操作） |
| `NodeIdentity.__init__(private_key_data)` | 从私钥数据恢复或生成新密钥对 |
| `NodeIdentity.generate()` | 生成新身份 |
| `NodeIdentity.sign(message)` | Dilithium-3 签名 |
| `NodeIdentity.verify(message, signature, public_key)` | Dilithium-3 验签 |
| `NodeIdentity.encrypt_for(message, target_kyber_key)` | KYBER-768 封装 + AES-256-GCM 加密 |
| `NodeIdentity.decrypt(encrypted)` | KYBER 解封 + AES 解密 |
| `NodeIdentity.create_signed_address(ip, port)` | 创建签名地址（用于 DHT 地址发布） |
| `NodeIdentity.verify_signed_address(address_data)` | 验证签名地址 |

## 关键流程

加密格式: `[4B kyber_ct_len][kyber_ct][12B nonce][16B tag][ciphertext]`
解密：解析长度 → 解封 shared_secret → AES-GCM decrypt_and_verify

## 对外接口

**调用**: `oqs` (liboqs-python)、`Crypto.Cipher.AES`、`Crypto.Random`
**被调用**: 几乎所有模块（NodeID 和 NodeIdentity 是系统身份基础）
