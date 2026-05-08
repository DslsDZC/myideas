"""
Multi-Agent Debate Layer - AI-powered analysis and consensus building
"""
from datetime import datetime
from typing import Dict, List, Any, Tuple
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..data.datadb import DataHub
from ..factors.factor_library import FactorLibrary


@dataclass
class DebateAgent:
    """Individual debate agent"""
    name: str
    role: str
    system_prompt: str
    model: str
    temperature: float
    opinion: str = ""
    reasoning: str = ""
    position: str = "HOLD"  # BUY, SELL, HOLD
    confidence: float = 0.0


@dataclass
class DebateContext:
    """Context for the debate"""
    symbol: str
    date: datetime
    technical_indicators: Dict[str, float]
    fundamentals: Dict[str, float]
    news: List[Any]
    market_sentiment: str
    technical_score: float
    fundamental_score: float


@dataclass
class DebateResult:
    """Result of the debate"""
    consensus: str
    consensus_confidence: float
    agents: List[DebateAgent]
    debate_rounds: List[List[Dict[str, Any]]]
    final_recommendation: str
    final_confidence: float
    reasoning: str


class DebateAgentBase(ABC):
    """Abstract base class for debate agents"""

    @abstractmethod
    def generate_opinion(self, context: DebateContext) -> str:
        """Generate an opinion based on context"""
        pass

    @abstractmethod
    def evaluate_opinion(self, opinion: str, context: DebateContext) -> str:
        """Evaluate and potentially modify an opinion"""
        pass


class BullAgent(DebateAgentBase):
    """Bullish analyst - looks for reasons to buy"""

    def __init__(self):
        self.name = "BullAnalyst"
        self.role = "激进买方研究员，寻找一切买入理由"
        self.system_prompt = """你是一个乐观的买方研究员，专门寻找股票买入理由。

你的分析特点：
1. 关注价格突破关键位
2. 看重技术指标超买信号
3. 重视正面新闻和市场情绪
4. 认为基本面改善趋势
5. 愿意承担一定风险寻求更高回报

你的目标是找到该股票最乐观的一面，并提出有力的买入建议。"""

    def generate_opinion(self, context: DebateContext) -> str:
        """Generate bullish opinion"""
        technical_score = context.technical_score
        fundamental_score = context.fundamental_score
        sentiment = context.market_sentiment

        # Bullish reasoning based on indicators
        reasoning_parts = []

        # Check technical indicators
        if technical_score > 0.6:
            reasoning_parts.append(f"技术面强势：RSI={context.technical_indicators.get('rsi', 0):.2f}, "
                                  f"MACD={context.technical_indicators.get('macd', 0):.4f}")
        elif technical_score > 0.3:
            reasoning_parts.append(f"技术面偏多：{context.technical_indicators.get('rsi', 0):.2f} RSI")

        # Check fundamentals
        if fundamental_score > 0.6:
            reasoning_parts.append(f"基本面良好：PE={context.fundamentals.get('pe_ratio', 0):.1f}, "
                                  f"ROE={context.fundamentals.get('roe', 0):.1%}")
        elif fundamental_score > 0.3:
            reasoning_parts.append(f"基本面中等：P/E={context.fundamentals.get('pe_ratio', 0):.1f}")

        # Check sentiment
        if sentiment == "bullish":
            reasoning_parts.append("市场情绪乐观，资金流入积极")

        # Combine with news
        positive_news = [n for n in context.news if n.sentiment > 0.5]
        if positive_news:
            reasoning_parts.append(f"正面新闻：{positive_news[0].title[:50]}...")

        reasoning = "。".join(reasoning_parts)

        # Determine position and confidence
        position = "BUY"
        confidence = min(0.7 + technical_score * 0.2, 0.95)

        return {
            "opinion": position,
            "reasoning": reasoning,
            "confidence": confidence,
            "agent_type": "bull"
        }


class BearAgent(DebateAgentBase):
    """Bearish analyst - looks for reasons to sell"""

    def __init__(self):
        self.name = "BearRiskManager"
        self.role = "严格风控总监，质疑所有乐观假设"
        self.system_prompt = """你是一个谨慎的风险管理专家，专门寻找股票下跌风险。

你的分析特点：
1. 关注技术指标超卖信号
2. 警惕技术面破坏趋势
3. 分析负面新闻和市场情绪
4. 认为估值过高或基本面恶化
5. 严格的风险控制，宁可错过机会也不承担风险

你的目标是找到该股票最悲观的一面，并提出必要的风险警告。"""

    def generate_opinion(self, context: DebateContext) -> str:
        """Generate bearish opinion"""
        technical_score = context.technical_score
        fundamental_score = context.fundamental_score
        sentiment = context.market_sentiment

        # Bearish reasoning based on indicators
        reasoning_parts = []

        # Check technical indicators
        if technical_score < -0.4:
            reasoning_parts.append(f"技术面疲弱：RSI={context.technical_indicators.get('rsi', 0):.2f}, "
                                  f"跌破关键均线")
        elif technical_score < 0:
            reasoning_parts.append(f"技术面偏弱：{context.technical_indicators.get('rsi', 0):.2f} RSI")

        # Check fundamentals
        if fundamental_score < 0.4:
            reasoning_parts.append(f"基本面担忧：PE={context.fundamentals.get('pe_ratio', 0):.1f}, "
                                  f"ROE={context.fundamentals.get('roe', 0):.1%}")
        elif fundamental_score < 0.6:
            reasoning_parts.append(f"基本面一般：P/E={context.fundamentals.get('pe_ratio', 0):.1f}")

        # Check sentiment
        if sentiment == "bearish":
            reasoning_parts.append("市场情绪悲观，资金流出明显")

        # Negative news
        negative_news = [n for n in context.news if n.sentiment < -0.3]
        if negative_news:
            reasoning_parts.append(f"负面新闻：{negative_news[0].title[:50]}...")

        # Volume analysis
        volume_ratio = context.technical_indicators.get('volume_ratio', 1.0)
        if volume_ratio > 1.5:
            reasoning_parts.append(f"成交量异常放大，市场分歧加大")

        reasoning = "，".join(reasoning_parts)

        # Determine position and confidence
        position = "SELL"
        confidence = min(0.6 + abs(technical_score) * 0.3, 0.95)

        return {
            "opinion": position,
            "reasoning": reasoning,
            "confidence": confidence,
            "agent_type": "bear"
        }


class MacroAgent(DebateAgentBase):
    """Macro analyst - considers broader market conditions"""

    def __init__(self):
        self.name = "MacroEconomist"
        self.role = "宏观经济学家，关注利率、通胀、地缘风险"
        self.system_prompt = """你是一位宏观经济分析师，关注影响该股票的宏观因素。

你的分析框架：
1. 宏观经济环境（利率、通胀）
2. 行业政策影响
3. 经济周期位置
4. 地缘政治风险
5. 资金流向趋势

你的分析关注：
- 该股票所处的行业是否受益于当前宏观环境
- 宏观经济变化对该行业的潜在影响
- 政策变化的风险与机会
- 周期性因素对估值的影响"""

    def generate_opinion(self, context: DebateContext) -> str:
        """Generate macro analysis opinion"""
        market_sentiment = context.market_sentiment
        technical_score = context.technical_score

        # Macro analysis
        reasoning_parts = []

        # Market sentiment analysis
        if market_sentiment == "bullish":
            reasoning_parts.append("当前宏观环境偏暖，有利于风险资产")
        elif market_sentiment == "bearish":
            reasoning_parts.append("宏观环境趋紧，估值可能承压")

        # Technical-macro interaction
        if technical_score > 0.5 and market_sentiment == "bullish":
            reasoning_parts.append("技术面与宏观面共振，上行空间较大")
        elif technical_score < -0.5 and market_sentiment == "bearish":
            reasoning_parts.append("技术面与宏观面共振，下行风险较高")

        # General macro caution
        reasoning_parts.append("建议关注后续宏观数据和政策动向")

        reasoning = "。".join(reasoning_parts)

        # Macro position based on conditions
        if market_sentiment == "bullish" and technical_score > 0:
            position = "BUY"
            confidence = 0.65
        elif market_sentiment == "bearish" and technical_score < 0:
            position = "SELL"
            confidence = 0.65
        else:
            position = "HOLD"
            confidence = 0.5

        return {
            "opinion": position,
            "reasoning": reasoning,
            "confidence": confidence,
            "agent_type": "macro"
        }


class DebateOrchestrator:
    """Orchestrates multi-agent debate process"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.agents = self._initialize_agents()

    def _initialize_agents(self) -> List[DebateAgentBase]:
        """Initialize debate agents"""
        agents = []

        # Create agents (these are mock implementations without actual LLM)
        agents.append(BullAgent())
        agents.append(BearAgent())
        agents.append(MacroAgent())

        return agents

    def generate_context(self, symbol: str, date: datetime,
                        datahub: DataHub, factor_library: FactorLibrary) -> DebateContext:
        """Generate debate context from market data"""

        try:
            # Get latest data
            bars = datahub.get_bars(symbol, (date - pd.Timedelta(days=30)).strftime('%Y-%m-%d'),
                                  date.strftime('%Y-%m-%d'))

            if len(bars) == 0:
                return None

            latest = bars.iloc[-1]
            prev = bars.iloc[-2] if len(bars) > 1 else latest

            # Calculate scores
            # Technical score (simplified)
            rsi = self._calculate_rsi(bars)
            macd = self._calculate_macd(bars)
            technical_score = (rsi + macd) / 2

            # Fundamental score (mock)
            fundamentals = {
                'pe_ratio': 30.0,  # Mock value
                'pb_ratio': 5.0,   # Mock value
                'roe': 0.15,       # Mock value
                'dividend_yield': 0.005
            }

            # Calculate fundamental score
            fundamental_score = min(abs(fundamentals['pe_ratio'] - 20) / 30 + abs(fundamentals['roe'] - 0.2) / 0.4, 1.0)

            # Market sentiment
            change_pct = (latest['close'] - prev['close']) / prev['close'] * 100
            market_sentiment = "bullish" if change_pct > 0 else "bearish" if change_pct < -0.5 else "neutral"

            # Get news
            news = datahub.get_news(symbol, limit=5, since=date - pd.Timedelta(days=7))

            # Technical indicators
            technical_indicators = {
                'rsi': rsi,
                'macd': macd,
                'volume_ratio': latest['volume'] / bars['volume'].rolling(20).mean().iloc[-1] if len(bars) > 20 else 1.0,
                'moving_averages': {
                    'ma5': bars['close'].rolling(5).mean().iloc[-1],
                    'ma20': bars['close'].rolling(20).mean().iloc[-1],
                    'ma60': bars['close'].rolling(60).mean().iloc[-1] if len(bars) > 60 else latest['close']
                }
            }

            context = DebateContext(
                symbol=symbol,
                date=date,
                technical_indicators=technical_indicators,
                fundamentals=fundamentals,
                news=news,
                market_sentiment=market_sentiment,
                technical_score=technical_score,
                fundamental_score=fundamental_score
            )

            return context

        except Exception as e:
            print(f"Error generating context: {e}")
            return None

    def run_debate(self, context: DebateContext, rounds: int = 3) -> DebateResult:
        """
        Run multi-agent debate

        Args:
            context: Debate context
            rounds: Number of debate rounds

        Returns:
            DebateResult with consensus and final recommendation
        """

        if context is None:
            return None

        # Track agent opinions
        agents = []
        debate_rounds = []

        # Initial round - each agent states their opinion
        for agent in self.agents:
            result = agent.generate_opinion(context)
            agent_opinion = DebateAgent(
                name=agent.name,
                role=agent.role,
                system_prompt=agent.system_prompt,
                model="mock_model",
                temperature=0.7,
                opinion=result['opinion'],
                reasoning=result['reasoning'],
                position=result['opinion'],
                confidence=result['confidence']
            )
            agents.append(agent_opinion)

        # Collect debate records
        round_record = []
        for agent in agents:
            round_record.append({
                "agent": agent.name,
                "position": agent.position,
                "confidence": agent.confidence,
                "reasoning": agent.reasoning
            })
        debate_rounds.append(round_record)

        # Mock additional rounds (in production, would involve agent interactions)
        for round_num in range(1, rounds):
            round_record = []
            for agent in agents:
                # Mock interaction - agents would read and respond to others' opinions
                # This is a simplified implementation
                agent.position = agent.position  # No change
                agent.reasoning += f" (Round {round_num} analysis)"

                round_record.append({
                    "agent": agent.name,
                    "position": agent.position,
                    "confidence": agent.confidence,
                    "reasoning": agent.reasoning
                })
            debate_rounds.append(round_record)

        # Consensus building
        positions = [agent.position for agent in agents]
        confidence_values = [agent.confidence for agent in agents]

        # Majority vote
        if positions.count("BUY") > positions.count("SELL"):
            consensus = "BUY"
            max_confidence = max(confidence_values)
        elif positions.count("SELL") > positions.count("BUY"):
            consensus = "SELL"
            max_confidence = max(confidence_values)
        else:
            consensus = "HOLD"
            max_confidence = max(confidence_values) * 0.5

        # Consensus reasoning
        reasoning = self._generate_consensus_reasoning(agents)

        result = DebateResult(
            consensus=consensus,
            consensus_confidence=max_confidence,
            agents=agents,
            debate_rounds=debate_rounds,
            final_recommendation=consensus,
            final_confidence=max_confidence,
            reasoning=reasoning
        )

        return result

    def _calculate_rsi(self, bars: pd.DataFrame, period: int = 14) -> float:
        """Calculate RSI"""
        delta = bars['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi.iloc[-1] if len(rsi) > 0 else 50.0

    def _calculate_macd(self, bars: pd.DataFrame, fast: int = 12, slow: int = 26) -> float:
        """Calculate MACD"""
        ema_fast = bars['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = bars['close'].ewm(span=slow, adjust=False).mean()

        macd = ema_fast - ema_slow

        return macd.iloc[-1] if len(macd) > 0 else 0.0

    def _generate_consensus_reasoning(self, agents: List[DebateAgent]) -> str:
        """Generate consensus reasoning from agent opinions"""
        reasoning_parts = []

        buy_count = sum(1 for a in agents if a.position == "BUY")
        sell_count = sum(1 for a in agents if a.position == "SELL")
        hold_count = sum(1 for a in agents if a.position == "HOLD")

        if buy_count > sell_count:
            reasoning_parts.append(f"多方占优（{buy_count}个买方，{sell_count}个卖方）")
        elif sell_count > buy_count:
            reasoning_parts.append(f"空方占优（{sell_count}个卖方，{buy_count}个买方）")
        else:
            reasoning_parts.append("观点分歧较大")

        # Add key insights
        reasoning_parts.append("综合各代理意见形成最终建议")

        return "。".join(reasoning_parts)
