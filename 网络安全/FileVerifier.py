#!/usr/bin/env python3
"""
FileVerifier - 文件完整性校验器
默认模式（抗量子，便携平衡）：
   - 全文件哈希（SHA3-512）
   - scrypt (N=16384, r=8, p=1) —— 内存 16MB，标准库实现
   - 2轮Feistel扩散 + 内容派生置换表
   - 精确时间匹配，无容差
   - 生成验证约 20ms（1MB文件）

极致模式（--paranoid）：
   - 使用 libsodium (pynacl) 实现 scrypt
   - 默认参数：N=262144, r=8, p=4 —— 内存 256MB，可自行调高
   - 5轮Feistel深度混淆
   - 强制全文件哈希（忽略 --sample）
   - 校验码仍为20位，与默认模式互不通用
   - 需安装依赖：pip install pynacl

使用方式：
    ./verifier.py <文件路径>              # 生成校验码（默认抗量子）
    ./verifier.py --paranoid <文件路径>   # 生成校验码（极致安全，需pynacl）
    ./verifier.py <文件路径> <20位码>     # 验证（默认模式）
    ./verifier.py --paranoid <文件路径> <20位码>  # 验证（极致模式）
    ./verifier.py --sample ...           # 降级采样（仅性能优化，不推荐）
"""

import os
import sys
import hashlib
import struct
import random

# ---------- 极致模式依赖：尝试导入 nacl，若失败则定义占位并给出友好提示 ----------
try:
    import nacl.hashlib
    HAS_NACL = True
except ImportError:
    HAS_NACL = False
    # 在极致模式实际调用时再报错，避免默认模式受影响

class FileVerifier:
    # ---------- 固定字符集（保持兼容）----------
    CHARS = '23456789ABCDEFGHJKLMNPQRSTVWXYZ'
    
    # ---------- 默认模式参数（抗量子，便携平衡）----------
    DEFAULT_SCRYPT_N = 1 << 14      # 16384，内存~16MB
    DEFAULT_SCRYPT_r = 8
    DEFAULT_SCRYPT_p = 1
    DEFAULT_FEISTEL_ROUNDS = 2
    
    # ---------- 极致模式参数（极端安全，无内存限制）----------
    PARANOID_SCRYPT_N = 1 << 18     # 262144，内存~256MB
    PARANOID_SCRYPT_r = 8
    PARANOID_SCRYPT_p = 4
    PARANOID_FEISTEL_ROUNDS = 5
    
    # ---------- 1. 文件数据读取（默认全文件哈希）----------
    @staticmethod
    def _read_file_data(file_path, full_mode=True, paranoid=False):
        """
        读取文件内容及元数据。
        full_mode=True  : 全文件哈希（默认）
        full_mode=False : 动态采样（仅 --sample 降级）
        paranoid=True   : 强制全文件哈希（忽略full_mode）
        """
        try:
            if paranoid:
                full_mode = True
                
            file_size = os.path.getsize(file_path)
            mtime = int(os.path.getmtime(file_path))
            
            with open(file_path, 'rb') as f:
                if full_mode:
                    data = f.read()
                else:
                    data = FileVerifier._dynamic_sampling(f, file_size)
            
            # 统一使用抗量子哈希 SHA3-512
            combined = data + struct.pack('Q', file_size) + struct.pack('Q', mtime)
            hash_digest = hashlib.sha3_512(combined).digest()
            return file_size, mtime, hash_digest
        except Exception:
            return 0, 0, b''
    
    @staticmethod
    def _dynamic_sampling(f, file_size):
        """动态采样策略（仅用于 --sample 降级模式）"""
        if file_size < 4096:
            f.seek(0)
            return f.read()
        f.seek(0)
        seed = hashlib.sha256(f.read(256)).digest()
        rand = random.Random(seed)
        positions = set()
        for _ in range(10):
            pos = rand.randint(0, max(0, file_size - 1024))
            positions.add(pos)
        positions = sorted(positions)[:5]
        data = b''
        for pos in positions:
            f.seek(pos)
            chunk = f.read(1024)
            if chunk:
                data += struct.pack('Q', pos) + chunk
        return data
    
    # ---------- 2. 核心生成器 ----------
    @staticmethod
    def generate(file_path, full_mode=True, paranoid=False):
        """
        生成20位Base32校验码。
        paranoid=True : 启用极致安全模式（需 pynacl）
        paranoid=False: 默认抗量子模式（标准库）
        """
        file_size, mtime, file_hash = FileVerifier._read_file_data(
            file_path, full_mode, paranoid)
        if not file_hash:
            return None
        
        # 盐值：文件哈希前16字节 + mtime，确定性，跨机一致
        salt = hashlib.sha256(file_hash[:16] + struct.pack('Q', mtime)).digest()[:16]
        
        if paranoid:
            # ---------- 极致模式：使用 pynacl 的 scrypt ----------
            if not HAS_NACL:
                print(
                    "[错误] 极致模式 (--paranoid) 需要 pynacl 库。\n"
                    "请安装：pip install pynacl\n"
                    "或使用默认模式（移除 --paranoid）。",
                    file=sys.stderr
                )
                sys.exit(1)
            
            n = FileVerifier.PARANOID_SCRYPT_N
            r = FileVerifier.PARANOID_SCRYPT_r
            p = FileVerifier.PARANOID_SCRYPT_p
            feistel_rounds = FileVerifier.PARANOID_FEISTEL_ROUNDS
            
            # nacl.hashlib.scrypt 接口与 hashlib.scrypt 略有不同，需显式传 maxmem
            # 此处设 maxmem 为 0 表示无限制，或设一个极大值
            work = nacl.hashlib.scrypt(
                file_hash,
                salt=salt,
                n=n,
                r=r,
                p=p,
                maxmem=2**30,      # 1GB，实际不会用到这么多，设为极大值确保不限制
                dklen=32
            )
        else:
            # ---------- 默认模式：标准库 hashlib.scrypt ----------
            n = FileVerifier.DEFAULT_SCRYPT_N
            r = FileVerifier.DEFAULT_SCRYPT_r
            p = FileVerifier.DEFAULT_SCRYPT_p
            feistel_rounds = FileVerifier.DEFAULT_FEISTEL_ROUNDS
            
            try:
                work = hashlib.scrypt(
                    file_hash,
                    salt=salt,
                    n=n,
                    r=r,
                    p=p,
                    dklen=32
                )
            except ValueError as e:
                if "memory limit" in str(e).lower():
                    mem_mb = (128 * r * n) // (1024 * 1024)
                    raise ValueError(
                        f"[错误] 默认模式需要约 {mem_mb} MB 内存，"
                        f"但当前系统环境限制无法分配。\n"
                        f"解决方法：\n"
                        f"1. 使用极致模式 (--paranoid) 并安装 pynacl 以绕过 OpenSSL 限制\n"
                        f"2. 或手动降低脚本开头的 DEFAULT_SCRYPT_N 常量"
                    ) from e
                else:
                    raise
        
        # ----- 最终哈希：再次绑定文件大小和修改时间 -----
        final_message = work + struct.pack('Q', file_size) + struct.pack('Q', mtime)
        final_hash = hashlib.sha3_512(final_message).digest()
        hash_bytes = final_hash[:10]
        
        # ----- 80位整数非线性扩散（Feistel网络）-----
        value = int.from_bytes(hash_bytes, 'big')
        for rnd in range(feistel_rounds):
            left = value >> 40
            right = value & ((1 << 40) - 1)
            round_key = hashlib.sha3_256(
                final_hash + struct.pack('I', rnd)
            ).digest()
            f_out = int.from_bytes(round_key[:5], 'big')
            new_right = left ^ f_out
            new_left = right
            value = (new_left << 40) | new_right
            value &= (1 << 80) - 1
        
        # 再次混入mtime，强化时间雪崩
        value ^= (mtime & ((1 << 80) - 1))
        
        # ----- Base32编码（20字符）-----
        code_chars = []
        tmp = value
        for _ in range(20):
            tmp, remainder = divmod(tmp, 32)
            remainder %= len(FileVerifier.CHARS)
            code_chars.append(FileVerifier.CHARS[remainder])
        
        # ----- 内容派生置换表（不同文件置换顺序不同）-----
        perm_seed = (file_size & 0xFFFFFFFF) ^ int.from_bytes(final_hash[:4], 'big')
        rand_perm = random.Random(perm_seed)
        perm = list(range(20))
        for i in range(19, 0, -1):
            j = rand_perm.randint(0, i)
            perm[i], perm[j] = perm[j], perm[i]
        
        permuted = [code_chars[i] for i in perm]
        return ''.join(reversed(permuted))
    
    # ---------- 3. 验证：参数必须完全一致 ----------
    @staticmethod
    def verify(file_path, code, full_mode=True, paranoid=False):
        """验证校验码"""
        if not code or len(code) != 20:
            return False
        if any(c not in FileVerifier.CHARS for c in code):
            return False
        expected = FileVerifier.generate(file_path, full_mode, paranoid)
        return expected == code


# ---------- 命令行接口（完全兼容）----------
def main():
    if len(sys.argv) < 2:
        sys.exit(1)
    
    args = sys.argv[1:]
    full_mode = True
    paranoid = False
    
    i = 0
    while i < len(args):
        if args[i] == '--sample':
            full_mode = False
            args.pop(i)
        elif args[i] == '--paranoid':
            paranoid = True
            args.pop(i)
        else:
            i += 1
    
    if len(args) < 1:
        sys.exit(1)
    
    file_path = args[0]
    if not os.path.exists(file_path):
        sys.exit(1)
    
    if len(args) == 1:
        try:
            code = FileVerifier.generate(file_path, full_mode, paranoid)
        except Exception as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        if code:
            print(code)
            sys.exit(0)
        else:
            sys.exit(1)
    elif len(args) == 2:
        code = args[1]
        if len(code) != 20 or any(c not in FileVerifier.CHARS for c in code):
            print('INVALID')
            sys.exit(1)
        try:
            valid = FileVerifier.verify(file_path, code, full_mode, paranoid)
        except Exception as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        print('VALID' if valid else 'INVALID')
        sys.exit(0 if valid else 1)
    else:
        sys.exit(1)

if __name__ == '__main__':
    main()
    