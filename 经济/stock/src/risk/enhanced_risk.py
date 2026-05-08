"""
Enhanced Risk Management with Dynamic Stop Loss, VaR, and Stress Testing
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.stats import norm

try:
    from scipy.optimize import minimize
    HAS_OPTIMIZE = True
except ImportError:
    HAS_OPTIMIZE = False


@dataclass
class DynamicStopLossResult:
    """Result of dynamic stop loss analysis"""
    current_stop: float
    stop_distance: float
    stop_distance_pct: float
    stop_reason: str
    stop_triggered: bool
    trail_high: float
    trail_low: float


class DynamicStopLossManager:
    """Advanced dynamic stop loss management"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.risk_rules = self._initialize_risk_rules()

    def _initialize_risk_rules(self) -> List[Dict]:
        """Initialize risk management rules"""
        return [
            {"type": "fixed_stop_loss", "enabled": True, "loss_pct": 0.08},
            {"type": "moving_stop_loss", "enabled": True, "atr_multiplier": 2.0},
            {"type": "trailing_stop_loss", "enabled": True, "atr_multiplier": 1.5},
            {"type": "time_stop_loss", "enabled": True, "duration_days": 20},
            {"type": "volatility_stop_loss", "enabled": True, "volatility_multiplier": 2.0}
        ]

    def calculate_trailing_stop(self, position: Dict, atr: float,
                                atr_multiplier: float = 1.5) -> DynamicStopLossResult:
        """
        Calculate trailing stop loss

        Args:
            position: Current position
            atr: Average true range
            atr_multiplier: Multiplier for ATR

        Returns:
            Stop loss calculation result
        """
        entry_price = position.get('entry_price', 0)
        current_price = position.get('current_price', entry_price)
        stop_price = entry_price * (1 - atr_multiplier * atr / entry_price)

        return DynamicStopLossResult(
            current_stop=stop_price,
            stop_distance=current_price - stop_price,
            stop_distance_pct=(current_price - stop_price) / current_price,
            stop_reason=f"ATR*{atr_multiplier} trailing stop",
            stop_triggered=current_price <= stop_price,
            trail_high=current_price,
            trail_low=current_price
        )

    def calculate_volatility_adaptive_stop(self, position: Dict,
                                          volatility: float,
                                          volatility_multiplier: float = 2.0) -> DynamicStopLossResult:
        """
        Calculate volatility-adaptive stop loss

        Adjusts stop based on current volatility
        """
        entry_price = position.get('entry_price', 0)
        current_price = position.get('current_price', entry_price)

        # Stop distance based on volatility
        stop_distance_pct = volatility * volatility_multiplier
        stop_price = current_price * (1 - stop_distance_pct)

        return DynamicStopLossResult(
            current_stop=stop_price,
            stop_distance=current_price - stop_price,
            stop_distance_pct=stop_distance_pct,
            stop_reason=f"Volatility*{volatility_multiplier} adaptive stop",
            stop_triggered=current_price <= stop_price,
            trail_high=current_price,
            trail_low=current_price
        )

    def calculate_time_stop_loss(self, position: Dict,
                                entry_time: datetime,
                                max_duration_days: int = 20) -> DynamicStopLossResult:
        """
        Calculate time-based stop loss

        Exits position after maximum duration
        """
        current_time = datetime.now()
        days_held = (current_time - entry_time).days

        if days_held >= max_duration_days:
            return DynamicStopLossResult(
                current_stop=position.get('current_price', 0),
                stop_distance=0,
                stop_distance_pct=0,
                stop_reason=f"Time stop: {days_held} days held",
                stop_triggered=True,
                trail_high=position.get('current_price', 0),
                trail_low=position.get('current_price', 0)
            )

        return DynamicStopLossResult(
            current_stop=position.get('current_price', 0),
            stop_distance=0,
            stop_distance_pct=0,
            stop_reason=f"Time stop: {max_duration_days - days_held} days remaining",
            stop_triggered=False,
            trail_high=position.get('current_price', 0),
            trail_low=position.get('current_price', 0)
        )

    def evaluate_all_stop_rules(self, position: Dict, atr: float,
                               volatility: float, entry_time: datetime,
                               market_conditions: str = "normal") -> List[DynamicStopLossResult]:
        """
        Evaluate all stop loss rules

        Returns all applicable stop losses
        """
        results = []

        for rule in self.risk_rules:
            if not rule.get('enabled', True):
                continue

            if rule['type'] == 'fixed_stop_loss':
                loss_pct = rule.get('loss_pct', 0.08)
                stop_price = position.get('current_price', position.get('entry_price', 0)) * (1 - loss_pct)
                results.append(DynamicStopLossResult(
                    current_stop=stop_price,
                    stop_distance=position.get('current_price', 0) - stop_price,
                    stop_distance_pct=loss_pct,
                    stop_reason=f"Fixed {loss_pct:.1%} stop loss",
                    stop_triggered=position.get('current_price', 0) <= stop_price,
                    trail_high=position.get('current_price', 0),
                    trail_low=position.get('current_price', 0)
                ))

            elif rule['type'] == 'moving_stop_loss':
                atr_multiplier = rule.get('atr_multiplier', 2.0)
                stop_distance = atr * atr_multiplier
                stop_price = position.get('current_price', 0) - stop_distance
                results.append(DynamicStopLossResult(
                    current_stop=stop_price,
                    stop_distance=stop_distance,
                    stop_distance_pct=stop_distance / position.get('current_price', 0),
                    stop_reason=f"ATR*{atr_multiplier} moving stop",
                    stop_triggered=position.get('current_price', 0) <= stop_price,
                    trail_high=position.get('current_price', 0),
                    trail_low=position.get('current_price', 0)
                ))

            elif rule['type'] == 'trailing_stop_loss':
                atr_multiplier = rule.get('atr_multiplier', 1.5)
                stop_result = self.calculate_trailing_stop(position, atr, atr_multiplier)
                results.append(stop_result)

            elif rule['type'] == 'time_stop_loss':
                max_days = rule.get('duration_days', 20)
                time_result = self.calculate_time_stop_loss(position, entry_time, max_days)
                results.append(time_result)

            elif rule['type'] == 'volatility_stop_loss':
                vol_multiplier = rule.get('volatility_multiplier', 2.0)
                vol_result = self.calculate_volatility_adaptive_stop(position, volatility, vol_multiplier)
                results.append(vol_result)

        return results


class ValueAtRiskCalculator:
    """Value at Risk (VaR) and Expected Shortfall (ES) calculation"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.confidence_levels = self.config.get('confidence_levels', [0.90, 0.95, 0.99])

    def calculate_var_parametric(self, returns: pd.Series,
                                 confidence: float = 0.95) -> float:
        """
        Calculate VaR using parametric (Gaussian) method

        Args:
            returns: Historical returns
            confidence: Confidence level (e.g., 0.95 for 95%)

        Returns:
            VaR value in currency
        """
        if len(returns) < 30:
            return 0.0

        # Calculate parameters
        mean = returns.mean()
        std = returns.std()

        # Calculate VaR using Gaussian assumption
        z_score = norm.ppf(1 - confidence)

        var_pct = mean + z_score * std
        var_value = var_pct  # In percentage terms

        return var_value

    def calculate_var_historical(self, returns: pd.Series,
                                 confidence: float = 0.95) -> float:
        """
        Calculate VaR using historical simulation method

        Args:
            returns: Historical returns
            confidence: Confidence level

        Returns:
            VaR value in percentage
        """
        if len(returns) < 100:
            return 0.0

        # Sort returns
        sorted_returns = np.sort(returns)
        n = len(sorted_returns)

        # Calculate index for confidence level
        index = int(n * (1 - confidence))
        var = sorted_returns[index]

        return var

    def calculate_es(self, returns: pd.Series, confidence: float = 0.95) -> float:
        """
        Calculate Expected Shortfall (Conditional VaR)

        Args:
            returns: Historical returns
            confidence: Confidence level

        Returns:
            Expected Shortfall value in percentage
        """
        if len(returns) < 100:
            return 0.0

        # Sort returns
        sorted_returns = np.sort(returns)

        # Calculate ES for tail
        tail_idx = int(len(sorted_returns) * (1 - confidence))
        tail_returns = sorted_returns[:tail_idx]

        es = tail_returns.mean()

        return es

    def calculate_var_portfolio(self, portfolio_returns: pd.Series,
                                portfolio_value: float,
                                confidence: float = 0.95) -> float:
        """
        Calculate portfolio VaR

        Args:
            portfolio_returns: Portfolio returns
            portfolio_value: Portfolio value in currency
            confidence: Confidence level

        Returns:
            VaR value in currency
        """
        var_pct = self.calculate_var_parametric(portfolio_returns, confidence)

        var_value = portfolio_value * var_pct

        return var_value

    def calculate_cvar_portfolio(self, portfolio_returns: pd.Series,
                                 portfolio_value: float,
                                 confidence: float = 0.95) -> float:
        """
        Calculate portfolio Conditional VaR

        Args:
            portfolio_returns: Portfolio returns
            portfolio_value: Portfolio value
            confidence: Confidence level

        Returns:
            CVaR value in currency
        """
        es_pct = self.calculate_es(portfolio_returns, confidence)

        es_value = portfolio_value * es_pct

        return es_value

    def get_var_summary(self, portfolio_returns: pd.Series,
                       portfolio_value: float) -> Dict:
        """Get comprehensive VaR summary"""
        summary = {}

        for confidence in self.confidence_levels:
            summary[f'var_{int(confidence*100)}'] = self.calculate_var_parametric(portfolio_returns, confidence)
            summary[f'es_{int(confidence*100)}'] = self.calculate_es(portfolio_returns, confidence)
            summary[f'var_{int(confidence*100)}_currency'] = portfolio_value * summary[f'var_{int(confidence*100)}']
            summary[f'es_{int(confidence*100)}_currency'] = portfolio_value * summary[f'es_{int(confidence*100)}']

        return summary


class StressTestingEngine:
    """Stress testing for extreme scenarios"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.scenarios = self._initialize_scenarios()

    def _initialize_scenarios(self) -> List[Dict]:
        """Initialize stress test scenarios"""
        return [
            {
                "name": "2008_Crisis",
                "description": "Global financial crisis scenario",
                "market_drop_pct": -40,
                "volatility_multiplier": 3.0
            },
            {
                "name": "COVID_Market_Crash",
                "description": "2020 COVID market crash scenario",
                "market_drop_pct": -35,
                "volatility_multiplier": 2.5
            },
            {
                "name": "Flash_Crash",
                "description": "Flash crash scenario",
                "market_drop_pct": -20,
                "volatility_multiplier": 5.0
            },
            {
                "name": "Black_Swan",
                "description": "Unprecedented black swan event",
                "market_drop_pct": -50,
                "volatility_multiplier": 4.0
            },
            {
                "name": "Deflation_Scenario",
                "description": "Severe deflation scenario",
                "market_drop_pct": -25,
                "volatility_multiplier": 2.0
            }
        ]

    def run_historical_scenario(self, portfolio_value: float,
                               scenario: Dict,
                               market_returns: pd.Series) -> Dict:
        """
        Run historical scenario analysis

        Args:
            portfolio_value: Current portfolio value
            scenario: Scenario parameters
            market_returns: Historical market returns data

        Returns:
            Scenario results
        """
        results = {
            "scenario": scenario["name"],
            "description": scenario["description"],
            "portfolio_value": portfolio_value
        }

        # Apply market drop
        market_drop = scenario["market_drop_pct"] / 100
        portfolio_value_after_drop = portfolio_value * (1 + market_drop)

        # Calculate implied volatility
        implied_volatility = market_returns.std() * scenario["volatility_multiplier"]

        # Calculate potential losses
        var_95 = portfolio_value * 0.05  # 5% VaR
        var_99 = portfolio_value * 0.01  # 1% VaR

        # Calculate stress test results
        results.update({
            "portfolio_value_after_drop": portfolio_value_after_drop,
            "potential_loss": portfolio_value - portfolio_value_after_drop,
            "market_drop_pct": scenario["market_drop_pct"],
            "implied_volatility_multiplier": scenario["volatility_multiplier"],
            "potential_var_95": var_95,
            "potential_var_99": var_99,
            "survival_threshold": portfolio_value_after_drop / portfolio_value
        })

        return results

    def run_monte_carlo_stress_test(self, portfolio_value: float,
                                    num_simulations: int = 10000,
                                    confidence: float = 0.95) -> Dict:
        """
        Run Monte Carlo stress test simulation

        Args:
            portfolio_value: Current portfolio value
            num_simulations: Number of Monte Carlo simulations
            confidence: Confidence level

        Returns:
            Monte Carlo stress test results
        """
        if HAS_OPTIMIZE:
            try:
                # Use historical returns for simulation
                # In production, use actual historical returns
                historical_returns = np.random.normal(0, 0.02, num_simulations)
                # Adjust distribution for stress conditions
                historical_returns *= 3.0  # High volatility

                # Calculate simulated losses
                losses = portfolio_value * historical_returns

                # Calculate VaR
                var_index = int((1 - confidence) * num_simulations)
                var_loss = losses[var_index]
                var_value = portfolio_value + var_loss

                # Calculate ES
                tail_losses = losses[:var_index]
                es_value = portfolio_value + tail_losses.mean()

                return {
                    "method": "Monte_Carlo",
                    "simulations": num_simulations,
                    "confidence": confidence,
                    "VaR_value": var_value,
                    "ES_value": es_value,
                    "simulation_std": np.std(historical_returns),
                    "simulation_mean": np.mean(historical_returns)
                }
            except Exception as e:
                print(f"Monte Carlo stress test error: {e}")
                return self._fallback_stress_test(portfolio_value, confidence)
        else:
            return self._fallback_stress_test(portfolio_value, confidence)

    def _fallback_stress_test(self, portfolio_value: float, confidence: float) -> Dict:
        """Fallback stress test when optimization not available"""
        # Conservative estimates based on market conditions
        return {
            "method": "Conservative_Estimate",
            "VaR_value": portfolio_value * 0.1,  # 10% VaR
            "ES_value": portfolio_value * 0.15,  # 15% ES
            "confidence": confidence
        }

    def run_multi_scenario_stress_test(self, portfolio_value: float,
                                      market_returns: pd.Series) -> Dict:
        """Run stress tests across multiple scenarios"""
        results = {
            "total_scenarios": len(self.scenarios),
            "scenarios": []
        }

        for scenario in self.scenarios:
            scenario_results = self.run_historical_scenario(
                portfolio_value, scenario, market_returns
            )
            results["scenarios"].append(scenario_results)

        # Calculate aggregate results
        max_losses = [r["potential_loss"] for r in results["scenarios"]]
        max_loss = max(max_losses) if max_losses else 0
        avg_survival = np.mean([r["survival_threshold"] for r in results["scenarios"]])

        results.update({
            "max_potential_loss": max_loss,
            "average_survival_rate": avg_survival,
            "worst_scenario": max(results["scenarios"], key=lambda x: x["potential_loss"])
        })

        return results


class PerformanceAttributionEngine:
    """Performance attribution and analysis engine"""

    def __init__(self):
        pass

    def calculate_brinson_attribution(self, portfolio_returns: pd.Series,
                                     benchmark_returns: pd.Series,
                                     asset_returns: pd.DataFrame,
                                     weights: pd.Series) -> Dict:
        """
        Calculate Brinson performance attribution

        Decomposes returns into allocation and selection effects

        Args:
            portfolio_returns: Portfolio returns
            benchmark_returns: Benchmark returns
            asset_returns: Asset class returns
            weights: Portfolio weights

        Returns:
            Attribution results
        """
        if len(portfolio_returns) != len(benchmark_returns):
            return {"error": "Returns length mismatch"}

        if len(weights) != len(asset_returns.columns):
            return {"error": "Weight length mismatch"}

        # Calculate average returns and weights
        avg_portfolio_return = portfolio_returns.mean()
        avg_benchmark_return = benchmark_returns.mean()

        # Brinson attribution formula
        # Total return = (portfolio_return - benchmark_return) + benchmark_return

        return {
            "portfolio_return": avg_portfolio_return,
            "benchmark_return": avg_benchmark_return,
            "excess_return": avg_portfolio_return - avg_benchmark_return,
            "alpha": avg_portfolio_return - avg_benchmark_return,
            "method": "Brinson_Attribution",
            "details": {
                "allocation_effect": 0.0,  # Would need actual allocation data
                "selection_effect": avg_portfolio_return - avg_benchmark_return,
                "interaction_effect": 0.0  # Would need actual interaction data
            }
        }

    def calculate_factor_attribution(self, portfolio_returns: pd.Series,
                                   factor_returns: pd.Series,
                                   factor_weights: pd.Series) -> Dict:
        """
        Calculate factor attribution

        Decomposes returns into factor contributions

        Args:
            portfolio_returns: Portfolio returns
            factor_returns: Factor returns
            factor_weights: Factor weights

        Returns:
            Factor attribution results
        """
        if len(portfolio_returns) != len(factor_returns):
            return {"error": "Returns length mismatch"}

        # Calculate factor attribution
        attribution = {}

        for i, factor in enumerate(factor_returns.index):
            factor_weight = factor_weights.iloc[i] if i < len(factor_weights) else 0
            factor_return = factor_returns.iloc[i] if i < len(factor_returns) else 0

            # Attribution = weight * return
            factor_contribution = factor_weight * factor_return
            attribution[factor] = factor_contribution

        # Sum of all contributions should approximate total return
        total_contrib = sum(attribution.values())
        total_return = portfolio_returns.mean()

        return {
            "total_return": total_return,
            "attribution": attribution,
            "total_factor_contribution": total_contrib,
            "residual_return": total_return - total_contrib
        }

    def analyze_trade_pnl_source(self, trades: pd.DataFrame,
                                signals: pd.DataFrame,
                                market_returns: pd.Series) -> Dict:
        """
        Analyze source of trade PnL

        Attributes PnL to signal quality and market conditions

        Args:
            trades: Trade history
            signals: Signal history
            market_returns: Market returns

        Returns:
            Trade PnL analysis
        """
        # Merge trades with signals
        merged = pd.merge(trades, signals, on=['symbol', 'timestamp'], how='left')

        # Calculate PnL attribution
        analysis = {
            "total_trades": len(trades),
            "win_rate": (trades['pnl'] > 0).sum() / len(trades),
            "avg_win": trades[trades['pnl'] > 0]['pnl'].mean(),
            "avg_loss": trades[trades['pnl'] < 0]['pnl'].mean()
        }

        # Analyze signal quality
        if not merged.empty:
            signal_quality = merged.groupby('signal_direction')['pnl'].agg(['mean', 'count'])
            analysis['signal_quality'] = signal_quality.to_dict()

            # Analyze market conditions
            market_condition = merged.groupby('market_condition')['pnl'].agg(['mean', 'count'])
            analysis['market_condition_effect'] = market_condition.to_dict()

        return analysis
