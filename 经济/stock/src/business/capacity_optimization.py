"""
Strategy Capacity Estimation and Portfolio Optimization
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy.optimize import minimize, LinearConstraint, NonlinearConstraint


@dataclass
class StrategyCapacityResult:
    """Result of capacity analysis"""
    max_capacity: float
    suggested_capacity: float
    impact_cost: float
    slippage_cost: float
    recommendation: str


class ImpactCostModel:
    """Model for estimating trading impact costs"""

    def __init__(self, market_impact_function: str = "square_root"):
        self.market_impact_function = market_impact_function
        self.parameters = {
            "square_root": {"alpha": 0.5},
            "linear": {"alpha": 1.0},
            "quadratic": {"alpha": 1.5}
        }

    def calculate_market_impact(self, trade_size: float, market_cap: float,
                               liquidity: float, market_impact_type: str = "square_root") -> float:
        """
        Calculate market impact cost

        Args:
            trade_size: Size of trade
            market_cap: Market capitalization
            liquidity: Market liquidity
            market_impact_type: Type of market impact function

        Returns:
            Market impact cost (percentage)
        """
        # Normalize parameters
        params = self.parameters.get(market_impact_type, self.parameters["square_root"])
        alpha = params["alpha"]

        # Calculate market impact
        if market_cap > 0:
            impact = (trade_size / market_cap) ** alpha
        else:
            impact = 0.0

        # Scale by liquidity
        impact = impact * (1.0 / liquidity)

        return impact

    def calculate_slippage_rate(self, trade_size: float, avg_daily_volume: float) -> float:
        """
        Calculate expected slippage rate for trade size

        Args:
            trade_size: Size of trade
            avg_daily_volume: Average daily trading volume

        Returns:
            Slippage rate (percentage)
        """
        if avg_daily_volume == 0:
            return 0.01  # 1% default

        # Slippage rate based on trade size relative to volume
        size_ratio = trade_size / avg_daily_volume
        slippage = 0.01 + 0.5 * size_ratio  # Base 1% + incremental

        return min(slippage, 0.1)  # Cap at 10%

    def calculate_total_trading_cost(self, trade_size: float, market_cap: float,
                                   avg_volume: float, liquidity: float,
                                   market_impact_type: str = "square_root") -> Dict:
        """
        Calculate total trading cost

        Args:
            trade_size: Size of trade
            market_cap: Market capitalization
            avg_volume: Average daily volume
            liquidity: Market liquidity
            market_impact_type: Type of market impact function

        Returns:
            Total trading cost breakdown
        """
        # Market impact cost
        market_impact = self.calculate_market_impact(trade_size, market_cap, liquidity, market_impact_type)

        # Slippage cost
        slippage = self.calculate_slippage_rate(trade_size, avg_volume)

        # Commission
        commission_rate = 0.0003
        commission = trade_size * commission_rate

        # Total cost
        total_cost_pct = market_impact + slippage
        total_cost = trade_size * total_cost_pct + commission

        return {
            "market_impact": market_impact,
            "slippage": slippage,
            "commission": commission,
            "total_cost": total_cost,
            "total_cost_pct": total_cost_pct
        }


class CapacityAnalyzer:
    """Strategy capacity analysis and optimization"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.impact_model = ImpactCostModel()

    def estimate_max_capacity(self, universe_symbols: List[str],
                             market_caps: Dict[str, float],
                             avg_volumes: Dict[str, float],
                             liquidity_metrics: Dict[str, float],
                             desired_impact: float = 0.005,
                             market_impact_type: str = "square_root") -> StrategyCapacityResult:
        """
        Estimate maximum strategy capacity

        Args:
            universe_symbols: List of symbols in strategy
            market_caps: Market caps for each symbol
            avg_volumes: Average volumes for each symbol
            liquidity_metrics: Liquidity metrics for each symbol
            desired_impact: Maximum acceptable market impact (percentage)
            market_impact_type: Type of market impact function

        Returns:
            Capacity analysis result
        """
        # Calculate average market impact
        total_impact = 0.0

        for symbol in universe_symbols:
            if symbol in market_caps and symbol in avg_volumes:
                total_impact += self.impact_model.calculate_market_impact(
                    1000000,  # Fixed trade size for capacity estimation
                    market_caps[symbol],
                    liquidity_metrics.get(symbol, 1.0),
                    market_impact_type
                )

        avg_impact = total_impact / len(universe_symbols)

        # Calculate capacity
        if avg_impact > 0:
            max_capacity_pct = desired_impact / avg_impact
            max_capacity = max_capacity_pct * 1000000  # Assuming $1M baseline
        else:
            max_capacity = 1000000  # Default

        # Determine recommendation
        if max_capacity < 500000:
            recommendation = "HIGH CAPACITY LIMIT - Consider reducing exposure"
        elif max_capacity < 2000000:
            recommendation = "MODERATE CAPACITY - Careful execution required"
        else:
            recommendation = "HIGH CAPACITY - Strategy can handle large flows"

        return StrategyCapacityResult(
            max_capacity=max_capacity,
            suggested_capacity=max_capacity * 0.7,  # Suggest 70% of max
            impact_cost=avg_impact,
            slippage_cost=0.002,  # Mock slippage
            recommendation=recommendation
        )

    def optimize_capital_allocation(self, expected_returns: pd.Series,
                                   cov_matrix: pd.DataFrame,
                                   target_return: float = 0.10,
                                   max_volatility: float = 0.20) -> Dict:
        """
        Optimize capital allocation using Mean-Variance optimization

        Args:
            expected_returns: Expected returns for assets
            cov_matrix: Covariance matrix
            target_return: Target portfolio return
            max_volatility: Maximum acceptable volatility

        Returns:
            Optimized portfolio weights
        """
        assets = expected_returns.index
        n_assets = len(assets)

        # Mean variance optimization
        if HAS_OPTIMIZE:
            try:
                # Objective: Minimize portfolio variance
                def portfolio_variance(weights):
                    return weights.T @ cov_matrix @ weights

                # Constraints
                constraints = [
                    {'type': 'eq', 'fun': lambda w: np.sum(w) - 1},  # Sum of weights = 1
                    {'type': 'ineq', 'fun': lambda w: target_return - (weights.T @ expected_returns)}  # Target return
                ]

                # Bounds (0 to 1)
                bounds = tuple((0, 1) for _ in range(n_assets))

                # Initial guess
                initial_weights = np.array([1/n_assets] * n_assets)

                # Optimize
                result = minimize(
                    portfolio_variance,
                    initial_weights,
                    method='SLSQP',
                    bounds=bounds,
                    constraints=constraints
                )

                if result.success:
                    optimal_weights = result.x
                    portfolio_volatility = np.sqrt(portfolio_variance(optimal_weights))
                    portfolio_return = optimal_weights @ expected_returns

                    return {
                        "weights": dict(zip(assets, optimal_weights)),
                        "portfolio_volatility": portfolio_volatility,
                        "portfolio_return": portfolio_return,
                        "optimized": True
                    }
            except Exception as e:
                print(f"Optimization error: {e}")

        # Fallback: Equal weight portfolio
        fallback_weights = {asset: 1/n_assets for asset in assets}
        return {
            "weights": fallback_weights,
            "portfolio_volatility": np.sqrt(fallback_weights @ cov_matrix @ np.array(list(fallback_weights.values()))),
            "portfolio_return": sum(fallback_weights.values()) * target_return / len(assets),
            "optimized": False,
            "error": str(e) if 'e' in locals() else "Optimization failed"
        }


class RiskParityOptimizer:
    """Risk parity portfolio optimization"""

    def __init__(self, config: Dict = None):
        self.config = config or {}

    def optimize_risk_parity(self, expected_returns: pd.Series,
                           cov_matrix: pd.DataFrame) -> Dict:
        """
        Optimize portfolio using risk parity

        Equal risk contribution from all assets

        Args:
            expected_returns: Expected returns
            cov_matrix: Covariance matrix

        Returns:
            Risk parity weights
        """
        assets = expected_returns.index
        n_assets = len(assets)

        # Calculate asset volatilities
        volatilities = np.sqrt(np.diag(cov_matrix))

        # Initialize equal weights
        weights = np.array([1/n_assets] * n_assets)

        # Risk parity optimization
        if HAS_OPTIMIZE:
            try:
                def risk_parity_objective(w, cov_matrix):
                    w_vol = np.sqrt(w.T @ cov_matrix @ w)
                    contribution = w * cov_matrix @ w / w_vol
                    return np.sum((contribution - np.mean(contribution)) ** 2)

                # Constraint: weights sum to 1
                constraints = {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}

                # Bounds: 0 to 1
                bounds = tuple((0, 1) for _ in range(n_assets))

                # Initial guess
                initial = np.array([1/n_assets] * n_assets)

                # Optimize
                result = minimize(
                    risk_parity_objective,
                    initial,
                    args=(cov_matrix,),
                    method='SLSQP',
                    bounds=bounds,
                    constraints=constraints
                )

                if result.success:
                    optimal_weights = result.x
                    return {
                        "weights": dict(zip(assets, optimal_weights)),
                        "optimized": True
                    }
            except Exception as e:
                print(f"Risk parity optimization error: {e}")

        # Fallback: Equal risk weight based on volatility
        total_risk = sum(volatilities)
        fallback_weights = {asset: vol / total_risk for asset, vol in zip(assets, volatilities)}
        return {
            "weights": fallback_weights,
            "optimized": False,
            "error": "Optimization failed"
        }


class BlackLittermanOptimizer:
    """Black-Litterman portfolio optimization"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.market_equilibrium = None

    def set_market_equilibrium(self, market_caps: pd.Series,
                              risk_free_rate: float = 0.02) -> None:
        """
        Set market equilibrium portfolio

        Args:
            market_caps: Market capitalizations
            risk_free_rate: Risk-free rate
        """
        total_cap = market_caps.sum()
        self.market_equilibrium = market_caps / total_cap

    def optimize_black_litterman(self, market_caps: pd.Series,
                                expected_returns: pd.Series,
                                confidence_level: float = 0.5) -> Dict:
        """
        Optimize portfolio using Black-Litterman model

        Combines market equilibrium with views

        Args:
            market_caps: Market capitalizations
            expected_returns: Investor views on returns
            confidence_level: Confidence in views

        Returns:
            Optimized portfolio weights
        """
        if self.market_equilibrium is None:
            self.set_market_equilibrium(market_caps)

        # Initialize covariance matrix (mock)
        cov_matrix = pd.DataFrame(
            np.eye(len(market_caps)),
            index=market_caps.index,
            columns=market_caps.index
        )

        # Combine market equilibrium with views
        tau = 0.025  # Confidence parameter

        # Calculate adjusted returns
        P = self._create_views_matrix(market_caps, expected_returns)
        Q = self._create_views_vector(market_caps, expected_returns)

        # Calculate adjusted weights
        omega = tau * cov_matrix
        P_inv_omega = np.linalg.inv(P.T @ omega @ P)
        mu_bl = np.linalg.inv((tau * cov_matrix + P_inv_omega)) @ (
            tau * cov_matrix @ self.market_equilibrium +
            P_inv_omega @ Q
        )

        # Convert to weights
        sigma = np.sqrt(np.diag(cov_matrix))
        weights_bl = mu_bl / sigma

        # Normalize
        weights_bl = weights_bl / weights_bl.sum()

        return {
            "weights": dict(zip(market_caps.index, weights_bl)),
            "method": "Black_Litterman",
            "confidence": confidence_level
        }

    def _create_views_matrix(self, market_caps: pd.Series,
                           expected_returns: pd.Series) -> np.ndarray:
        """Create views matrix"""
        n = len(market_caps)
        P = np.eye(n) * 0.5  # Mock views

        for symbol, view_return in expected_returns.items():
            idx = market_caps.index.get_loc(symbol)
            P[idx, idx] = 1.0  # Direct view

        return P

    def _create_views_vector(self, market_caps: pd.Series,
                           expected_returns: pd.Series) -> np.ndarray:
        """Create views vector"""
        Q = np.zeros(len(market_caps))

        for symbol, view_return in expected_returns.items():
            idx = market_caps.index.get_loc(symbol)
            Q[idx] = view_return

        return Q


class StrategyPerformanceDashboard:
    """Strategy performance monitoring and analysis dashboard"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.trades = []
        self.positions = []

    def record_trade(self, trade: Dict) -> None:
        """Record a trade for analysis"""
        self.trades.append(trade)

    def record_position(self, position: Dict) -> None:
        """Record a position for analysis"""
        self.positions.append(position)

    def analyze_performance(self) -> Dict:
        """Analyze overall strategy performance"""
        if not self.trades:
            return {"error": "No trades recorded"}

        # Calculate metrics
        trades_df = pd.DataFrame(self.trades)

        metrics = {
            "total_trades": len(self.trades),
            "win_rate": (trades_df['pnl'] > 0).sum() / len(self.trades),
            "avg_win": trades_df[trades_df['pnl'] > 0]['pnl'].mean(),
            "avg_loss": trades_df[trades_df['pnl'] < 0]['pnl'].mean(),
            "total_pnl": trades_df['pnl'].sum(),
            "sharpe_ratio": self._calculate_sharpe_ratio(trades_df['pnl']),
            "max_drawdown": self._calculate_max_drawdown(trades_df['equity'])
        }

        # Trade breakdown
        breakdown = trades_df.groupby('signal_direction')['pnl'].agg(['mean', 'count', 'std'])
        metrics['signal_breakdown'] = breakdown.to_dict()

        # Performance by symbol
        symbol_performance = trades_df.groupby('symbol').agg({
            'pnl': ['sum', 'count', 'mean'],
            'entry_price': 'first'
        })
        metrics['symbol_performance'] = symbol_performance.to_dict()

        return metrics

    def _calculate_sharpe_ratio(self, returns: pd.Series) -> float:
        """Calculate Sharpe ratio"""
        if len(returns) < 2:
            return 0.0

        annualized_return = returns.mean() * 252
        annualized_std = returns.std() * np.sqrt(252)

        if annualized_std > 0:
            return annualized_return / annualized_std
        return 0.0

    def _calculate_max_drawdown(self, equity: pd.Series) -> float:
        """Calculate maximum drawdown"""
        if len(equity) == 0:
            return 0.0

        cummax = equity.cummax()
        drawdown = (equity - cummax) / cummax
        return drawdown.min()

    def get_intraday_analysis(self, market_hours: Dict[str, Tuple[float, float]]) -> Dict:
        """Get intraday performance analysis"""
        if not self.trades:
            return {"error": "No trades recorded"}

        trades_df = pd.DataFrame(self.trades)

        # Calculate PnL by hour
        hourly_pnl = {}
        for hour, (start, end) in market_hours.items():
            mask = (trades_df['timestamp'].dt.hour >= start) & (trades_df['timestamp'].dt.hour < end)
            hourly_pnl[hour] = trades_df[mask]['pnl'].sum()

        # Calculate PnL by period
        period_pnl = {}
        periods = {
            'pre_open': (9, 9.5),
            'open_gap': (9.5, 10),
            'normal_session': (10, 15),
            'afternoon': (15, 16),
            'closing': (16, 16.5)
        }

        for period_name, (start, end) in periods.items():
            mask = (trades_df['timestamp'].dt.hour >= start) & (trades_df['timestamp'].dt.hour < end)
            period_pnl[period_name] = trades_df[mask]['pnl'].sum()

        return {
            "hourly_pnl": hourly_pnl,
            "period_pnl": period_pnl
        }

    def get_advice(self) -> str:
        """Generate trading advice based on performance"""
        if not self.trades:
            return "No data available for analysis"

        trades_df = pd.DataFrame(self.trades)

        if len(trades_df) < 5:
            return "Insufficient trading history for analysis"

        # Analyze performance
        win_rate = (trades_df['pnl'] > 0).sum() / len(trades_df)
        avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean()
        avg_loss = trades_df[trades_df['pnl'] < 0]['pnl'].mean()

        # Generate advice
        if win_rate > 0.6 and avg_win > avg_loss:
            advice = "Strong performance: Consider increasing position sizes within risk limits"
        elif win_rate > 0.5:
            advice = "Mixed performance: Analyze losing trades for improvement opportunities"
        elif win_rate < 0.4:
            advice = "Poor performance: Review strategy and risk parameters"
        else:
            advice = "Inconsistent performance: Review execution and market conditions"

        return advice
