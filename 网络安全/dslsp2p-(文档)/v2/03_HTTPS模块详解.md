# HTTPS模块 - 通信协议与编码器实现

## 一、模块概述

HTTPS模块实现了P2P网络中的安全通信功能，包括客户端请求处理、服务器响应处理、消息协议和独特的TCP时间戳编码技术。

### 1.1 文件结构

```
https/
├── client.py              # HTTPS客户端处理器
├── server.py              # HTTPS服务器处理器
├── message_protocol.py    # 消息协议定义
├── session.py             # 会话管理
├── https_handler.py       # HTTPS协议处理器
├── encoder/               # 编码器子模块
│   ├── compact32_encoder.py    # 32位紧凑编码器
│   ├── tcp_timestamp_builder.py # TCP时间戳构建器
│   ├── network_params.py       # 网络参数管理
│   └── timestamp_validator.py  # 时间戳验证器
└── types/                 # 类型定义
    ├── dataclasses.py     # 数据类
    └── enums.py           # 枚举类型
```

### 1.2 模块关系

```
┌─────────────────────────────────────────────────────────────┐
│                    HTTPSClientProcessor                      │
│  (客户端：发起请求、分配任务)                                 │
├─────────────────────────────────────────────────────────────┤
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              MessageProtocol                         │   │
│  │  (消息编码/解码、时间戳处理)                          │   │
│  │  ┌─────────────────────────────────────────────┐   │   │
│  │  │               Encoder                        │   │   │
│  │  │  ┌─────────────────┐ ┌──────────────────┐  │   │   │
│  │  │  │Compact32Encoder │ │TCPTimestampBuilder│  │   │   │
│  │  │  └─────────────────┘ └──────────────────┘  │   │   │
│  │  │  ┌─────────────────┐ ┌──────────────────┐  │   │   │
│  │  │  │NetworkParamsMgr │ │TimestampValidator│  │   │   │
│  │  │  └─────────────────┘ └──────────────────┘  │   │   │
│  │  └─────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │             HTTPSRequestHandler                      │   │
│  │  (服务器：接收任务、处理请求)                          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、消息协议 (message_protocol.py)

### 2.1 消息类型

```python
class MessageType(IntEnum):
    """消息类型枚举"""
    DISCOVERY = 1       # 节点发现
    HTTPS_TASK = 2      # HTTPS任务
    DATA_RETURN = 3     # 数据返回
    HEARTBEAT = 4       # 心跳
    ERROR = 5           # 错误
    TIMESTAMP_SYNC = 6  # 时间戳同步
```

### 2.2 消息格式

```
┌────────────────────────────────────────────────────────────┐
│                    消息格式                                 │
├─────────────┬─────────────┬────────────────────────────────┤
│ 类型 (4B)   │ 长度 (4B)   │ 消息体 (JSON)                  │
│ MessageType │ body长度    │ {data, _ts, _ts_info, ...}     │
└─────────────┴─────────────┴────────────────────────────────┘
```

### 2.3 MessageProtocol类

```python
class MessageProtocol:
    """消息协议处理器"""
    
    def __init__(self, node_id: str = ""):
        self.encoder = Compact32Encoder()
        self.timestamp_builder = TCPTimestampBuilder(self.encoder)
        self.params_manager = NetworkParamsManager()
        self.validator = TimestampValidator()
        self.node_id = node_id
```

#### 基本编码

```python
@staticmethod
def encode_message(msg_type: MessageType, data: Dict[str, Any]) -> bytes:
    """基本消息编码"""
    data_bytes = json.dumps(data).encode()
    return struct.pack('>II', msg_type, len(data_bytes)) + data_bytes
```

#### 带时间戳编码

```python
def encode_message_with_timestamp(self, 
                                msg_type: MessageType, 
                                data: Dict[str, Any],
                                total_hops: int = 2,
                                current_hop: int = 0,
                                fragment_index: int = 0) -> bytes:
    """
    编码消息并添加时间戳信息
    
    参数：
    - total_hops: 总跳数 (1-16)
    - current_hop: 当前跳数 (0-15)
    - fragment_index: 分片索引 (0-255)
    """
    # 获取时间戳参数
    timestamp_params = self.params_manager.get_timestamp_params(fragment_index)
    if timestamp_params:
        total_hops, current_hop, fragment_index = timestamp_params
    
    # 创建时间戳
    encoded_timestamp = self.encoder.encode(
        real_timestamp=int(time.time()),
        total_hops=total_hops,
        current_hop=current_hop,
        fragment_index=fragment_index
    )
    
    # 添加时间戳信息到数据
    data_with_ts = data.copy()
    data_with_ts.update({
        "_ts": encoded_timestamp,
        "_ts_info": {
            "total_hops": total_hops,
            "current_hop": current_hop,
            "fragment_index": fragment_index,
            "source": self.node_id
        }
    })
    
    return self.encode_message(msg_type, data_with_ts)
```

#### 消息解码

```python
def decode_message_body(self, body: bytes) -> Dict[str, Any]:
    """解码消息体，解析时间戳信息"""
    data = json.loads(body.decode())
    
    # 检查时间戳
    if "_ts" in data:
        encoded_timestamp = data["_ts"]
        
        # 验证时间戳
        if self.validator.is_plausible_timestamp(encoded_timestamp, self.encoder):
            # 解码时间戳
            ts_info = self.encoder.decode(encoded_timestamp)
            data["_ts_decoded"] = ts_info
            
            # 处理网络参数
            params_info = self.params_manager.process_incoming_timestamp(
                encoded_timestamp, self.encoder
            )
            if "error" not in params_info:
                data["_network_params"] = params_info
    
    return data
```

---

## 三、编码器模块 (encoder/)

### 3.1 Compact32Encoder - 32位紧凑编码器

这是整个编码系统的核心，在32位整数中编码时间戳、跳数和分片信息。

#### 编码结构

```
32位编码结构：
┌─────────────────────────────────────────────────────────────┐
│  位31-28  │  位27-24  │    位23-16    │      位15-0         │
├───────────┼───────────┼───────────────┼─────────────────────┤
│ 掩码/跳高 │ 分片/校验 │   混合编码    │   时间戳低位        │
│  (4位)    │  (4位)    │    (8位)      │     (16位)          │
└───────────┴───────────┴───────────────┴─────────────────────┘

混合编码位 (8位) 详细结构：
┌─────────────────────────────────────────────────────────────┐
│  位7-6   │    位5-2    │        位1-0                       │
├──────────┼─────────────┼────────────────────────────────────┤
│跳数低位  │  当前跳数   │  分片索引低位                       │
│  (2位)   │   (4位)     │    (2位)                           │
└──────────┴─────────────┴────────────────────────────────────┘
```

#### 编码实现

```python
class Compact32Encoder:
    VERSION = 0b0001  # 4位版本号
    
    def encode(self, 
               real_timestamp: int,
               total_hops: int,      # 1-16
               current_hop: int,     # 0-15
               fragment_index: int): # 0-255
        """
        编码为32位时间戳
        
        参数验证：
        - total_hops: 1-16
        - current_hop: 0-15 且 < total_hops
        - fragment_index: 0-255
        """
        # 参数范围限制
        total_hops = max(1, min(total_hops, 16))
        current_hop = max(0, min(current_hop, 15))
        fragment_index = max(0, min(fragment_index, 255))
        
        # 提取时间戳位
        ts_high = (real_timestamp >> 28) & 0xF
        ts_mid = (real_timestamp >> 16) & 0xFF
        ts_low = real_timestamp & 0xFFFF
        
        # 编码跳数
        total_hops_bits = total_hops - 1
        total_high = (total_hops_bits >> 2) & 0x3
        total_low = total_hops_bits & 0x3
        
        # 编码分片索引
        frag_high = (fragment_index >> 4) & 0xF
        frag_low = fragment_index & 0xF
        
        # 构造混合编码位
        mixed_bits = 0
        mixed_bits |= (total_low & 0x3) << 6
        mixed_bits |= (current_hop & 0xF) << 2
        mixed_bits |= (frag_low >> 2) & 0x3
        
        # 构造分片/校验位
        frag_check_bits = (frag_high << 4) | self.VERSION
        
        # 构造掩码/跳高位
        mask_hop_bits = ((ts_high >> 2) & 0x3) << 2 | (total_high & 0x3)
        
        # 组合32位
        encoded = 0
        encoded |= (mask_hop_bits & 0xF) << 28
        encoded |= (frag_check_bits & 0xF) << 24
        encoded |= (mixed_bits & 0xFF) << 16
        encoded |= ts_low & 0xFFFF
        
        return encoded
```

#### 解码实现

```python
def decode(self, encoded_timestamp: int):
    """解码32位时间戳"""
    # 提取字段
    mask_hop_bits = (encoded_timestamp >> 28) & 0xF
    frag_check_bits = (encoded_timestamp >> 24) & 0xF
    mixed_bits = (encoded_timestamp >> 16) & 0xFF
    ts_low = encoded_timestamp & 0xFFFF
    
    # 解码各部分
    time_mask = (mask_hop_bits >> 2) & 0x3
    total_high = mask_hop_bits & 0x3
    
    frag_high = frag_check_bits & 0xF
    version = frag_check_bits & 0x1
    
    total_low = (mixed_bits >> 6) & 0x3
    current_hop = (mixed_bits >> 2) & 0xF
    
    # 重组值
    total_hops = ((total_high << 2) | total_low) + 1
    fragment_index = (frag_high << 4) | ((mixed_bits & 0x3) << 2) | ((frag_check_bits >> 2) & 0x3)
    
    # 重建时间戳（近似）
    ts_high_reconstructed = (time_mask << 2) | ((mixed_bits >> 4) & 0x3)
    reconstructed_ts = (ts_high_reconstructed << 28) | ts_low
    
    return {
        'original_timestamp': reconstructed_ts,
        'total_hops': total_hops,
        'current_hop': current_hop,
        'fragment_index': fragment_index,
        'version': version,
        'raw_timestamp': encoded_timestamp
    }
```

#### 验证方法

```python
def validate(self, encoded_timestamp: int) -> bool:
    """验证编码时间戳的有效性"""
    try:
        info = self.decode(encoded_timestamp)
        
        # 检查版本
        if info['version'] != self.VERSION:
            return False
        
        # 检查跳数合理性
        if info['current_hop'] >= info['total_hops']:
            return False
        
        # 检查分片索引范围
        if info['fragment_index'] > 255:
            return False
        
        # 检查时间戳范围
        current_time = int(time.time())
        decoded_time = info['original_timestamp']
        if decoded_time < current_time - 31536000 or decoded_time > current_time + 3600:
            return False
        
        return True
    except:
        return False
```

### 3.2 TCPTimestampBuilder - TCP时间戳构建器

将编码后的时间戳嵌入TCP选项中。

#### TCP时间戳选项格式

```
TCP时间戳选项格式：
┌─────────────────────────────────────────────────────────────┐
│ Kind (1B) │ Length (1B) │    TSval (4B)    │    TSecr (4B) │
├───────────┼─────────────┼──────────────────┼───────────────┤
│    8      │    10/18    │ 32位编码时间戳   │  扩展信息     │
└───────────┴─────────────┴──────────────────┴───────────────┘
```

#### 基本选项构建

```python
def build_timestamp_option(self, 
                          total_hops: int,
                          current_hop: int,
                          fragment_index: int,
                          use_real_time: bool = True) -> bytes:
    """构建TCP时间戳选项"""
    real_ts = int(time.time()) if use_real_time else 0x5A5A5A5A
    
    # 编码时间戳
    encoded_ts = self.encoder.encode(
        real_timestamp=real_ts,
        total_hops=total_hops,
        current_hop=current_hop,
        fragment_index=fragment_index
    )
    
    # 构建TCP选项
    option_data = struct.pack('BBII', 
                             8,          # Kind: Timestamp
                             10,         # Length: 10 bytes
                             encoded_ts, # TSval
                             0)          # TSecr
    
    return option_data
```

#### 扩展选项构建

```python
def create_extended_option(self,
                          total_hops: int,
                          current_hop: int,
                          fragment_index: int,
                          session_id: int = 0,
                          extra_data: int = 0) -> bytes:
    """
    创建扩展时间戳选项
    
    TSecr字段存储：
    - 位31-24: 会话ID (8位)
    - 位23-16: 额外数据 (8位)
    - 位15-0: 校验和 (16位)
    """
    real_ts = int(time.time())
    
    # 编码TSval
    encoded_tsval = self.encoder.encode(
        real_timestamp=real_ts,
        total_hops=total_hops,
        current_hop=current_hop,
        fragment_index=fragment_index
    )
    
    # 构建TSecr
    session_bits = session_id & 0xFF
    extra_bits = extra_data & 0xFF
    checksum = ((session_bits << 8) | extra_bits) ^ 0x55AA
    tsecr = (session_bits << 24) | (extra_bits << 16) | (checksum & 0xFFFF)
    
    return struct.pack('BBII', 8, 18, encoded_tsval, tsecr)
```

### 3.3 NetworkParamsManager - 网络参数管理器

管理会话中的跳数和分片信息。

```python
class NetworkParamsManager:
    def __init__(self, max_hops: int = 16, max_fragments: int = 256):
        self.max_hops = max_hops
        self.max_fragments = max_fragments
        self.current_session = None
    
    class NetworkSession:
        """网络会话"""
        def __init__(self, session_id: str, total_hops: int, total_fragments: int):
            self.session_id = session_id
            self.total_hops = total_hops
            self.total_fragments = total_fragments
            self.current_hop = 0
            self.sent_fragments = set()
            self.received_fragments = set()
        
        def increment_hop(self) -> bool:
            """增加跳数"""
            if self.current_hop < self.total_hops - 1:
                self.current_hop += 1
                return True
            return False
        
        def mark_fragment_received(self, fragment_index: int):
            """标记分片已接收"""
            self.received_fragments.add(fragment_index)
```

#### 会话管理

```python
def create_session(self, session_id: str, 
                  total_hops: int, 
                  total_fragments: int) -> NetworkSession:
    """创建新会话"""
    total_hops = min(max(1, total_hops), self.max_hops)
    total_fragments = min(max(1, total_fragments), self.max_fragments)
    
    session = self.NetworkSession(session_id, total_hops, total_fragments)
    self.current_session = session
    return session

def get_timestamp_params(self, fragment_index: int) -> tuple:
    """获取时间戳编码参数"""
    if not self.current_session:
        return 4, 0, fragment_index % 256
    
    return (
        self.current_session.total_hops,
        self.current_session.current_hop,
        fragment_index % self.current_session.total_fragments
    )
```

### 3.4 TimestampValidator - 时间戳验证器

验证接收到的编码时间戳的真实性。

```python
class TimestampValidator:
    def __init__(self, max_clock_skew: int = 60):
        self.max_clock_skew = max_clock_skew
        self.recent_timestamps = []
        self.max_history = 1000
    
    def is_plausible_timestamp(self, encoded_timestamp: int, 
                              decoder: Compact32Encoder) -> bool:
        """检查时间戳是否合理"""
        try:
            info = decoder.decode(encoded_timestamp)
            
            # 1. 基本验证
            if not decoder.validate(encoded_timestamp):
                return False
            
            # 2. 时间合理性检查
            current_time = int(time.time())
            decoded_time = info['original_timestamp']
            time_diff = abs(current_time - decoded_time)
            
            if time_diff > self.max_clock_skew:
                if decoded_time < current_time - 31536000 or decoded_time > current_time + 3600:
                    return False
            
            # 3. 跳数合理性检查
            if info['current_hop'] >= info['total_hops']:
                return False
            
            # 4. 序列检查
            self.recent_timestamps.append({
                'timestamp': encoded_timestamp,
                'decoded_time': decoded_time,
                'current_hop': info['current_hop'],
                'fragment_index': info['fragment_index']
            })
            
            # 保持列表大小
            if len(self.recent_timestamps) > self.max_history:
                self.recent_timestamps.pop(0)
            
            return True
        except:
            return False
```

---

## 四、客户端处理器 (client.py)

### 4.1 HTTPSClientProcessor类

```python
class HTTPSClientProcessor:
    """HTTPS客户端处理器"""
    
    def __init__(self, node):
        self.node = node
        self.http_client = aiohttp.ClientSession()
        self.active_sessions: Dict[str, HTTPSRequestSession] = {}
        self.message_protocol = MessageProtocol(node.node_id)
```

### 4.2 请求处理流程

```python
async def request_https_url(self, url: str, use_peers: bool = True) -> Dict[str, Any]:
    """
    发起HTTPS请求
    
    流程：
    1. 创建会话
    2. 探测资源
    3. 选择处理模式（本地或分布式）
    4. 等待结果
    """
    # 创建会话
    session_id = self._generate_session_id(url)
    session = HTTPSRequestSession(session_id, url, self.node.node_id)
    self.active_sessions[session_id] = session
    
    # 探测资源
    resource_info = await self._probe_resource(url)
    
    # 选择处理模式
    if use_peers and self.node.peer_nodes:
        result = await self._distribute_to_peers(url, session, resource_info)
    else:
        result = await self._process_locally(url, session_id)
    
    del self.active_sessions[session_id]
    return result
```

### 4.3 分布式任务分配

```python
async def _distribute_to_peers(self, url: str, session: HTTPSRequestSession, 
                              resource_info: Dict[str, Any]) -> Dict[str, Any]:
    """分配给对等节点"""
    total_size = resource_info.get('content_length', 0)
    supports_range = resource_info.get('supports_range', False)
    
    # 选择对等节点
    selected_peers = self._select_peers(total_size)
    
    # 创建网络参数会话
    self.message_protocol.params_manager.create_session(
        session_id=session.session_id,
        total_hops=len(selected_peers) + 1,
        total_fragments=len(selected_peers)
    )
    
    # 分配任务
    if supports_range and total_size > 10240:
        await self._assign_range_tasks(url, session, total_size, selected_peers)
    else:
        await self._assign_full_tasks(url, session, len(selected_peers), selected_peers)
    
    return await session.wait_for_completion()
```

### 4.4 范围请求分配

```python
async def _assign_range_tasks(self, url: str, session: HTTPSRequestSession, 
                             total_size: int, peers: List[NodeInfo]):
    """分配范围任务"""
    ranges = self._split_ranges(total_size, len(peers))
    session.expected_tasks = len(ranges)
    
    tasks = []
    for i, peer in enumerate(peers):
        start, end = ranges[i]
        
        task_data = {
            "type": "range_request",
            "session_id": session.session_id,
            "url": url,
            "range_start": start,
            "range_end": end,
            "task_id": i,
            "source_node": self.node.node_id,
            "timestamp": time.time(),
            "fragment_index": i
        }
        
        # 编码消息（带时间戳）
        message_bytes = self.message_protocol.encode_message_with_timestamp(
            msg_type=MessageType.HTTPS_TASK,
            data=task_data,
            total_hops=len(peers) + 1,
            current_hop=0,
            fragment_index=i
        )
        
        tasks.append(self._send_encoded_task_to_peer(peer, message_bytes, session, i))
    
    await asyncio.gather(*tasks, return_exceptions=True)
```

---

## 五、服务器处理器 (server.py)

### 5.1 HTTPSRequestHandler类

```python
class HTTPSRequestHandler:
    """HTTPS请求处理器"""
    
    def __init__(self, node):
        self.node = node
        self.http_client = aiohttp.ClientSession()
        self.message_protocol = MessageProtocol(node.node_id)
```

### 5.2 处理编码任务

```python
async def handle_encoded_https_task(self, reader: asyncio.StreamReader, 
                                   writer: asyncio.StreamWriter):
    """处理编码的HTTPS任务"""
    # 读取消息头
    header = await reader.read(8)
    msg_type_int, length = struct.unpack('>II', header)
    msg_type = MessageType(msg_type_int)
    
    # 读取消息体
    body_bytes = await reader.read(length)
    
    # 解码消息
    task_data = self.message_protocol.decode_message_body(body_bytes)
    
    # 验证时间戳
    ts_valid = False
    if "_ts" in task_data:
        ts_valid = self.message_protocol.validate_and_update_network_params(
            task_data["_ts"],
            task_data.get("session_id", "")
        )
    
    # 发送确认
    writer.write(struct.pack('>I', 1))
    await writer.drain()
    
    # 处理任务
    task_type = task_data.get('type')
    if task_type == 'range_request':
        await self._process_range_request_with_timestamp(task_data, writer)
```

### 5.3 处理范围请求

```python
async def _process_range_request_with_timestamp(self, task_data: Dict[str, Any], 
                                               writer: asyncio.StreamWriter):
    """处理带时间戳的范围请求"""
    url = task_data['url']
    start = task_data['range_start']
    end = task_data['range_end']
    task_id = task_data.get('task_id', 0)
    
    # 发送范围请求
    headers = {'Range': f'bytes={start}-{end}'}
    
    async with self.http_client.get(url, headers=headers, ssl=False) as response:
        if response.status in (200, 206):
            data = await response.read()
            
            response_data = {
                "type": "range_response",
                "session_id": task_data['session_id'],
                "task_id": task_id,
                "status": "success",
                "data": base64.b64encode(data).decode(),
                "range": (start, start + len(data) - 1),
                "timestamp": time.time()
            }
            
            # 编码响应消息
            current_hop = task_data.get("_current_hop", 1)
            fragment_index = task_data.get("_fragment_index", task_id)
            
            message_bytes = self.message_protocol.encode_message_with_timestamp(
                msg_type=MessageType.DATA_RETURN,
                data=response_data,
                total_hops=4,
                current_hop=current_hop,
                fragment_index=fragment_index
            )
            
            writer.write(message_bytes)
            await writer.drain()
```

---

## 六、会话管理 (session.py)

### 6.1 HTTPSRequestSession类

```python
class HTTPSRequestSession:
    """HTTPS请求会话"""
    
    def __init__(self, session_id: str, url: str, source_node: str):
        self.session_id = session_id
        self.url = url
        self.source_node = source_node
        self.created_at = time.time()
        
        # 数据收集
        self.received_data: Dict[int, Dict] = {}
        self.expected_tasks = 0
        self.completed_tasks = 0
        
        # 同步
        self.completion_event = asyncio.Event()
        self.result_data: Optional[bytes] = None
        self.error: Optional[str] = None
```

### 6.2 结果收集与重组

```python
async def add_task_result(self, task_id: int, data: bytes, range_info: tuple):
    """添加任务结果"""
    self.received_data[task_id] = {
        "data": data,
        "range": range_info,
        "timestamp": time.time()
    }
    self.completed_tasks += 1
    
    # 检查是否完成
    if self.completed_tasks >= self.expected_tasks:
        self.result_data = self._reassemble_data()
        self.completion_event.set()

def _reassemble_data(self) -> bytes:
    """重组数据"""
    sorted_tasks = sorted(self.received_data.items(), key=lambda x: x[0])
    
    reassembled = bytearray()
    for task_id, task_data in sorted_tasks:
        reassembled.extend(task_data['data'])
    
    return bytes(reassembled)
```

### 6.3 等待完成

```python
async def wait_for_completion(self, timeout: int = 60) -> Dict[str, Any]:
    """等待完成"""
    try:
        await asyncio.wait_for(self.completion_event.wait(), timeout)
        
        if self.error:
            return {
                "status": "error",
                "error": self.error,
                "completed_tasks": self.completed_tasks,
                "expected_tasks": self.expected_tasks,
                "duration": time.time() - self.created_at
            }
        
        return {
            "status": "completed",
            "data": self.result_data,
            "total_tasks": self.expected_tasks,
            "completed_tasks": self.completed_tasks,
            "duration": time.time() - self.created_at
        }
    except asyncio.TimeoutError:
        return {
            "status": "timeout",
            "completed_tasks": self.completed_tasks,
            "expected_tasks": self.expected_tasks,
            "duration": time.time() - self.created_at
        }
```

---

## 七、类型定义 (types/)

### 7.1 数据类 (dataclasses.py)

```python
@dataclass
class NodeInfo:
    """节点信息"""
    node_id: str
    host: str
    port: int
    node_type: str = "D_NODE"
    last_seen: float = 0
    status: str = "offline"
    capabilities: Dict[str, Any] = field(default_factory=dict)
    reputation: int = 1000

@dataclass
class HTTPSRequest:
    """HTTPS请求"""
    url: str
    method: str = "GET"
    headers: Dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    timestamp: float = 0

@dataclass
class TaskAssignment:
    """任务分配"""
    task_id: int
    session_id: str
    url: str
    range_start: int = 0
    range_end: int = 0
    task_type: str = "full_request"
    source_node: str = ""
    timestamp: float = 0

@dataclass
class FragmentData:
    """分片数据"""
    session_id: str
    fragment_index: int
    total_fragments: int
    data: bytes
    range_info: Tuple[int, int] = (0, 0)
    checksum: str = ""
    timestamp: float = 0
```

### 7.2 枚举类型 (enums.py)

```python
class NodeType(Enum):
    """节点类型"""
    D_NODE = "D节点"
    U_NODE = "U节点"
    R_NODE = "R节点"

class FragmentPriority(Enum):
    """分片优先级"""
    HIGH = 3
    MEDIUM = 2
    LOW = 1
    BACKGROUND = 0

class RequestType(Enum):
    """请求类型"""
    HTTPS = "https"
    HTTP = "http"
    OTHER = "other"
```

---

## 八、使用示例

### 8.1 发起HTTPS请求

```python
from https.client import HTTPSClientProcessor

# 创建客户端
client = HTTPSClientProcessor(node)

# 发起请求
result = await client.request_https_url(
    "https://example.com",
    use_peers=True  # 使用分布式处理
)

if result["status"] == "completed":
    print(f"获取到 {len(result['data'])} 字节数据")
```

### 8.2 时间戳编码示例

```python
from https.encoder.compact32_encoder import Compact32Encoder

encoder = Compact32Encoder()

# 编码
encoded = encoder.encode(
    real_timestamp=int(time.time()),
    total_hops=5,
    current_hop=2,
    fragment_index=10
)

# 解码
info = encoder.decode(encoded)
print(f"跳数: {info['current_hop']}/{info['total_hops']}")
print(f"分片: {info['fragment_index']}")
```

### 8.3 TCP选项构建

```python
from https.encoder.tcp_timestamp_builder import TCPTimestampBuilder

builder = TCPTimestampBuilder()

# 构建基本选项
option = builder.build_timestamp_option(
    total_hops=4,
    current_hop=1,
    fragment_index=5
)

# 构建扩展选项
ext_option = builder.create_extended_option(
    total_hops=4,
    current_hop=1,
    fragment_index=5,
    session_id=123
)
```
