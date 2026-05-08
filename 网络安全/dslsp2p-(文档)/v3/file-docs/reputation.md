# `dslsp2p/reputation.py`

## 文件概述

信誉系统，精确移植自 i2pd 的 `RouterProfile` / `Profiling` 算法。包含 `PeerProfile`（i2pd 配置文件的全部字段）、`I2PDReputationCalculator`（`IsBad()` 精确翻译 + 连续评分扩展）、`PeerStats`（聚合统计）、`LocalReputation`（DslsP2P 集成外观）。

## 核心类

| 类 | 用途 |
|----|------|
| `PeerProfile` | 对等节点配置文件，记录隧道同意/拒绝/未回复数、可达性标记、副本标记等 |
| `PeerProfile.is_useful()` | i2pd `IsUseful()` 翻译 |
| `PeerProfile.is_always_declining()` | i2pd `IsAlwaysDeclining()`：从未同意且拒绝 >= 5 |
| `PeerProfile.is_low_participation_rate()` | 同意率 < 20% |
| `PeerProfile.is_low_reply_rate()` | 未回复数 > 10x(同意+拒绝+1) |
| `PeerProfile.record_tunnel_build_response(agreed)` | 记录隧道构建响应（同意/拒绝） |
| `I2PDReputationCalculator.is_bad(profile, global_success_rate)` | i2pd `IsBad()` 的异步精确翻译，返回 `(是否坏, 分数变化)` |
| `I2PDReputationCalculator.calculate_score(profile)` | DslsP2P 扩展：从 i2pd 信号导出 0-1000 连续评分 |
| `PeerStats` | 聚合统计（请求数、延迟、中继使用、成功率） |
| `LocalReputation` | DslsP2P 外观，管理所有节点信誉 |
| `LocalReputation.calculate_score(node_id)` | 完整评分：i2pd 算法 + 时间衰减 + 延迟加分 |
| `LocalReputation.is_bad(node_id)` | i2pd 精确 `IsBad()` 决策 |

## 关键流程

评分流程：`calculate_score()` → 硬惩罚（不可达/-200、重复/-300、最近拒绝/-150）→ 同意率评分（0-400）→ 回复率惩罚（0-(-200)）→ 连接加分（+200）→ 持续拒绝惩罚（-200）→ 概率抖动 → 时间衰减 → 延迟加分 → 限制在 [0,1000]

## 对外接口

**调用**: 无外部调用（纯计算）
**被调用**: `P2PNode.__init__()`、`RelayTable`(权重计算)
