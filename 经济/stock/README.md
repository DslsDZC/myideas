# 量化投研多代理系统

基于多源数据和AI辩论的量化投资分析系统。

## 项目概述

这是一个模块化、可扩展的量化投研系统，支持多源数据采集、因子计算、AI多代理辩论决策、风险管理、回测和报告生成。

## 核心功能

- 多源数据采集：行情、基本面、新闻数据
- 因子计算引擎：技术面、基本面、情绪面因子
- AI多代理辩论：模拟乐观、悲观、宏观等角色的投资建议
- 风险管理与仓位计算：动态止损、凯利公式、VaR
- 事件驱动回测引擎：精确模拟交易成本与滑点
- 高质量PDF报告输出

## 系统架构

```
Scheduler Layer
    ↓
Core Engine (DataHub, FactorLibrary, AlphaEngine, RiskManager, PortfolioMgr, OrderExecutor)
    ↓
Multi-Agent Debate Layer (Bull, Bear, Macro, Tech Agents)
    ↓
Backtest & Reporting (BacktestEngine, PDFComposer)
```

## 安装

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据源

在 `config.yaml` 中配置数据源：

```yaml
data:
  providers:
    - name: "yfinance"
      enabled: true
    - name: "akshare"
      enabled: true
    - name: "finnhub"
      enabled: true
      api_key: "${FINNHUB_KEY}"
```

## 使用方法

### 基本分析

```bash
python src/main.py --symbol AAPL --date 2024-01-15
```

### 运行回测

```bash
python src/main.py --symbol AAPL --backtest --universe AAPL MSFT GOOGL
```

### 自定义配置

```bash
python src/main.py --symbol TSLA --config custom_config.yaml
```

## 项目结构

```
stock/
├── src/
│   ├── data/              # 数据层
│   │   ├── providers.py   # 数据提供者抽象基类
│   │   ├── yfinance_provider.py   # YFinance数据提供者
│   │   ├── akshare_provider.py    # AKShare数据提供者
│   │   └── finnhub_provider.py    # Finnhub数据提供者
│   │   └── datadb.py      # 数据中枢DataHub
│   ├── factors/           # 因子层
│   │   └── factor_library.py      # 因子库
│   ├── core/              # 核心引擎层
│   │   ├── alpha_engine.py         # 信号生成引擎
│   │   ├── risk_manager.py         # 风险管理模块
│   │   └── ai_debate.py            # AI辩论层
│   ├── backtest/          # 回测层
│   │   └── backtest_engine.py      # 回测引擎
│   └── reporting/         # 报告层
│       └── pdf_composer.py         # PDF报告生成器
├── config.yaml            # 配置文件
├── requirements.txt       # 依赖列表
├── output/                # 输出目录
│   └── reports/
└── logs/                  # 日志目录
```

## 配置说明

### 全局配置

```yaml
system:
  mode: "full"              # full / backtest / signal_only
  language: "zh"
  output_dir: "./output"

data:
  providers:                # 数据源配置
    - name: "yfinance"
      enabled: true
    - name: "akshare"
      enabled: true
    - name: "finnhub"
      enabled: true
      api_key: "${FINNHUB_KEY}"

factors:
  universe: ["AAPL", "MSFT", "GOOGL"]
  enabled_categories: ["technical", "sentiment", "fundamental"]

backtest:
  initial_capital: 100000
  start_date: "2023-01-01"
  end_date: "2024-12-31"
  commission_rate: 0.001
  slippage_rate: 0.001

report:
  template: "professional"
  chart_dpi: 150
```

## 核心模块说明

### 1. 数据中枢 (DataHub)

统一数据接口，支持多数据源切换和缓存策略。

### 2. 因子库 (FactorLibrary)

- 技术因子：MA, MACD, RSI, 布林带等
- 基本面因子：PE, PB, ROE, 营收增长率等
- 情绪因子：新闻情感分、社交媒体提及量等

### 3. 信号生成引擎 (AlphaEngine)

- 等权加权模型
- IC加权模型
- XGBoost机器学习模型
- 规则模型

### 4. AI辩论层

- BullAgent：乐观分析师
- BearAgent：悲观风险管理者
- MacroAgent：宏观经济学家

### 5. 风险管理

- 凯利公式仓位计算
- 固定止损/移动止损
- VaR/CVaR计算
- 最大回撤控制

### 6. 回测引擎

- 事件驱动回测
- 支持滑点和手续费
- 完整绩效分析

### 7. 报告生成

- 专业级PDF报告
- 内嵌图表
- 多语言支持

## 扩展指南

### 添加新数据源

1. 实现 `DataProvider` 抽象类
2. 在 `DataHub` 中注册
3. 更新配置文件

### 添加新因子

1. 继承 `Factor` 类并实现 `calculate` 方法
2. 使用 `@FactorLibrary.register` 装饰器注册
3. 在配置文件中定义分类与元数据

### 添加新AI代理

1. 在 `config.yaml` 的 `agents` 下新增条目
2. 定义角色提示词
3. 辩论编排器会自动加载

## 技术栈

- 语言：Python 3.10+
- 数据处理：pandas, numpy, polars
- 技术指标：TA-Lib, pandas_ta
- 机器学习：scikit-learn, XGBoost
- 本地LLM：Ollama + Qwen/Fin-R1
- 图表绘制：matplotlib, seaborn, plotly
- PDF生成：ReportLab / WeasyPrint
- 回测框架：自研事件驱动

## 免责声明

本系统仅供学习和研究使用，不构成任何投资建议。所有分析和报告应结合投资者自身的风险承受能力和投资目标。系统生成的建议仅供参考，不保证盈利，投资有风险，入市需谨慎。

## 开发路线图

- [ ] 实现真实数据源API集成
- [ ] 增强AI辩论层的真实LLM集成
- [ ] 优化因子库，增加更多因子
- [ ] 完善回测引擎，支持更复杂的策略
- [ ] 添加实时监控功能
- [ ] Web界面开发
- [ ] 多因子挖掘机器学习模型
- [ ] 压力测试和蒙特卡洛模拟

## 贡献指南

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交Issue或Pull Request。
