"""
Trade Replay Dashboard and Performance Feedback System
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import seaborn as sns


@dataclass
class TradeComparison:
    """Comparison between actual trade and signal"""
    signal_direction: int
    signal_strength: float
    signal_time: datetime
    actual_direction: int
    actual_pnl: float
    pnl_percent: float
    execution_quality: str


@dataclass
class ReplayResult:
    """Result of trade replay analysis"""
    symbol: str
    analysis_date: datetime
    trades: List[TradeComparison]
    metrics: Dict
    charts: Dict[str, Figure]


class TradeReplayEngine:
    """Engine for replaying and analyzing trades"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.trades = []

    def record_trade(self, trade: Dict) -> None:
        """Record a trade for replay"""
        self.trades.append(trade)

    def replay_trade_analysis(self, symbol: str, analysis_date: datetime,
                             trades: List[Dict], market_data: Dict,
                             signals: List[Dict]) -> ReplayResult:
        """
        Analyze trade execution quality by replaying trades

        Args:
            symbol: Trading symbol
            analysis_date: Analysis date
            trades: List of actual trades
            market_data: Market data
            signals: List of signals

        Returns:
            Replay analysis result
        """
        # Merge trades with signals
        analyzed_trades = []

        for trade in trades:
            # Find matching signal
            signal = next((s for s in signals if s['symbol'] == trade['symbol'] and s['timestamp'] == trade['timestamp']), None)

            if signal:
                # Compare signal vs actual execution
                comparison = TradeComparison(
                    signal_direction=signal['direction'],
                    signal_strength=signal['strength'],
                    signal_time=signal['timestamp'],
                    actual_direction=trade.get('direction', 0),
                    actual_pnl=trade.get('pnl', 0),
                    pnl_percent=trade.get('pnl_percent', 0),
                    execution_quality=self._evaluate_execution_quality(signal, trade, market_data)
                )
                analyzed_trades.append(comparison)

        # Calculate metrics
        metrics = self._calculate_replay_metrics(analyzed_trades)

        # Generate charts
        charts = self._generate_replay_charts(analyzed_trades, market_data)

        return ReplayResult(
            symbol=symbol,
            analysis_date=analysis_date,
            trades=analyzed_trades,
            metrics=metrics,
            charts=charts
        )

    def _evaluate_execution_quality(self, signal: Dict, trade: Dict,
                                    market_data: Dict) -> str:
        """Evaluate execution quality"""
        # Check if signal and execution aligned
        if signal['direction'] == trade.get('direction', 0):
            direction_quality = "ALIGNED"
        else:
            direction_quality = "MISALIGNMENT"

        # Check timing quality
        signal_time = signal['timestamp']
        execution_time = trade.get('execution_time', signal_time)

        time_diff = (execution_time - signal_time).total_seconds()
        timing_quality = "EXCELLENT" if time_diff < 60 else "GOOD" if time_diff < 300 else "ACCEPTABLE" if time_diff < 600 else "POOR"

        # Overall quality
        if direction_quality == "ALIGNED" and timing_quality in ["EXCELLENT", "GOOD"]:
            return "HIGH_QUALITY"
        elif direction_quality == "ALIGNED":
            return "MEDIUM_QUALITY"
        else:
            return "LOW_QUALITY"

    def _calculate_replay_metrics(self, analyzed_trades: List[TradeComparison]) -> Dict:
        """Calculate replay analysis metrics"""
        if not analyzed_trades:
            return {"error": "No analyzed trades"}

        total_trades = len(analyzed_trades)

        # Execution quality breakdown
        quality_counts = {
            "HIGH_QUALITY": sum(1 for t in analyzed_trades if t.execution_quality == "HIGH_QUALITY"),
            "MEDIUM_QUALITY": sum(1 for t in analyzed_trades if t.execution_quality == "MEDIUM_QUALITY"),
            "LOW_QUALITY": sum(1 for t in analyzed_trades if t.execution_quality == "LOW_QUALITY")
        }

        # PnL breakdown by execution quality
        quality_pnl = {
            "HIGH_QUALITY": [t.pnl_percent for t in analyzed_trades if t.execution_quality == "HIGH_QUALITY"],
            "MEDIUM_QUALITY": [t.pnl_percent for t in analyzed_trades if t.execution_quality == "MEDIUM_QUALITY"],
            "LOW_QUALITY": [t.pnl_percent for t in analyzed_trades if t.execution_quality == "LOW_QUALITY"]
        }

        # Timing analysis
        timing_data = []
        for t in analyzed_trades:
            time_diff = (t.actual_pnl - t.signal_time).total_seconds()
            timing_data.append(time_diff)

        timing_stats = {
            "avg_delay_seconds": np.mean(timing_data) if timing_data else 0,
            "max_delay_seconds": max(timing_data) if timing_data else 0,
            "min_delay_seconds": min(timing_data) if timing_data else 0
        }

        # Signal direction accuracy
        correct_direction = sum(1 for t in analyzed_trades if t.signal_direction == t.actual_direction)
        direction_accuracy = correct_direction / total_trades if total_trades > 0 else 0

        return {
            "total_trades": total_trades,
            "execution_quality": quality_counts,
            "quality_pnl_stats": {
                "high_quality_avg": np.mean(quality_pnl["HIGH_QUALITY"]) if quality_pnl["HIGH_QUALITY"] else 0,
                "medium_quality_avg": np.mean(quality_pnl["MEDIUM_QUALITY"]) if quality_pnl["MEDIUM_QUALITY"] else 0,
                "low_quality_avg": np.mean(quality_pnl["LOW_QUALITY"]) if quality_pnl["LOW_QUALITY"] else 0
            },
            "timing_analysis": timing_stats,
            "direction_accuracy": direction_accuracy,
            "signal_alignment": correct_direction
        }

    def _generate_replay_charts(self, analyzed_trades: List[TradeComparison],
                               market_data: Dict) -> Dict[str, Figure]:
        """Generate analysis charts"""
        charts = {}

        try:
            # PnL by execution quality
            fig1, ax1 = plt.subplots(figsize=(10, 6))

            quality_order = ["LOW_QUALITY", "MEDIUM_QUALITY", "HIGH_QUALITY"]
            colors = {'HIGH_QUALITY': 'green', 'MEDIUM_QUALITY': 'yellow', 'LOW_QUALITY': 'red'}

            for quality in quality_order:
                pnl_values = [t.pnl_percent for t in analyzed_trades if t.execution_quality == quality]

                if pnl_values:
                    ax1.bar([quality] * len(pnl_values), pnl_values, color=colors.get(quality, 'blue'), alpha=0.7)

            ax1.set_xlabel('Execution Quality')
            ax1.set_ylabel('PnL (%)')
            ax1.set_title('PnL by Execution Quality')
            ax1.grid(True, alpha=0.3)

            charts['pnl_by_quality'] = fig1

            # Timing analysis
            fig2, ax2 = plt.subplots(figsize=(10, 6))

            timing_data = [(t.actual_pnl - t.signal_time).total_seconds() for t in analyzed_trades]

            ax2.hist(timing_data, bins=20, edgecolor='black', alpha=0.7)
            ax2.axvline(np.mean(timing_data) if timing_data else 0, color='red', linestyle='dashed', linewidth=2, label='Average Delay')
            ax2.set_xlabel('Execution Delay (seconds)')
            ax2.set_ylabel('Frequency')
            ax2.set_title('Execution Timing Distribution')
            ax2.legend()
            ax2.grid(True, alpha=0.3)

            charts['timing_distribution'] = fig2

        except Exception as e:
            print(f"Error generating charts: {e}")

        return charts

    def get_performance_insights(self, replay_result: ReplayResult) -> str:
        """Generate insights from replay analysis"""
        if not replay_result.trades:
            return "No trades to analyze"

        metrics = replay_result.metrics

        # Generate insights
        insights = []

        # Execution quality
        if metrics.get("execution_quality", {}).get("HIGH_QUALITY", 0) > 0.6:
            insights.append("High execution quality detected")
        elif metrics.get("execution_quality", {}).get("LOW_QUALITY", 0) > 0.3:
            insights.append("Low execution quality detected - Review trading process")

        # Timing analysis
        timing = metrics.get("timing_analysis", {})
        if timing.get("avg_delay_seconds", 0) > 300:
            insights.append("Significant execution delay detected")
        elif timing.get("avg_delay_seconds", 0) < 60:
            insights.append("Excellent execution timing")

        # Direction accuracy
        direction_accuracy = metrics.get("direction_accuracy", 0)
        if direction_accuracy > 0.8:
            insights.append(f"High signal alignment: {direction_accuracy:.1%}")
        elif direction_accuracy < 0.5:
            insights.append(f"Low signal alignment: {direction_accuracy:.1%}")

        # PnL by quality
        quality_pnl = metrics.get("quality_pnl_stats", {})
        high_quality_avg = quality_pnl.get("high_quality_avg", 0)
        low_quality_avg = quality_pnl.get("low_quality_avg", 0)

        if high_quality_avg > low_quality_avg * 1.5:
            insights.append("High-quality trades contribute significantly to PnL")

        return "\n".join(insights) if insights else "Analysis complete"


class PerformanceFeedbackEngine:
    """Engine for performance feedback and strategy optimization"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.performance_history = []

    def record_performance(self, performance: Dict) -> None:
        """Record performance data"""
        self.performance_history.append(performance)

    def analyze_performance_drift(self, recent_performance: List[Dict],
                                 lookback_period: int = 30) -> Dict:
        """
        Analyze performance drift and suggest adjustments

        Args:
            recent_performance: Recent performance data
            lookback_period: Number of periods to analyze

        Returns:
            Drift analysis and recommendations
        """
        if len(recent_performance) < 10:
            return {"error": "Insufficient performance data"}

        # Calculate performance metrics over time
        metrics_over_time = []

        for perf in recent_performance[-lookback_period:]:
            metrics_over_time.append({
                "period": perf.get("period"),
                "return": perf.get("return"),
                "volatility": perf.get("volatility"),
                "sharpe": perf.get("sharpe"),
                "drawdown": perf.get("drawdown")
            })

        # Calculate trend of metrics
        metrics_df = pd.DataFrame(metrics_over_time)

        trends = {}
        for metric in ["return", "volatility", "sharpe", "drawdown"]:
            if len(metrics_df) > 1:
                x = range(len(metrics_df))
                y = metrics_df[metric].values

                # Linear trend
                slope, intercept, _, _, _ = stats.linregress(x, y)

                if metric == "drawdown":
                    # Lower is better
                    trends[metric] = {"trend": "DETERIORATING" if slope > 0 else "IMPROVING", "slope": slope}
                else:
                    # Higher is better
                    trends[metric] = {"trend": "DETERIORATING" if slope < 0 else "IMPROVING", "slope": slope}

        # Generate recommendations based on trends
        recommendations = []

        if trends.get("sharpe", {}).get("trend") == "DETERIORATING":
            recommendations.append("Sharpe ratio deteriorating: Review risk parameters")

        if trends.get("drawdown", {}).get("trend") == "DETERIORATING":
            recommendations.append("Drawdown increasing: Reduce position sizes")

        if trends.get("volatility", {}).get("trend") == "INCREASING":
            recommendations.append("Volatility increasing: Consider dynamic position sizing")

        return {
            "trends": trends,
            "recommendations": recommendations,
            "analysis_complete": len(recommendations) > 0
        }

    def optimize_factor_weights(self, factor_performance: List[Dict],
                              strategy_name: str = "default") -> Dict:
        """
        Optimize factor weights based on performance

        Args:
            factor_performance: Performance of different factors
            strategy_name: Name of strategy

        Returns:
            Optimized factor weights
        """
        if not factor_performance:
            return {"error": "No factor performance data"}

        # Calculate factor performance scores
        factor_scores = {}

        for factor_data in factor_performance:
            factor_name = factor_data.get("factor", "unknown")
            performance = factor_data.get("performance", {})

            # Calculate score from multiple metrics
            return_score = performance.get("return", 0)
            sharpe_score = performance.get("sharpe", 0)

            factor_scores[factor_name] = (return_score + sharpe_score) / 2

        # Normalize scores
        total_score = sum(factor_scores.values())

        if total_score > 0:
            normalized_weights = {k: v/total_score for k, v in factor_scores.items()}
        else:
            normalized_weights = {}

        return {
            "strategy": strategy_name,
            "factor_performance": factor_scores,
            "optimized_weights": normalized_weights,
            "method": "Performance_Weighted"
        }

    def calculate_optimization_score(self, performance: Dict) -> float:
        """
        Calculate comprehensive optimization score

        Args:
            performance: Performance metrics

        Returns:
            Optimization score (0-1)
        """
        # Normalize metrics
        return_score = (performance.get("return", 0) + 1) / 2  # Normalize 0-2 to 0-1
        sharpe_score = min(performance.get("sharpe", 0), 2.0) / 2.0  # Normalize
        drawdown_score = 1.0 - min(abs(performance.get("drawdown", 0)), 1.0)  # Lower drawdown better

        # Weighted combination
        score = (return_score * 0.3 + sharpe_score * 0.4 + drawdown_score * 0.3)

        return score

    def generate_performance_report(self, performance_history: List[Dict],
                                   start_date: Optional[datetime] = None,
                                   end_date: Optional[datetime] = None) -> Dict:
        """
        Generate comprehensive performance report

        Args:
            performance_history: Historical performance data
            start_date: Report start date
            end_date: Report end date

        Returns:
            Comprehensive performance report
        """
        if not performance_history:
            return {"error": "No performance history"}

        # Filter by date range
        if start_date or end_date:
            filtered = []
            for perf in performance_history:
                if start_date and perf.get("period") < start_date:
                    continue
                if end_date and perf.get("period") > end_date:
                    continue
                filtered.append(perf)

            if not filtered:
                return {"error": "No performance in specified date range"}
            performance_history = filtered

        # Calculate aggregate metrics
        total_returns = [p.get("return", 0) for p in performance_history]
        volatilities = [p.get("volatility", 0) for p in performance_history]
        sharpe_ratios = [p.get("sharpe", 0) for p in performance_history]
        drawdowns = [p.get("drawdown", 0) for p in performance_history]

        # Calculate cumulative metrics
        cumulative_return = np.prod([1 + r for r in total_returns]) - 1
        annualized_return = (1 + cumulative_return) ** (252 / len(performance_history)) - 1
        annualized_volatility = np.mean(volatilities) * np.sqrt(252)
        annualized_sharpe = np.mean(sharpe_ratios)

        # Drawdown analysis
        equity_curve = self._calculate_equity_curve(performance_history)
        max_drawdown = min((equity_curve - equity_curve.cummax()) / equity_curve.cummax())

        # Generate detailed report
        report = {
            "period_summary": {
                "start_date": performance_history[0].get("period"),
                "end_date": performance_history[-1].get("period"),
                "number_of_periods": len(performance_history)
            },
            "aggregate_metrics": {
                "total_return": cumulative_return * 100,
                "annualized_return": annualized_return * 100,
                "annualized_volatility": annualized_volatility * 100,
                "sharpe_ratio": annualized_sharpe,
                "max_drawdown": max_drawdown * 100
            },
            "monthly_breakdown": self._calculate_monthly_breakdown(performance_history),
            "performance_trend": self._analyze_performance_trend(performance_history),
            "risk_analysis": self._analyze_risk_profile(performance_history),
            "optimization_score": self.calculate_optimization_score({
                "return": annualized_return,
                "sharpe": annualized_sharpe,
                "drawdown": max_drawdown
            })
        }

        return report

    def _calculate_equity_curve(self, performance_history: List[Dict]) -> pd.Series:
        """Calculate equity curve from performance history"""
        returns = [p.get("return", 0) for p in performance_history]
        cumulative = [1.0]

        for r in returns:
            cumulative.append(cumulative[-1] * (1 + r))

        return pd.Series(cumulative[1:])

    def _calculate_monthly_breakdown(self, performance_history: List[Dict]) -> Dict:
        """Calculate performance by month"""
        monthly = {}

        for perf in performance_history:
            period = perf.get("period")
            if period:
                month_key = period.strftime("%Y-%m")
                if month_key not in monthly:
                    monthly[month_key] = []
                monthly[month_key].append(perf)

        # Calculate monthly returns
        monthly_breakdown = {}

        for month, periods in monthly.items():
            returns = [p.get("return", 0) for p in periods]
            monthly_breakdown[month] = {
                "return": np.mean(returns) * 100,
                "count": len(returns)
            }

        return monthly_breakdown

    def _analyze_performance_trend(self, performance_history: List[Dict]) -> Dict:
        """Analyze performance trends"""
        if len(performance_history) < 2:
            return {"trend": "INSUFFICIENT_DATA"}

        returns = [p.get("return", 0) for p in performance_history]

        # Calculate rolling average
        window = min(5, len(returns))
        rolling_avg = pd.Series(returns).rolling(window=window).mean()

        # Determine trend
        if rolling_avg.iloc[-1] > rolling_avg.iloc[0]:
            trend = "IMPROVING"
        elif rolling_avg.iloc[-1] < rolling_avg.iloc[0]:
            trend = "DETERIORATING"
        else:
            trend = "STABLE"

        return {"trend": trend, "window_size": window}

    def _analyze_risk_profile(self, performance_history: List[Dict]) -> Dict:
        """Analyze risk profile"""
        returns = [p.get("return", 0) for p in performance_history]

        return {
            "volatility": np.std(returns) * np.sqrt(252) * 100,
            "skewness": stats.skew(returns) if len(returns) > 3 else 0,
            "kurtosis": stats.kurtosis(returns) if len(returns) > 3 else 0,
            "value_at_risk": np.percentile(returns, 5) * 100 if len(returns) > 0 else 0
        }
