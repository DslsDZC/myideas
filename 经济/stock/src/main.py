"""
Quantitative Research Multi-Agent System - Main Entry Point
"""
from datetime import datetime
import yaml
import sys
from pathlib import Path

from src.data.datadb import DataHub
from src.factors.factor_library import FactorLibrary
from src.core.alpha_engine import AlphaEngine, Signal
from src.core.ai_debate import DebateOrchestrator, DebateContext
from src.core.risk_manager import RiskManager
from src.backtest.backtest_engine import BacktestEngine
from src.reporting.pdf_composer import PDFReport
from src.core.risk_manager import Position


class QuantResearchSystem:
    """Main quantitative research system"""

    def __init__(self, config_path: str = None):
        """Initialize the system"""
        self.config = self._load_config(config_path)
        self.datahub = DataHub(self.config)
        self.factor_library = FactorLibrary(self.config)
        self.risk_manager = RiskManager(self.config)

    def _load_config(self, config_path: str = None) -> dict:
        """Load configuration file"""
        if config_path is None:
            config_path = "./config.yaml"

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        return config

    def analyze_single_symbol(self, symbol: str, date: datetime = None) -> dict:
        """
        Perform comprehensive analysis on a single symbol

        Args:
            symbol: Ticker symbol
            date: Analysis date (default: today)

        Returns:
            Analysis results dictionary
        """
        if date is None:
            date = datetime.now()

        # Get market data
        bars = self.datahub.get_bars(symbol,
                                   (date - pd.Timedelta(days=30)).strftime('%Y-%m-%d'),
                                   date.strftime('%Y-%m-%d'))

        if len(bars) == 0:
            return {"error": f"No data available for {symbol}"}

        # Get fundamentals
        fundamentals = self.datahub.get_fundamentals(symbol)

        # Get news
        news = self.datahub.get_news(symbol, limit=10)

        # Compute technical indicators
        factors_df = self.factor_library.compute_selected(
            symbol,
            (date - pd.Timedelta(days=60)).strftime('%Y-%m-%d'),
            date.strftime('%Y-%m-%d')
        )

        # Calculate analysis scores
        technical_score = self._calculate_technical_score(factors_df)
        fundamental_score = self._calculate_fundamental_score(fundamentals)

        # Determine market sentiment
        market_sentiment = self._determine_market_sentiment(factors_df, bars)

        # Prepare results
        analysis_result = {
            "symbol": symbol,
            "analysis_date": date.strftime('%Y-%m-%d'),
            "current_price": float(bars['close'].iloc[-1]),
            "change": float(bars['close'].iloc[-1] - bars['close'].iloc[-2]) if len(bars) > 1 else 0.0,
            "change_percent": float((bars['close'].iloc[-1] - bars['close'].iloc[-2]) / bars['close'].iloc[-2] * 100) if len(bars) > 1 else 0.0,
            "technical_indicators": self._extract_technical_indicators(factors_df),
            "fundamental_metrics": self._extract_fundamental_metrics(fundamentals),
            "technical_score": technical_score,
            "fundamental_score": fundamental_score,
            "market_sentiment": market_sentiment,
            "news": self._format_news(news),
            "recommendation": "HOLD",  # Will be updated by AI debate
            "confidence": 0.0,
            "key_points": []
        }

        return analysis_result

    def _calculate_technical_score(self, factors_df: pd.DataFrame) -> float:
        """Calculate technical analysis score"""
        if factors_df is None or len(factors_df) == 0:
            return 0.0

        # Extract technical factors
        technical_factors = ['RSI14', 'MA5', 'MA20', 'MA60', 'MACD', 'Volatility20', 'VolumeRatio']

        scores = []
        for factor in technical_factors:
            if factor in factors_df.columns:
                val = factors_df[factor].iloc[-1]
                if factor == 'MACD':
                    # Normalize MACD
                    normalized = min(1.0, max(-1.0, val / 10.0))
                    scores.append(normalized)
                elif factor in ['RSI14']:
                    # RSI normalized: 70 = 1, 30 = -1
                    normalized = (val - 50) / 50
                    scores.append(normalized)
                else:
                    # Moving averages - above/below
                    ma = factors_df['close'].iloc[-1]
                    factor_val = factors_df[factor].iloc[-1]
                    normalized = 1.0 if factor_val > ma else -1.0
                    scores.append(normalized)

        return sum(scores) / len(scores) if scores else 0.0

    def _calculate_fundamental_score(self, fundamentals) -> float:
        """Calculate fundamental analysis score"""
        if fundamentals is None:
            return 0.0

        # Mock fundamental score calculation
        pe = fundamentals.get('pe_ratio', 30)
        pb = fundamentals.get('pb_ratio', 3)
        roe = fundamentals.get('roe', 0.15)

        # Normalize factors
        pe_score = max(0, 1 - abs(pe - 20) / 50)  # 20 is target PE
        pb_score = max(0, 1 - abs(pb - 1) / 5)    # 1 is target PB
        roe_score = roe / 0.25                     # 25% is target ROE

        return (pe_score * 0.3 + pb_score * 0.3 + roe_score * 0.4)

    def _determine_market_sentiment(self, factors_df: pd.DataFrame, bars: pd.DataFrame) -> str:
        """Determine market sentiment"""
        if factors_df is None or len(factors_df) == 0:
            return "neutral"

        rsi = factors_df.get('RSI14', pd.Series([50])).iloc[-1]
        macd = factors_df.get('MACD', pd.Series([0])).iloc[-1]
        change = bars['close'].iloc[-1] - bars['close'].iloc[-2] if len(bars) > 1 else 0

        # Combined sentiment score
        sentiment_score = (rsi - 50) / 50 + macd / 10 + change / bars['close'].iloc[-1]

        if sentiment_score > 0.3:
            return "bullish"
        elif sentiment_score < -0.3:
            return "bearish"
        else:
            return "neutral"

    def _extract_technical_indicators(self, factors_df: pd.DataFrame) -> dict:
        """Extract technical indicators for report"""
        indicators = {}

        if factors_df is not None:
            indicators = {
                'rsi': factors_df.get('RSI14', pd.Series([50])).iloc[-1],
                'macd': factors_df.get('MACD', pd.Series([0])).iloc[-1],
                'volume_ratio': factors_df.get('VolumeRatio', pd.Series([1.0])).iloc[-1],
                'moving_averages': {
                    'ma5': factors_df.get('MA5', pd.Series([0])).iloc[-1],
                    'ma20': factors_df.get('MA20', pd.Series([0])).iloc[-1],
                    'ma60': factors_df.get('MA60', pd.Series([0])).iloc[-1]
                }
            }

        return indicators

    def _extract_fundamental_metrics(self, fundamentals) -> dict:
        """Extract fundamental metrics for report"""
        metrics = {
            'pe_ratio': fundamentals.get('pe_ratio', 0),
            'pb_ratio': fundamentals.get('pb_ratio', 0),
            'dividend_yield': fundamentals.get('dividend_yield', 0),
            'roe': fundamentals.get('roe', 0),
            'profit_margin': fundamentals.get('profit_margin', 0),
            'market_cap': fundamentals.get('market_cap', 0)
        }
        return metrics

    def _format_news(self, news) -> list:
        """Format news items for report"""
        formatted = []
        for item in news[:5]:  # Limit to 5 news items
            formatted.append({
                'title': item.title,
                'source': item.source,
                'timestamp': item.timestamp.strftime('%Y-%m-%d %H:%M'),
                'sentiment': item.sentiment
            })
        return formatted

    def run_ai_analysis(self, symbol: str, date: datetime = None) -> dict:
        """
        Run AI-powered multi-agent debate analysis

        Args:
            symbol: Ticker symbol
            date: Analysis date

        Returns:
            Analysis with AI consensus
        """
        if date is None:
            date = datetime.now()

        # Create debate orchestrator
        orchestrator = DebateOrchestrator(self.config)

        # Generate context
        context = orchestrator.generate_context(symbol, date, self.datahub, self.factor_library)

        if context is None:
            return {"error": "Could not generate analysis context"}

        # Run debate
        debate_result = orchestrator.run_debate(context)

        if debate_result is None:
            return {"error": "Debate process failed"}

        # Update analysis result with AI consensus
        analysis = {
            "symbol": symbol,
            "analysis_date": date.strftime('%Y-%m-%d'),
            "ai_consensus": debate_result.consensus,
            "ai_consensus_confidence": debate_result.consensus_confidence,
            "ai_agents": [
                {
                    "name": agent.name,
                    "position": agent.position,
                    "confidence": agent.confidence,
                    "reasoning": agent.reasoning
                }
                for agent in debate_result.agents
            ],
            "final_recommendation": debate_result.final_recommendation,
            "final_confidence": debate_result.final_confidence,
            "debate_rounds": len(debate_result.debate_rounds)
        }

        return analysis

    def generate_report(self, analysis_result: dict, symbol: str, date: str) -> str:
        """Generate PDF report"""
        pdf_composer = PDFReport(self.config)

        # Prepare result format for PDF composer
        formatted_result = {
            "recommendation": analysis_result.get("final_recommendation", "HOLD"),
            "confidence": analysis_result.get("final_confidence", 0.5),
            "current_price": analysis_result.get("current_price", 0),
            "technical_indicators": analysis_result.get("technical_indicators", {}),
            "fundamental_metrics": analysis_result.get("fundamental_metrics", {}),
            "risk_metrics": {
                "var": 0.0,  # Would need to calculate from portfolio
                "volatility": 0.02,
                "liquidity": 0.7
            },
            "performance": {
                "total_return": 0.0,
                "annualized_return": 0.0,
                "sharpe_ratio": 0.0,
                "max_drawdown": 0.0
            },
            "key_points": [
                f"AI consensus: {analysis_result.get('final_recommendation', 'HOLD')}",
                f"Confidence: {analysis_result.get('final_confidence', 0):.0%}",
                f"Technical score: {analysis_result.get('technical_score', 0):.2f}",
                f"Fundamental score: {analysis_result.get('fundamental_score', 0):.2f}"
            ]
        }

        return pdf_composer.generate_report(formatted_result, symbol, date)


def main():
    """Main execution function"""
    import argparse

    parser = argparse.ArgumentParser(description='Quantitative Research Multi-Agent System')
    parser.add_argument('--symbol', '-s', required=True, help='Stock symbol to analyze')
    parser.add_argument('--date', '-d', default=None, help='Analysis date (YYYY-MM-DD)')
    parser.add_argument('--config', '-c', default='./config.yaml', help='Configuration file path')
    parser.add_argument('--backtest', '-b', action='store_true', help='Run backtest')
    parser.add_argument('--universe', '-u', default=['AAPL', 'MSFT', 'GOOGL'], nargs='+',
                       help='Stock universe for backtest')

    args = parser.parse_args()

    # Initialize system
    system = QuantResearchSystem(args.config)

    # Parse date
    if args.date:
        date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        date = datetime.now()

    print(f"=== Quantitative Research Analysis for {args.symbol} ===")
    print(f"Date: {date.strftime('%Y-%m-%d')}")

    # Run AI analysis
    print("\n[1/2] Running AI Multi-Agent Analysis...")
    ai_result = system.run_ai_analysis(args.symbol, date)

    if "error" in ai_result:
        print(f"Error: {ai_result['error']}")
        return

    print(f"AI Consensus: {ai_result['final_recommendation']}")
    print(f"Confidence: {ai_result['final_confidence']:.0%}")
    print(f"Number of agents: {len(ai_result['ai_agents'])}")

    # Generate report
    print("\n[2/2] Generating PDF Report...")
    report_path = system.generate_report(ai_result, args.symbol, date.strftime('%Y-%m-%d'))
    print(f"Report saved to: {report_path}")

    # Run backtest if requested
    if args.backtest:
        print("\n=== Running Backtest ===")
        backtest_config = system.config.get('backtest', {})
        universe = args.universe

        backtest_engine = BacktestEngine(backtest_config)
        backtest_engine.run(None, universe, backtest_config['start_date'],
                           backtest_config['end_date'])

        print(f"Backtest completed: {len(backtest_engine.trades)} trades")
        metrics = backtest_engine._calculate_metrics()
        print(f"Total Return: {metrics['total_return']:.2f}%")
        print(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        print(f"Max Drawdown: {metrics['max_drawdown']:.2f}%")

    print("\n=== Analysis Complete ===")


if __name__ == "__main__":
    main()
