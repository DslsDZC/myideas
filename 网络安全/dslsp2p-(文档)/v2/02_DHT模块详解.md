# DHT模块 - Kademlia分布式哈希表实现

## 一、模块概述

DHT模块实现了完整的Kademlia分布式哈希表协议，是整个P2P网络的核心组件。该模块提供去中心化的节点发现、数据存储和检索功能。

### 1.1 文件结构

```
dht/
├── __init__.py        # 模块导出
├── kademlia.py        # Kademlia协议核心实现
├── node.py            # DHT节点
├── node_id.py         # 节点ID与身份管理
├── routing_table.py   # K-Bucket路由表
└── storage.py         # DHT数据存储
```

### 1.2 核心类关系

```
┌─────────────────────────────────────────────────────┐
│                     DHTNode                          │
│  (完整的DHT节点，包含网络通信)                        │
├─────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────┐   │
│  │              KademliaDHT                     │   │
│  │  (Kademlia协议逻辑，无网络依赖)              │   │
│  │  ┌─────────────┐ ┌─────────────────────┐   │   │
│  │  │RoutingTable │ │     DHTStorage      │   │   │
│  │  │ (路由表)    │ │  (数据存储)         │   │   │
│  │  └─────────────┘ └─────────────────────┘   │   │
│  └─────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────┐   │
│  │            NodeIdentity                      │   │
│  │  (节点身份：密钥对、NodeID)                  │   │
│  └─────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

---

## 二、节点ID与身份管理 (node_id.py)

### 2.1 NodeID类

NodeID是Kademlia网络中节点的唯一标识符，使用160位（20字节）长度。

#### 生成方式

```python
class NodeID:
    BIT_LENGTH = 160  # Kademlia标准
    BYTE_LENGTH = 20
    
    def __init__(self, id_bytes: bytes = None, public_key: bytes = None):
        """
        初始化节点ID
        
        方式1: 直接指定ID字节
        方式2: 从公钥派生（推荐）
        """
        if id_bytes:
            self._bytes = id_bytes[:self.BYTE_LENGTH]
        elif public_key:
            # SHA-256哈希后取前20字节
            h = hashlib.sha256(public_key).digest()
            self._bytes = h[:self.BYTE_LENGTH]
        else:
            # 随机生成（仅用于测试）
            self._bytes = os.urandom(self.BYTE_LENGTH)
```

#### 核心方法

```python
# 创建NodeID
node_id = NodeID.from_public_key(public_key_bytes)
node_id = NodeID.from_hex("a1b2c3d4...")

# 计算XOR距离（Kademlia核心）
distance = node_id.distance_to(other_node_id)

# 获取bucket索引
bucket_index = node_id.get_bucket_index(other_node_id)
```

#### XOR距离计算

Kademlia使用XOR距离度量节点间的距离：

```python
def distance_to(self, other: 'NodeID') -> int:
    """
    计算XOR距离
    d(A, B) = A XOR B
    
    特性：
    - d(x, x) = 0（自己到自己的距离为0）
    - d(x, y) > 0 当 x ≠ y（不同节点距离大于0）
    - d(x, y) = d(y, x)（对称性）
    - d(x, y) + d(y, z) >= d(x, z)（三角形不等式）
    """
    return self.int ^ other.int
```

### 2.2 NodeIdentity类

NodeIdentity包含完整的节点身份信息：密钥对、NodeID、签名/加密功能。

#### 创建身份

```python
# 生成新身份
identity = NodeIdentity.generate(key_size=2048)

# 从私钥恢复
identity = NodeIdentity.from_private_key(private_key_bytes)
```

#### 核心功能

```python
class NodeIdentity:
    def sign(self, message: bytes) -> bytes:
        """对消息签名（RSA-PKCS1_15 + SHA256）"""
        
    def verify(self, message: bytes, signature: bytes, 
               public_key=None) -> bool:
        """验证签名"""
        
    def encrypt_for(self, message: bytes, target_public_key) -> bytes:
        """为目标节点加密消息（RSA-OAEP + AES-GCM混合加密）"""
        
    def decrypt(self, encrypted: bytes) -> bytes:
        """解密发给自己消息"""
        
    def create_signed_address(self, ip: str, port: int) -> dict:
        """创建签名地址信息"""
```

#### 加密实现细节

对于大数据，使用混合加密：

```python
def encrypt_for(self, message: bytes, target_public_key) -> bytes:
    max_size = 190  # RSA-2048 with OAEP的最大加密大小
    
    if len(message) <= max_size:
        # 小数据：直接RSA加密
        cipher = PKCS1_OAEP.new(target_public_key, hashAlgo=SHA384)
        return cipher.encrypt(message)
    else:
        # 大数据：AES-GCM混合加密
        aes_key = get_random_bytes(32)
        nonce = get_random_bytes(12)
        
        # AES加密数据
        aes_cipher = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
        ciphertext, tag = aes_cipher.encrypt_and_digest(message)
        
        # RSA加密AES密钥
        encrypted_key = cipher.encrypt(aes_key)
        
        # 组合返回
        return encrypted_key + nonce + tag + ciphertext
```

---

## 三、路由表 (routing_table.py)

### 3.1 K-Bucket结构

路由表使用K-Bucket存储节点信息，每个bucket覆盖一定的距离范围。

```python
class KBucket:
    K = 20  # 每个bucket最多存储20个节点
    MAX_REPLACEMENTS = 5  # 替换缓存大小
    
    def __init__(self, min_range: int, max_range: int, k: int = K):
        self.min_range = min_range  # 距离范围最小值
        self.max_range = max_range  # 距离范围最大值
        self.k = k
        self.contacts: OrderedDict[NodeID, Contact] = OrderedDict()
        self.replacements: List[Contact] = []
```

#### Bucket分裂

当bucket满且包含本地节点ID时，进行分裂：

```
初始状态:
Bucket 0: [0, 2^160)  # 覆盖全部范围

分裂后:
Bucket 0: [0, 2^159)
Bucket 1: [2^159, 2^160)
```

### 3.2 Contact类

存储在路由表中的节点信息：

```python
@dataclass
class Contact:
    node_id: NodeID           # 节点ID
    public_key: bytes = None  # 公钥
    last_seen: float = time.time()  # 最后可见时间
    failed_requests: int = 0  # 失败请求计数
    reputation: int = 100     # 信誉分数 (0-1000)
    
    # 地址信息（加密存储）
    encrypted_address: bytes = None
    address_signature: bytes = None
    
    def is_stale(self, max_age: float = 3600) -> bool:
        """检查是否过期"""
        return time.time() - self.last_seen > max_age
    
    def is_bad(self, max_failures: int = 3) -> bool:
        """检查是否为坏节点"""
        return self.failed_requests >= max_failures
```

### 3.3 RoutingTable类

```python
class RoutingTable:
    BIT_LENGTH = 160
    BUCKET_COUNT = 160
    
    def __init__(self, local_node_id: NodeID, k: int = 20):
        self.local_node_id = local_node_id
        self.buckets: List[KBucket] = []
        self._known_nodes: Set[NodeID] = set()
```

#### 添加联系人流程

```
┌──────────────────────────────────────────────────────────────┐
│                    添加联系人流程                             │
├──────────────────────────────────────────────────────────────┤
│  1. 检查是否为自己 → 是 → 拒绝                                │
│                        ↓ 否                                   │
│  2. 计算目标bucket索引                                        │
│                        ↓                                      │
│  3. 尝试添加到bucket                                          │
│      ├── 成功 → 返回True                                      │
│      └── bucket已满                                           │
│            ├── 包含本地ID → 分裂bucket，重试                  │
│            └── 不包含 → 检查最老节点                          │
│                  ├── 最老节点过期 → 替换                      │
│                  └── 最老节点有效 → 添加到替换缓存            │
└──────────────────────────────────────────────────────────────┘
```

#### 查找最近节点

```python
def find_closest(self, target: NodeID, count: int = 20) -> List[Contact]:
    """
    查找距离目标最近的k个节点
    
    步骤：
    1. 收集所有bucket中的联系人
    2. 按XOR距离排序
    3. 返回最近的count个
    """
    all_contacts = []
    for bucket in self.buckets:
        all_contacts.extend(bucket.get_all_contacts())
    
    all_contacts.sort(key=lambda c: c.node_id.distance_to(target))
    return all_contacts[:count]
```

---

## 四、DHT存储 (storage.py)

### 4.1 DHTValue类

存储在DHT中的数据结构：

```python
@dataclass
class DHTValue:
    key: str                    # 数据键
    value: bytes                # 数据值
    publisher_node_id: NodeID   # 发布者节点ID
    signature: bytes = None     # 发布者签名
    publisher_public_key: bytes = None  # 发布者公钥
    created_at: float = time.time()
    expires_at: float = None    # 过期时间
    ttl: int = 3600            # 生存时间（秒）
    replicas: int = 3          # 副本数量
```

### 4.2 EncryptedAddress类

加密的地址信息，只有目标节点可解密：

```python
@dataclass
class EncryptedAddress:
    encrypted_data: bytes       # 加密的地址数据
    signature: bytes            # 发布者签名
    publisher_public_key: bytes # 发布者公钥
    publisher_node_id: NodeID   # 发布者NodeID
    target_node_id: NodeID      # 目标节点NodeID
    created_at: float = time.time()
    expires_at: float = None
```

### 4.3 DHTStorage类

```python
class DHTStorage:
    MAX_STORAGE_SIZE = 100000   # 最大存储条目数
    MAX_KEY_SIZE = 256          # 最大key大小
    MAX_VALUE_SIZE = 1024 * 1024  # 最大value大小 (1MB)
    
    def __init__(self, local_identity: NodeIdentity = None):
        self._data: Dict[str, DHTValue] = OrderedDict()
        self._encrypted_addresses: Dict[str, List[EncryptedAddress]] = {}
        self._public_keys: Dict[str, bytes] = {}  # 公钥缓存
        self._reputation: Dict[str, int] = {}     # 信誉系统
        self._blacklist: set = set()              # 黑名单
```

#### 存储流程

```python
def store(self, key: str, value: DHTValue) -> bool:
    """
    存储数据流程：
    1. 检查发布者是否在黑名单
    2. 检查key/value大小限制
    3. 验证签名
    4. 检查存储空间，必要时清理过期数据
    5. 存储数据
    6. 缓存发布者公钥
    """
```

#### 地址加密存储

```python
def store_encrypted_address(self, address: EncryptedAddress) -> bool:
    """
    存储加密地址：
    1. 检查黑名单
    2. 检查过期
    3. 按目标节点ID分组存储
    4. 更新同一发布者的地址
    """

def decrypt_address(self, encrypted: EncryptedAddress) -> Optional[dict]:
    """
    解密地址信息：
    1. 检查是否是发给自己的
    2. 使用私钥解密
    3. 验证签名
    4. 返回地址信息 {ip, port, timestamp, ...}
    """
```

#### 信誉系统

```python
def update_reputation(self, node_id: NodeID, delta: int):
    """更新节点信誉分（0-1000）"""
    current = self.get_reputation(node_id)
    new_score = max(0, min(1000, current + delta))
    
    # 低于100分加入黑名单
    if new_score < 100:
        self._blacklist.add(node_id.hex)
```

---

## 五、Kademlia核心实现 (kademlia.py)

### 5.1 Kademlia参数

```python
class KademliaDHT:
    ALPHA = 3          # 并行查询数
    K = 20             # 每个bucket最大节点数
    
    RPC_TIMEOUT = 5.0  # RPC超时（秒）
    REFRESH_INTERVAL = 3600   # 路由表刷新间隔
    REPLICATE_INTERVAL = 3600 # 数据复制间隔
    EXPIRATION_TIME = 86400   # 数据过期时间
```

### 5.2 DHT命令

```python
class DHTCommand(Enum):
    PING = "ping"                    # 检查节点存活
    STORE = "store"                  # 存储数据
    FIND_NODE = "find_node"          # 查找节点
    FIND_VALUE = "find_value"        # 查找值
    STORE_ADDRESS = "store_address"  # 存储加密地址
    GET_ADDRESS = "get_address"      # 获取加密地址
    STORE_PUBKEY = "store_pubkey"    # 存储公钥
    GET_PUBKEY = "get_pubkey"        # 获取公钥
    RELAY = "relay"                  # 盲转发
```

### 5.3 核心操作

#### Ping操作

```python
async def ping(self, contact: Contact) -> bool:
    """检查节点存活"""
    response = await self._rpc_call(
        contact, 
        DHTCommand.PING, 
        {'timestamp': time.time()}
    )
    
    if response and response.get('pong'):
        self.routing_table.mark_success(contact.node_id)
        return True
    
    return False
```

#### Store操作

```python
async def store(self, key: str, value: bytes, 
               ttl: int = 3600, replicas: int = None) -> bool:
    """
    存储数据到DHT
    
    步骤：
    1. 将key转换为NodeID
    2. 查找距离key最近的k个节点
    3. 创建DHTValue（包含签名）
    4. 并行存储到多个节点
    """
    key_id = self._key_to_node_id(key)
    closest = await self.find_node(key_id)
    
    # 创建签名值
    dht_value = DHTValue(
        key=key,
        value=value,
        publisher_node_id=self.node_id,
        signature=self.identity.sign(value),
        publisher_public_key=self.identity.export_public_key(),
        ttl=ttl,
        replicas=replicas or self.K
    )
    
    # 并行存储
    tasks = [self._store_to_node(c, dht_value) for c in closest[:replicas]]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return any(r is True for r in results)
```

#### FindNode操作（迭代查找）

```python
async def _iterative_find_node(self, target: NodeID) -> FindNodeResult:
    """
    迭代查找节点
    
    算法：
    1. 从本地路由表获取最近的α个节点
    2. 并行向这些节点发送FIND_NODE请求
    3. 收集返回的节点，按距离排序
    4. 选择未查询的最近α个节点，重复步骤2-3
    5. 直到找到目标或没有更近的节点
    """
    result = FindNodeResult(target=target)
    closest = self.routing_table.find_closest(target, self.ALPHA)
    
    while True:
        # 选择未查询的最近节点
        to_query = [c for c in closest[:self.ALPHA]
                   if c.node_id not in result.contacted]
        
        if not to_query:
            break
        
        # 并行查询
        tasks = [self._find_node_from_node(c, target) for c in to_query]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理响应，更新候选节点
        # ...
    
    return result
```

#### FindValue操作

```python
async def find_value(self, key: str) -> Optional[bytes]:
    """
    从DHT获取值
    
    步骤：
    1. 检查本地存储
    2. 迭代查找，沿途询问节点是否有值
    3. 找到值后缓存到本地
    """
    # 先查本地
    local_value = self.storage.retrieve(key)
    if local_value:
        return local_value.value
    
    # 迭代查找
    # ...
    
    if found_value:
        # 缓存到本地
        await self.store(key, found_value)
    
    return found_value
```

### 5.4 消息处理

```python
async def handle_message(self, message: DHTMessage, 
                        sender_info: dict = None) -> Optional[dict]:
    """处理收到的DHT消息"""
    
    # 更新路由表
    sender_contact = Contact(
        node_id=message.sender_id,
        public_key=sender_info.get('public_key')
    )
    self.routing_table.add_contact(sender_contact)
    
    # 处理不同命令
    if message.command == DHTCommand.PING:
        return {'pong': True, 'timestamp': time.time()}
    
    elif message.command == DHTCommand.STORE:
        return await self._handle_store(message.payload)
    
    elif message.command == DHTCommand.FIND_NODE:
        return await self._handle_find_node(message.payload)
    
    # ...
```

---

## 六、DHT节点 (node.py)

### 6.1 节点配置

```python
@dataclass
class NodeConfig:
    port: int = None                    # 监听端口（随机选择）
    bootstrap_nodes: List[Tuple[str, int]] = None  # 引导节点
    refresh_interval: float = 3600      # 刷新间隔
    replicate_interval: float = 3600    # 复制间隔
    listen_backlog: int = 10            # 监听队列
    connection_timeout: float = 30.0    # 连接超时
    max_connections: int = 100          # 最大连接数
```

### 6.2 DHTNode类

```python
class DHTNode:
    """完整的DHT节点"""
    
    def __init__(self, identity: NodeIdentity = None, 
                 config: NodeConfig = None):
        self.identity = identity or NodeIdentity.generate()
        self.node_id = self.identity.node_id
        self.config = config or NodeConfig()
        self.dht = KademliaDHT(self.identity, self.config.port)
```

### 6.3 网络通信

#### 消息格式

```
┌──────────────────────────────────────────────────────────┐
│ 消息格式                                                  │
├──────────┬──────────┬───────────────────────────────────┤
│ 长度(4B) │ 消息内容 │ JSON序列化的DHTMessage            │
└──────────┴──────────┴───────────────────────────────────┘
```

#### 处理连接

```python
async def _handle_connection(self, reader, writer):
    """处理传入连接"""
    while self.is_running:
        # 读取消息长度
        length_data = await reader.read(4)
        length = struct.unpack('>I', length_data)[0]
        
        # 读取消息体
        data = await reader.read(length)
        
        # 解析并处理
        message = DHTMessage.from_bytes(data)
        response = await self.dht.handle_message(message)
        
        # 发送响应
        if response:
            response_data = json.dumps(response).encode()
            writer.write(struct.pack('>I', len(response_data)))
            writer.write(response_data)
            await writer.drain()
```

### 6.4 维护任务

```python
async def _maintenance_loop(self):
    """每分钟执行维护"""
    while self.is_running:
        self.dht.storage._cleanup_expired()  # 清理过期数据
        self.dht.routing_table.cleanup()     # 清理坏节点
        await asyncio.sleep(60)

async def _refresh_loop(self):
    """每小时刷新路由表"""
    while self.is_running:
        await asyncio.sleep(self.config.refresh_interval)
        await self.dht.refresh()

async def _replicate_loop(self):
    """每小时复制数据"""
    while self.is_running:
        await asyncio.sleep(self.config.replicate_interval)
        await self.dht.replicate()
```

---

## 七、使用示例

### 7.1 创建并启动节点

```python
from dht import DHTNode, NodeIdentity, NodeConfig

# 生成身份
identity = NodeIdentity.generate()

# 配置节点
config = NodeConfig(
    port=8888,
    bootstrap_nodes=[('192.168.1.100', 8888)]
)

# 创建并启动
node = DHTNode(identity=identity, config=config)
await node.start()
```

### 7.2 数据存储与检索

```python
# 存储数据
success = await node.store("my_key", b"my_value", ttl=3600)

# 获取数据
value = await node.get("my_key")
print(f"获取的值: {value}")
```

### 7.3 地址发布与获取

```python
# 发布加密地址给目标节点
await node.publish_address(
    target_node_id=other_node.node_id,
    ip="192.168.1.50",
    port=9000,
    ttl=3600
)

# 获取发给自己的地址
addresses = await node.get_addresses()
for addr in addresses:
    print(f"地址: {addr['ip']}:{addr['port']}")
```

### 7.4 查找节点

```python
# 查找特定节点
target_id = NodeID.from_hex("a1b2c3...")
contacts = await node.find_node(target_id)

# 获取已知节点
known = node.get_known_nodes()

# 获取随机节点（用于任务分配）
random_nodes = node.get_random_nodes(5)
```

---

## 八、测试与调试

### 8.1 本地测试网络

```python
async def test_dht():
    # 创建两个节点
    node1 = DHTNode(config=NodeConfig(port=20001))
    node2 = DHTNode(config=NodeConfig(
        port=20002,
        bootstrap_nodes=[('127.0.0.1', 20001)]
    ))
    
    await node1.start()
    await node2.start()
    
    # 等待节点发现
    await asyncio.sleep(1)
    
    # 测试存储
    await node1.store("test_key", b"Hello, DHT!")
    
    # 测试获取
    value = await node2.get("test_key")
    print(f"获取结果: {value}")
    
    # 停止节点
    await node1.stop()
    await node2.stop()
```

### 8.2 统计信息

```python
stats = node.get_stats()
# {
#     'node_id': 'a1b2...',
#     'port': 8888,
#     'is_running': True,
#     'dht': {
#         'queries_sent': 100,
#         'queries_received': 150,
#         'routing_table_size': 25,
#         'storage_size': 10
#     }
# }
```
