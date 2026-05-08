量化投研多代理系统 - 技术规格说明书

版本：1.0.0
目标：构建一套模块化、可扩展、支持多源数据与多代理AI辩论的量化投研与报告生成系统
适用对象：具备计算机背景但缺乏金融领域知识的开发者

---

1. 项目概述

本系统旨在提供端到端的自动化投研流程，核心能力包括：

· 多源数据采集：行情、基本面、新闻、另类数据
· 因子计算引擎：覆盖技术面、基本面、情绪面因子
· 多代理AI辩论决策：基于本地LLM的多角色对抗生成最终投资建议
· 风险管理与仓位计算：动态止损、凯利公式、VaR
· 事件驱动回测引擎：精确模拟交易成本与滑点
· 高质量报告输出：PDF格式，包含图表、指标、辩论记录与最终建议

---

2. 系统总体架构

```
┌────────────────────────────────────────────────────────────────┐
│                        Scheduler Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ Cron Triggers│  │ Event Watcher│  │ Webhook Listener│      │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────┐
│                         Core Engine                            │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐   │
│  │   DataHub      │  │  FactorLibrary │  │  AlphaEngine   │   │
│  │ (数据中枢)     │  │ (因子库)       │  │ (信号生成)     │   │
│  └────────────────┘  └────────────────┘  └────────────────┘   │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐   │
│  │  RiskManager   │  │  PortfolioMgr  │  │  OrderExecutor │   │
│  │ (风险管理)     │  │ (组合管理)     │  │ (模拟下单)     │   │
│  └────────────────┘  └────────────────┘  └────────────────┘   │
└────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────┐
│                   Multi-Agent Debate Layer                     │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌─────────┐  │
│  │Bull Agent  │  │Bear Agent  │  │Macro Agent │  │Tech Agent│ │
│  └────────────┘  └────────────┘  └────────────┘  └─────────┘  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │              Consensus Aggregator (共识合成器)         │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────┐
│                     Backtest & Reporting                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐   │
│  │  BacktestEngine│  │  Performance   │  │  PDFComposer   │   │
│  │ (事件驱动回测) │  │  Analytics     │  │ (报告生成器)   │   │
│  └────────────────┘  └────────────────┘  └────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

---

3. 模块详细设计

3.1 数据中枢 (DataHub)

功能职责

· 统一数据接口，屏蔽底层数据源差异
· 支持数据缓存（本地 Parquet / SQLite）
· 支持实时数据流（WebSocket）
· 自动处理复权、对齐、缺失值填充

数据源清单

数据源 类型 用途 是否需要API Key
yfinance 美股行情 历史OHLCV、基本面 否
Finnhub 美股新闻/情绪 实时新闻、情感分 是（免费）
AKShare A股/港股 行情、财报、资金流 否
Alpha Vantage 全球市场 外汇、加密货币 是（免费）
Tushare Pro A股深度数据 龙虎榜、限售股 是（需积分）
NewsAPI 通用新闻 备用新闻源 是（免费有限）
Reddit API 另类数据 WSB论坛热度 是
SEC EDGAR 美股财报 原始财务数据 否

接口定义

```python
class DataProvider(ABC):
    @abstractmethod
    def get_bars(self, symbol: str, start: str, end: str, freq: str) -> pd.DataFrame:
        """获取K线数据"""
        pass

    @abstractmethod
    def get_realtime(self, symbol: str) -> Dict[str, Any]:
        """获取实时报价"""
        pass

    @abstractmethod
    def get_news(self, symbol: str, limit: int, since: datetime) -> List[NewsItem]:
        """获取相关新闻"""
        pass

    @abstractmethod
    def get_fundamentals(self, symbol: str) -> FundamentalData:
        """获取基本面数据"""
        pass

class DataHub:
    def register_provider(self, name: str, provider: DataProvider): ...
    def get(self, data_type: str, **params) -> Any: ...
    def subscribe_realtime(self, symbols: List[str], callback: Callable): ...
```

缓存策略

· 历史K线：按 symbol_freq.parquet 分片存储，增量更新
· 基本面数据：每日更新，有效期24h
· 新闻：按时间戳索引，保留最近30天

---

3.2 因子库 (FactorLibrary)

功能职责

· 因子注册与管理
· 因子计算（向量化、逐行模式）
· 因子标准化（去极值、中性化、标准化）
· 因子有效性检验（IC、IR、分层回测）

因子分类

类别 因子示例 计算方式
量价因子 MA、MACD、RSI、布林带、ATR、OBV TA-Lib / 向量化
动量因子 过去N日收益率、均线距离 向量化
波动率因子 历史波动率、ATR比率 向量化
成交量因子 量比、成交量加权价格 向量化
基本面因子 PE、PB、ROE、营收增长率 定期解析
情绪因子 新闻情感分、社交媒体提及量 外部API
另类因子 期权PCR、空头净额变化 专用爬虫

接口定义

```python
class Factor(ABC):
    name: str
    category: str
    freq: str  # '1d', '1h'
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        pass

class FactorLibrary:
    def register(self, factor: Factor): ...
    def compute_all(self, symbol: str, date_range: Tuple) -> pd.DataFrame: ...
    def neutralize(self, factor_df: pd.DataFrame, risk_factors: List[str]) -> pd.DataFrame: ...
```

因子存储

· 因子值存储为 HDF5 格式，按日期分区
· 元数据记录在 SQLite 中：factors_meta 表

---

3.3 信号生成引擎 (AlphaEngine)

功能职责

· 因子加权合成（静态权重、IC加权、机器学习权重）
· 信号生成（买入、卖出、持有）
· 信号过滤（交易成本、流动性约束）

合成方法

方法 描述
等权加权 各因子归一化后等权加总
IC加权 按过去N期IC均值分配权重
XGBoost 训练模型预测未来收益概率
动态阈值 根据市场状态调整信号触发阈值

接口定义

```python
class AlphaModel(ABC):
    @abstractmethod
    def predict(self, factor_df: pd.DataFrame) -> pd.Series:  # 返回 -1 到 1 的分数
        pass

class AlphaEngine:
    def set_model(self, model: AlphaModel): ...
    def generate_signals(self, universe: List[str], date: datetime) -> Dict[str, Signal]:
        # Signal = {direction, strength, confidence}
        ...
```

---

3.4 多代理辩论层 (Multi-Agent Debate)

功能职责

· 定义多个角色代理（乐观、悲观、宏观、技术）
· 组织多轮辩论
· 联网核查数据（可选）
· 共识合成与最终决策输出

代理配置

```yaml
agents:
  - name: "BullAnalyst"
    role: "激进的买方研究员，寻找一切买入理由"
    model: "qwen2.5:7b"
    temperature: 0.7
    
  - name: "BearRiskManager"
    role: "严格的风控总监，质疑所有乐观假设"
    model: "mychen76/Fin-R1"
    temperature: 0.3
    
  - name: "MacroEconomist"
    role: "宏观经济学家，关注利率、通胀、地缘风险"
    model: "qwen2.5:7b"
    temperature: 0.5

debate_rounds: 3
enable_web_search: true   # 允许代理联网查证数据
```

辩论流程

1. 信息准备：汇总技术指标快照、近期新闻、基本面数据
2. 第一轮：各代理独立输出初始观点
3. 第二轮：代理之间互相质询（指定对手）
4. 第三轮：代理修正观点并给出最终建议
5. 共识合成：投票或加权平均，输出最终动作（BUY/SELL/HOLD）及置信度

接口定义

```python
class DebateAgent:
    def __init__(self, name: str, system_prompt: str, model: str): ...
    def ask(self, context: str, previous_messages: List[Message]) -> str: ...

class DebateOrchestrator:
    def run_debate(self, context: DebateContext) -> DebateResult:
        # context 包含：symbol, tech_data, news, fundamentals
        ...
```

---

3.5 风险管理模块 (RiskManager)

功能职责

· 仓位计算（凯利公式、风险平价）
· 止损/止盈规则
· VaR / CVaR 估计
· 组合压力测试

规则示例

规则类型 参数 动作
固定止损 -8% 市价卖出
移动止损 从最高点回撤5% 卖出
凯利仓位 胜率60%，盈亏比2:1 建议仓位20%
最大回撤控制 组合回撤>15% 暂停开仓

接口定义

```python
class RiskManager:
    def calculate_position_size(self, capital: float, signal: Signal, volatility: float) -> float:
        # 返回建议买入金额
        pass

    def check_stop_loss(self, entry_price: float, current_price: float, rule: str) -> bool:
        pass

    def portfolio_var(self, holdings: Portfolio, confidence: float = 0.95) -> float:
        pass
```

---

3.6 回测引擎 (BacktestEngine)

功能职责

· 事件驱动回测
· 精确撮合（支持限价单、市价单）
· 滑点与手续费模型
· 多标的、多周期回测
· 绩效报告（年化收益、夏普比率、最大回撤、胜率等）

架构设计

```
Event Loop:
    while has_data:
        update_market_data()
        process_portfolio_updates()
        generate_signals()
        match_orders()
        record_equity()
```

接口定义

```python
class BacktestEngine:
    def set_initial_capital(self, capital: float): ...
    def set_slippage(self, model: SlippageModel): ...
    def set_commission(self, model: CommissionModel): ...
    def run(self, strategy: Strategy, data: DataFeed) -> BacktestResult: ...

class BacktestResult:
    equity_curve: pd.Series
    trades: pd.DataFrame
    metrics: Dict[str, float]
    def plot(self): ...
```

---

3.7 报告生成系统 (PDFComposer)

功能职责

· 生成专业级PDF报告
· 内嵌图表（K线图、指标图、权益曲线、相关性热力图）
· 多语言支持（中/英）
· 模板可定制

报告章节

1. 摘要：投资建议、置信度、关键理由
2. 市场概览：价格走势、成交量、波动率
3. 技术分析：多周期指标解读、支撑阻力位
4. 基本面快照：估值、盈利能力、成长性
5. 新闻情绪分析：近期要闻与情感得分
6. 多代理辩论记录：各代理发言与修正过程
7. 风险提示：潜在下行风险、止损位
8. 免责声明

图表规格

图表类型 包含内容
主K线图 收盘价线、MA5/20/60、布林带、成交量柱
指标副图 MACD、RSI、KDJ
相关性热力图 所选标的与板块/指数的相关性
权益曲线 回测期间净值走势

接口定义

```python
class PDFReport:
    def add_cover_page(self, title: str, date: str): ...
    def add_section(self, heading: str, content: str): ...
    def add_chart(self, figure: plt.Figure, caption: str): ...
    def add_table(self, df: pd.DataFrame, title: str): ...
    def save(self, filename: str): ...
```

---

4. 数据流设计

4.1 主流程时序图

```
用户/调度器 → DataHub → FactorLibrary → AlphaEngine → DebateOrchestrator → RiskManager → (可选)BacktestEngine → PDFComposer → 报告文件
```

4.2 实时模式数据流

```
WebSocket行情 → DataHub → 内存缓存 → AlphaEngine(实时因子) → 信号 → 通知/日志
```

---

5. API 接口规范（RESTful 可选）

若需对外提供服务，设计以下端点：

端点 方法 描述
/api/v1/analyze POST 对指定股票进行全面分析并返回报告ID
/api/v1/report/{id} GET 下载PDF报告
/api/v1/backtest POST 提交回测任务
/api/v1/signals GET 获取实时交易信号列表
/api/v1/factors/{symbol} GET 获取最新因子值

---

6. 配置文件示例 (config.yaml)

```yaml
system:
  mode: "full"  # full / backtest / signal_only
  language: "zh"
  output_dir: "./output"

data:
  providers:
    - name: "finnhub"
      enabled: true
      api_key: "${FINNHUB_KEY}"
    - name: "yfinance"
      enabled: true
    - name: "akshare"
      enabled: true
  cache:
    type: "parquet"
    path: "./data_cache"
    expire_days: 7

factors:
  universe: ["AAPL", "MSFT", "GOOGL"]
  enabled_categories: ["technical", "sentiment", "fundamental"]

ai:
  provider: "ollama"  # ollama / openai
  base_url: "http://localhost:11434"
  default_model: "qwen2.5:7b"
  debate:
    rounds: 3
    agents: ["bull", "bear", "macro"]

backtest:
  initial_capital: 100000
  start_date: "2023-01-01"
  end_date: "2024-12-31"
  benchmark: "SPY"

report:
  template: "professional"
  include_debate_log: true
  chart_dpi: 150
```

---

7. 扩展指南

7.1 添加新数据源

1. 实现 DataProvider 抽象类
2. 在 DataHub 中注册
3. 更新配置文件

7.2 添加新因子

1. 继承 Factor 类并实现 calculate
2. 使用 @FactorLibrary.register 装饰器自动注册
3. 在因子库中定义分类与元数据

7.3 添加新代理角色

1. 在配置文件的 agents 下新增条目
2. 定义角色提示词
3. 辩论编排器会自动加载

7.4 更换AI后端

支持任何兼容 OpenAI API 格式的服务：

· Ollama
· vLLM
· LocalAI
· 云端API（OpenAI、通义千问、文心一言）

只需修改 base_url 和 api_key。

---

8. 技术栈推荐

组件 推荐方案 说明
语言 Python 3.10+ 生态丰富
数据处理 pandas, numpy, polars 高性能
技术指标 TA-Lib, pandas_ta 两者可互补
机器学习 scikit-learn, XGBoost 因子挖掘
本地LLM Ollama + Qwen/Fin-R1 免费、私有
图表绘制 matplotlib, seaborn, plotly 静态+交互
PDF生成 ReportLab / WeasyPrint / fpdf2 中文支持需处理
回测框架 自研事件驱动 或 Backtrader 控制力与易用性权衡
任务调度 APScheduler / Celery 定时与分布式
Web服务 FastAPI 异步、自动文档

---

9. 部署建议

· 开发环境：本地 Python 虚拟环境 + Ollama Desktop
· 生产环境：Docker Compose 编排（包含 Ollama 容器）
· 定时任务：Cron 或 Airflow
· 数据持久化：挂载卷存储缓存数据与报告

---

10. 总结

本技术规格说明书定义了一套生产级量化投研多代理系统所需的所有核心模块、接口与数据流。开发者可按照此设计逐步实现，由于各模块高度解耦，支持分阶段开发：

1. 第一阶段：实现 DataHub + 基础因子计算 + 简单报告
2. 第二阶段：加入多代理辩论层
3. 第三阶段：完善回测引擎与风险管理
4. 第四阶段：Web服务与调度自动化

该架构已预留足够扩展性，可适应未来新增数据源、因子模型或AI能力的演进。