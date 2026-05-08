# DslsP2P 总纲文档

## 1. 项目概述

DslsP2P 是一个**分布式匿名 P2P 通信系统**，专为高对抗网络环境设计。它允许用户通过一个多跳中继网络发出 HTTPS 请求，使得目标网站看到的是临时出口节点的 IP 而非用户的真实 IP，同时任何单点（中继节点）都无法同时知晓用户身份和通信内容。

**解决的问题：**
- 通信内容加密：端到端加密，中继节点不可解密
- 通信关系隐藏：盲转发使路径信息不完整
- 流量特征混淆：真实 HTTPS + 主动延迟 + 无效包注入 + 跳数随机化
- 单点信任消除：完全去中心化，无中心服务器、无 DNS、无 CA、无固定入口节点

## 2. 核心设计哲学

### 传输层闭环

只碰传输层，不碰应用层。控制信息（路由、会话、分片）编码在 QUIC Connection ID 或 TCP 时间戳中。中继节点永不解析或解密应用层负载。从传输层看，应用负载是透明的加密二进制数据。

### 流量即真实

不伪装，直接就是真实 QUIC/HTTPS 流量。任何伪装层都会引入可检测的指纹。标准 HTTPS 是互联网最大公约数，审查系统无法封锁。

### 节点不区分角色

同一节点在不同会话中可担任源节点、中继节点、出口节点。固定角色会被审查者锁定封锁。角色不固定让每个节点都可能成为临时出口，提高抗审查能力。

### 信任但验证

纯本地信誉，不全局广播。每个节点独立维护信用分。全局信誉系统容易被伪造；纯本地信誉让攻击者无法通过伪造高信誉吸引全网流量。

### 去中心化所有环节

无 DNS（通过 DHT 发现节点）、无 CA（自签名证书 + 公钥绑定）、无固定入口节点（任意节点均可通过 bootstrap 接入）。无单点故障或控制点。

## 3. 架构全景图

### 3.1 系统分层架构图

```mermaid
graph TB
    subgraph "应用支撑层"
        CLI["main.py<br/>CLI入口"]
        DISCOVERY["NodeDiscovery<br/>节点发现/Bootstrap"]
        PERF["PerformanceMonitor<br/>性能监控"]
    end

    subgraph "DHT层"
        NODE_ID["NodeID / NodeIdentity<br/>后量子身份<br/>(Dilithium+KYBER)"]
        ROUTING_TABLE["RoutingTable<br/>KBucket×160<br/>Kademlia路由表"]
        KADEMLIA["KademliaDHT<br/>α=3 迭代查找<br/>RPC处理器"]
        DHT_NODE["DHTNode<br/>维护循环<br/>心跳/刷新/清理/复制"]
        STORAGE["DHTStorage<br/>值存储/地址存储<br/>信誉/黑名单"]
        FLOODFILL["FloodfillTable<br/>FloodfillStorage<br/>高冗余存储"]
        FAMILY["FamilyManager<br/>Sybil防御"]
    end

    subgraph "通信层"
        MSG_PROTO["MessageProtocol<br/>控制消息编码<br/>[类型+长度+JSON]"]
        HTTPS_CLIENT["HTTPSClientProcessor<br/>URL探测→分片→<br/>中继链发送"]
        HTTPS_SERVER["HTTPSRequestHandler<br/>HTTP执行→加密<br/>→原路返回"]
        SESSION["HTTPSRequestSession<br/>分片收集·校验·重组"]
        ENCODER["Compact32Encoder<br/>TimestampValidator<br/>NetworkParamsManager"]
    end

    subgraph "传输层"
        QUIC["QUICTransport<br/>QUIC主信道<br/>RoutingHeader"]
        PACKET["BlindPacket<br/>序列化/反序列化"]
        RELAY["RelayTable<br/>加权路径选择<br/>LatencyTracker"]
        SENDER["BlindSender<br/>分片发送"]
        RECEIVER["BlindReceiver<br/>分片重组"]
        RATE_LIMIT["RateLimiter<br/>双维度令牌桶限流"]
        CONGESTION["CongestionTracker<br/>拥塞状态管理"]
        BANDWIDTH["BandwidthClass<br/>带宽等级权重"]
        DELAY["DelayManager<br/>主动随机延迟"]
        COVER["CoverTrafficGenerator<br/>无效包伪装"]
    end

    subgraph "支撑层"
        CONFIG["ConfigParser<br/>配置解析"]
        REPUTATION["LocalReputation<br/>i2pd信誉评分"]
    end

    CLI --> P2PNode
    P2PNode --> DISCOVERY
    P2PNode --> PERF

    P2PNode["P2PNode<br/>Orchestrator"] --> DHT_NODE
    P2PNode --> QUIC
    P2PNode --> RELAY
    P2PNode --> SENDER
    P2PNode --> RECEIVER
    P2PNode --> HTTPS_CLIENT
    P2PNode --> HTTPS_SERVER
    P2PNode --> RATE_LIMIT
    P2PNode --> CONGESTION
    P2PNode --> DELAY
    P2PNode --> COVER
    P2PNode --> REPUTATION
    P2PNode --> CONFIG

    DHT_NODE --> KADEMLIA
    DHT_NODE --> ROUTING_TABLE
    DHT_NODE --> STORAGE
    KADEMLIA --> FLOODFILL
    KADEMLIA --> FAMILY
    HTTP_CLIENT --> MSG_PROTO
    HTTPS_SERVER --> MSG_PROTO
    HTTPS_CLIENT --> SESSION
    HTTPS_CLIENT --> RELAY
    HTTPS_CLIENT --> SENDER
    HTTPS_SERVER --> QUIC
    SENDER --> QUIC
    SENDER --> PACKET
    RECEIVER --> PACKET
    QUIC --> DELAY
    RELAY --> BANDWIDTH
    RELAY --> CONGESTION
    RELAY --> REPUTATION
    ROUTING_TABLE --> NODE_ID
    STORAGE --> NODE_ID
    KADEMLIA --> NODE_ID
```

### 3.2 数据流全景图

```mermaid
graph LR
    subgraph "用户端"
        BROWSER["浏览器"] --> LOCAL_PROXY["本地代理节点<br/>(源节点)"]
    end

    subgraph "匿名网络"
        LOCAL_PROXY -->|"QUIC<br/>RoutingHeader"| RELAY1["中继节点1<br/>(仅知prev_hop)"]
        RELAY1 -->|"QUIC<br/>RoutingHeader"| RELAY2["中继节点2<br/>(仅知prev_hop)"]
        RELAY2 -->|"QUIC<br/>RoutingHeader"| EXIT["出口节点<br/>(终端跳)"]
    end

    subgraph "目标"
        EXIT -->|"标准HTTPS"| TARGET["目标网站<br/>看到出口IP"]
        TARGET -->|"标准HTTPS响应"| EXIT
    end

    subgraph "返回路径"
        EXIT -->|"DATA_RETURN<br/>原路返回"| RELAY2
        RELAY2 -->|"DATA_RETURN"| RELAY1
        RELAY1 -->|"DATA_RETURN"| LOCAL_PROXY
    end

    LOCAL_PROXY -->|"解密重组"| BROWSER
```

**各段协议类型：**
- 浏览器 → 本地代理：标准 HTTP (localhost)
- 本地代理 → 中继网络：QUIC 携带 RoutingHeader（传输层编码）
- 中继节点之间：QUIC 携带 RoutingHeader（传输层编码）
- 中继节点 → 出口节点：QUIC，终端跳触发 HTTP 执行
- 出口节点 → 目标网站：标准 HTTPS（TCP/TLS1.3）
- 返回路径全程：QUIC 携带 RoutingHeader（逆向）

### 3.3 盲转发路径图

```mermaid
graph LR
    subgraph "去程"
        SRC["源节点<br/>记录: url, session_id<br/>密钥, 路径配置"] -->|"QUIC 流"| R1["中继节点1<br/>记录: session_id → src_addr<br/>next_hop → R2<br/>prev_hop → src"]
        R1 -->|"QUIC 流"| R2["中继节点2<br/>(出口节点)<br/>记录: session_id → R1<br/>next_hop → TARGET<br/>prev_hop → R1"]
    end

    subgraph "目标"
        R2 -->|"HTTPS"| WEB["目标网站"]
    end

    subgraph "返回路径"
        WEB -->|"HTTPS 响应"| R2
        R2 -->|"QUIC 流<br/>session_id→R1"| R1
        R1 -->|"QUIC 流<br/>session_id→src"| SRC
    end

    note_SRC["源节点: 知道完整的url和配置<br/>但不知道谁在执行"]
    note_R1["中继1: 只知道上一跳和下一跳<br/>不知道完整路径"]
    note_R2["中继2(出口): 知道上一跳和最终URL<br/>但不知道真正的请求者"]
    note_WEB["目标网站: 只看到出口节点IP<br/>不知道真正的请求者"]

    SRC -.- note_SRC
    R1 -.- note_R1
    R2 -.- note_R2
    WEB -.- note_WEB
```

### 3.4 分片触发决策流程图

```mermaid
flowchart TD
    START(["收到HTTPS_TASK"]) --> GLOBAL_ON{全局分片开关开启？}
    GLOBAL_ON -->|否| NO_FRAG["不分片<br/>单路回传"]
    GLOBAL_ON -->|是| SESSION_ON{会话分片开关开启？}
    SESSION_ON -->|否| NO_FRAG
    SESSION_ON -->|是| STATELESS{请求是否无状态<br/>（纯GET/HEAD）？}
    STATELESS -->|否| NO_FRAG
    STATELESS -->|是| SIZE_CHECK{响应体积<br/>超过64KB阈值？}
    SIZE_CHECK -->|否| NO_FRAG
    SIZE_CHECK -->|是| RANGE_SUPPORT{目标服务器<br/>支持HTTP Range？}
    RANGE_SUPPORT -->|否| NO_FRAG
    RANGE_SUPPORT -->|是| FRAGMENT["触发分片<br/>并发获取所有Range分片<br/>独立加密返回"]
    FRAGMENT --> REASSEMBLE["源节点接收全部片段<br/>校验→解密→按Range重组"]
    NO_FRAG --> SINGLE["单块抓取<br/>一次性加密返回"]
```

### 3.5 混合加密流程图

```mermaid
flowchart TD
    subgraph "发送端（源节点）"
        PLAINTEXT["明文响应数据"] --> AES_ENC["AES-256-GCM 加密"]
        KYBER_ENCAP["KYBER-768 Encapsulate<br/>使用接收方KYBER公钥"] --> SHARED_SECRET["shared_secret"]
        SHARED_SECRET --> AES_ENC
        AES_ENC --> CIPHERTEXT["密文"]
        KYBER_ENCAP --> KYBER_CT["KYBER密文"]
        CIPHERTEXT --> ASSEMBLE["组装加密包<br/>[kyber_ct_len][kyber_ct]<br/>[nonce][tag][ciphertext]"]
    end

    subgraph "中继节点"
        RELAY_PKT["收到加密包"] --> READ_CID["读QUIC Connection ID"]
        READ_CID --> MODIFY_CID["改Connection ID"]
        MODIFY_CID --> FORWARD["转发（不碰负载）"]
    end

    subgraph "接收端（目标节点）"
        RECV_PKT["收到加密包"] --> PARSE["解析格式"]
        PARSE --> KYBER_DECAP["KYBER-768 Decapsulate<br/>使用本地KYBER私钥"]
        KYBER_DECAP --> SHARED_SECRET2["shared_secret"]
        SHARED_SECRET2 --> AES_DEC["AES-256-GCM 解密"]
        PARSE --> AES_DEC
        AES_DEC --> PLAINTEXT2["还原明文"]
    end
```

### 3.6 会话参数闭环恢复图

```mermaid
flowchart TD
    START(["会话参数丢失"]) --> DHT_QUERY["查询DHT<br/>iterative_find_value"]
    DHT_QUERY --> FOUND{在DHT中找到<br/>历史存储？}
    FOUND -->|否| FAILED["无法恢复<br/>创建新会话"]
    FOUND -->|是| GET_ADDR["获取 EncryptedAddress"]
    GET_ADDR --> DECRYPT["使用本地KYBER私钥解密<br/>encrypt_address()"]
    DECRYPT --> VERIFY{"验签通过？<br/>verify_signed_address()"}
    VERIFY -->|否| FAILED
    VERIFY -->|是| EXTRACT["提取会话参数<br/>(跳数/分片配置/时间戳)"]
    EXTRACT --> RECONSTRUCT["重建session<br/>NetworkParamsManager"]
    RECONSTRUCT --> RESUME["继续通信<br/>使用恢复的会话参数"]
```

### 3.7 去中心化架构全景图

```mermaid
graph TB
    subgraph "公网端口节点（骨干中继网络）"
        PUB1["公网节点 A<br/>IP: 203.0.113.1:8888"]
        PUB2["公网节点 B<br/>IP: 203.0.113.2:8888"]
        PUB3["公网节点 C<br/>IP: 203.0.113.3:8888"]
        PUB4["公网节点 D<br/>IP: 203.0.113.4:8888"]
    end

    subgraph "内网节点（通过公网节点接入）"
        INT1["内网节点 X<br/>192.168.1.5"]
        INT2["内网节点 Y<br/>10.0.0.8"]
        INT3["内网节点 Z<br/>172.16.0.3"]
    end

    subgraph "DHT层覆盖"
        DHT["Kademlia DHT 层<br/>(覆盖在所有节点之上)"]
    end

    subgraph "去中心化基础设施"
        NO_CA["无CA<br/>自签名证书+公钥绑定"]
        NO_DNS["无DNS<br/>DHT节点发现"]
        NO_ENTRY["无固定入口<br/>任意节点可bootstrap"]
        NO_CENTER["无中心服务器"]
    end

    PUB1 <-->|QUIC| PUB2
    PUB2 <-->|QUIC| PUB3
    PUB3 <-->|QUIC| PUB4
    PUB1 <-->|QUIC| PUB4
    PUB2 <-->|QUIC| PUB4

    INT1 -->|"通过bootstrap连接"| PUB1
    INT1 -->|"通过bootstrap连接"| PUB2
    INT2 -->|"通过bootstrap连接"| PUB3
    INT3 -->|"通过bootstrap连接"| PUB4

    DHT -.-> PUB1
    DHT -.-> PUB2
    DHT -.-> PUB3
    DHT -.-> PUB4
    DHT -.-> INT1
    DHT -.-> INT2
    DHT -.-> INT3

    NO_CA -.->|设计原则| DHT
    NO_DNS -.->|设计原则| DHT
    NO_ENTRY -.->|设计原则| DHT
    NO_CENTER -.->|设计原则| DHT
```

## 4. 关键设计决策及理由

### 决策一：为什么用 QUIC 而非 TCP 作为主信道

**决定：** 首选 QUIC，备用 HTTPS over TCP。

**理由：**
- QUIC Connection ID 长度可变且端到端有效，是完美的隐蔽信道载体。路由信息被编码在 CID 中，中继节点只需读取 CID 即可决定转发，不需解析 payload
- 完全用户态实现，无内核依赖，便于集成和定制
- 0-RTT 握手和连接迁移天然支持低延迟和高移动性

### 决策二：为什么用盲转发而非洋葱路由

**决定：** 盲转发，逐跳独立决策。

**理由：**
- 洋葱路由需要源端预先规划整条路径，有中心化倾向。分层加解密导致每跳延迟累积
- 盲转发中每个节点只知道上一跳和下一跳，路径是自然形成的而非预定的
- 每跳处理开销从洋葱路由的毫秒级降到微秒级（只做路由表查找 + 连接转发，不做加解密）
- 路径可以动态变化，中继节点无法判断自己是第几跳

### 决策三：为什么直接用抗量子密码

**决定：** 直接使用 CRYSTALS-Dilithium-3 (ML-DSA-65) 签名 + CRYSTALS-KYBER-768 (ML-KEM-768) 密钥封装，不引入 RSA。

**理由：**
- 新项目无历史包袱，一步到位抗量子
- 避免未来量子威胁导致硬分叉 / 全量迁移
- KYBER 的 KEM 机制天然适合密钥交换，比 RSA-OAEP 更高效
- Dilithium 签名比 RSA 更紧凑（对于安全等级，公钥和签名更小）

### 决策四：为什么分片按需触发而非默认开启

**决定：** 默认关闭，满足条件时自动触发。

**理由：**
- 大多数 Web 访问（API 调用、小页面）不需要分片
- 分片增加延迟不确定性（需要并发多个 Range 请求）
- 只有大文件（>64KB）的无状态访问才真正受益于分片并行传输

### 决策五：为什么节点角色不固定

**决定：** 不区分固定身份（公网节点/内网节点角色动态分配）。

**理由：**
- 固定角色会被审查者锁定封锁
- 角色不固定让每个节点都可能是临时出口，提高抗审查能力
- 同一节点在不同会话中可分别担任源、中继、出口角色

### 决策六：为什么信誉系统纯本地

**决定：** 每个节点独立维护，不广播不交换。

**理由：**
- 全局信誉系统容易被攻击者伪造（Sybil 攻击）
- 纯本地信誉让攻击者无法通过伪造高信誉来吸引全网流量
- 结合 Router Family 机制防御大规模 Sybil

### 决策七：为什么流量的最终形态是真实 HTTPS

**决定：** 直接采用标准 QUIC/HTTPS，不加伪装层。

**理由：**
- 任何伪装层都会引入可检测的协议指纹
- 标准 HTTPS 是互联网最大公约数，审查系统无法在不造成附带损害的前提下封锁 HTTPS
- 中继节点发送的是真正的 QUIC 流量，出口节点执行的是真正的 HTTPS 请求

## 5. 与其他匿名网络的对比

| 对比维度 | DslsP2P | Tor | I2P | Nym |
|---------|---------|-----|-----|-----|
| **路由机制** | 盲转发，逐跳独立决策 | 洋葱路由，源端规划整条路径 | 大蒜路由，双向隧道 | 混合网 (Mixnet)，包重排序 + 延迟 |
| **操作层级** | 传输层（QUIC Connection ID 编码路由） | 应用层（SOCKS 代理） | 传输层（NTCP2/SSU2） | 应用层（Sphinx 包格式） |
| **传输协议** | QUIC（主）+ HTTPS（备） | TCP | NTCP2/SSU2 (TCP/UDP) | TCP/WSS |
| **基础设施** | 无中心，任意节点可 bootstrap | 目录服务器（固定 9 个） | 无中心，种子节点和 floodfill | 验证节点 + 混合层节点 |
| **密码学** | Dilithium-3 + KYBER-768 + AES-256-GCM（抗量子） | RSA-2048 + AES-128 + SHA-1（非抗量子） | RSA + ElGamal + AES | X25519 + AES-128-SIV + BLS |
| **延迟** | 低（直接转发，无层层解密） | 中（3跳洋葱解密延迟） | 中（大蒜隧道双向建立） | 高（Mixnet 故意引入延迟和重排序） |
| **单流吞吐** | 高（直接 QUIC 流穿透） | 中（Tor 节点多路复用瓶颈） | 中（I2P 隧道带宽限制） | 低（Mixnet 包分片/重组开销） |
| **多流聚合** | QUIC 连接复用（天然支持） | 单个 TLS 连接复用 | SSU2 多路复用 | 不支持 |
| **节点角色** | 动态（同一节点在不同会话中角色可变） | 固定（中继/出口/守卫） | 动态（隧道参与方） | 固定（混合节点/网关） |
| **流量形态** | 真实 HTTPS/QUIC | TLS 流量 | I2P 协议（NTCP2/SSU2） | Sphinx 格式包 |

## 6. 安全模型与威胁模型

### 保护范围

| 保护项 | 机制 | 实现方式 |
|--------|------|---------|
| **通信内容** | 端到端加密 | KYBER-768 + AES-256-GCM 混合加密，中继节点持有的只是加密负载 |
| **通信关系** | 盲转发 | 每个中继节点只知道上一跳和下一跳，无法知道完整的通信链路 |
| **流量特征** | 多层混淆 | 真实 HTTPS 流量形态 + 主动随机延迟 + 无效数据包注入 + 跳数随机化 |
| **节点身份** | 公钥绑定 | NodeID = SHA-512(Dilithium 公钥)[:20]，无中心化身份绑定 |

### 不在保护范围

| 不保护项 | 说明 |
|---------|------|
| 终端设备安全 | 如果用户设备已被植入木马或键盘记录器，系统无法保护 |
| 用户现实身份 | 无法防御通过社交工程等其他渠道暴露用户真实身份 |
| 全局端到端确认攻击 | 攻击者已同时控制入口和出口节点，并能进行精确的流量脉冲匹配分析。这是所有匿名网络的共性问题 |

### 主要威胁及应对

| 威胁 | 应对措施 |
|------|---------|
| **流量识别** | 系统不引入任何自定义协议指纹。所有网络流量都是标准 QUIC/HTTPS 格式。出口节点执行真实 HTTPS 请求，中继节点转发完全保形 |
| **时序关联分析** | `DelayManager` 在转发时注入随机延迟（50-300ms 可配），模糊入站和出站事件的时序相关性。延迟值在每个节点独立随机生成 |
| **流量指纹分析** | `CoverTrafficGenerator` 以随机间隔发送无效数据包。覆盖包与真实包结构完全相同，终端跳静默丢弃。中继无法区分真实流量和覆盖流量 |
| **跳数指纹** | 路径长度随机化。同一源节点对不同请求可能使用不同跳数配置。覆盖流量的跳数也独立随机 |
| **Sybil 攻击** | 纯本地信誉系统（伪造信誉无效）+ Router Family 检测（同一 family 的节点在路由选择中不会同时出现，防止单一运营者控制网络） |
| **量子计算** | 直接使用 NIST 标准化的 Dilithium-3 (ML-DSA-65) 签名和 KYBER-768 (ML-KEM-768) 密钥封装。不引入任何经典公钥密码 |
| **节点渗透** | 无固定出口节点机制。每次请求的出口节点从中继表动态选择。即使单个出口节点被渗透，也只能看到临时发出的请求，无法定位真正的请求者 |
