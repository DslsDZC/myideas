"""
Risk Manager - Position sizing, stop-loss, and risk controls
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from ..data.datadb import DataHub


@dataclass
class RiskRule:
    rule_type: str
    enabled: bool
    params: Dict


@dataclass
class Position:
    symbol: str
    shares: int
    entry_price: float
    current_price: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None


class RiskManager:
    """Risk management and position sizing system"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.risk_rules = self._initialize_rules()

    def _initialize_rules(self) -> List[RiskRule]:
        """Initialize default risk rules"""
        rules = []

        # Fixed stop-loss
        rules.append(RiskRule(
            rule_type="fixed_stop_loss",
            enabled=True,
            params={"loss_pct": 0.08}
        ))

        # Moving stop-loss
        rules.append(RiskRule(
            rule_type="moving_stop_loss",
            enabled=False,
            params={"atr_multiplier": 2.0}
        ))

        # Kelly position sizing
        rules.append(RiskRule(
            rule_type="kelly_position",
            enabled=True,
            params={"win_rate": 0.6, "risk_reward": 2.0}
        ))

        # Maximum drawdown control
        rules.append(RiskRule(
            rule_type="max_drawdown",
            enabled=True,
            params={"drawdown_limit": 0.15}
        ))

        # Max position size
        rules.append(RiskRule(
            rule_type="max_position_size",
            enabled=True,
            params={"max_shares": 1000}
        ))

        return rules

    def calculate_position_size(self, capital: float, signal: float,
                               volatility: float = 0.02,
                               risk_per_trade: float = 0.02) -> float:
        """
        Calculate position size based on risk management rules

        Args:
            capital: Available capital
            signal: Trading signal strength (-1 to 1)
            volatility: Current market volatility
            risk_per_trade: Percentage of capital to risk per trade

        Returns:
            Suggested position size in dollars
        """
        # Get risk rule configuration
        kelly_rule = next((r for r in self.risk_rules if r.rule_type == "kelly_position"), None)

        if kelly_rule and kelly_rule.enabled:
            # Kelly criterion-based sizing
            win_rate = kelly_rule.params.get("win_rate", 0.6)
            risk_reward = kelly_rule.params.get("risk_reward", 2.0)

            # Kelly fraction
            kelly_fraction = (win_rate * risk_reward - (1 - win_rate)) / risk_reward

            # Use minimum of Kelly fraction and risk_per_trade
            position_fraction = min(kelly_fraction, risk_per_trade)
        else:
            # Use risk_per_trade directly
            position_fraction = risk_per_trade

        # Adjust for signal strength
        adjusted_fraction = position_fraction * abs(signal)

        # Calculate position size
        position_size = capital * adjusted_fraction

        # Apply max position size limit if configured
        max_rule = next((r for r in self.risk_rules if r.rule_type == "max_position_size"), None)
        if max_rule and max_rule.enabled:
            max_shares = max_rule.params.get("max_shares", 1000)
            max_value = max_shares * position_size / capital
            position_size = min(position_size, max_value)

        return position_size

    def check_stop_loss(self, position: Position, rule_type: str) -> bool:
        """
        Check if a stop-loss condition is met

        Args:
            position: Current position
            rule_type: Type of stop-loss rule

        Returns:
            True if stop-loss should be triggered
        """
        rule = next((r for r in self.risk_rules if r.rule_type == rule_type), None)

        if not rule or not rule.enabled:
            return False

        if rule_type == "fixed_stop_loss":
            loss_pct = rule.params.get("loss_pct", 0.08)
            pnl_pct = (position.current_price - position.entry_price) / position.entry_price

            return pnl_pct <= -loss_pct

        elif rule_type == "moving_stop_loss":
            atr_multiplier = rule.params.get("atr_multiplier", 2.0)
            # For moving stop-loss, would use ATR
            # This is a simplified implementation
            return False

        return False

    def calculate_var(self, portfolio: Dict[str, Position],
                     confidence: float = 0.95) -> float:
        """
        Calculate Value at Risk (VaR)

        Args:
            portfolio: Current portfolio positions
            confidence: Confidence level (e.g., 0.95 for 95%)

        Returns:
            VaR value in dollars
        """
        if not portfolio:
            return 0.0

        # Calculate portfolio variance
        var = 0.0
        for symbol, position in portfolio.items():
            var += (position.current_price * position.shares) ** 2

        # Calculate standard deviation (simplified)
        std = np.sqrt(var)

        # Calculate VaR using confidence interval
        var_value = std * np.percentile(np.random.normal(0, 1, 1000), 100 * (1 - confidence))

        return abs(var_value)

    def calculate_cvar(self, portfolio: Dict[str, Position],
                      confidence: float = 0.95) -> float:
        """
        Calculate Conditional VaR (CVaR) / Expected Shortfall

        Args:
            portfolio: Current portfolio positions
            confidence: Confidence level

        Returns:
            CVaR value in dollars
        """
        if not portfolio:
            return 0.0

        var = self.calculate_var(portfolio, confidence)

        # Simplified CVaR calculation
        cvar = var * 1.5

        return cvar

    def check_max_drawdown(self, equity_curve: pd.Series,
                          threshold: float = 0.15) -> Tuple[bool, float]:
        """
        Check if portfolio has exceeded maximum drawdown

        Args:
            equity_curve: Historical equity curve
            threshold: Maximum allowed drawdown

        Returns:
            Tuple of (exceeded, current_drawdown)
        """
        if len(equity_curve) < 2:
            return False, 0.0

        # Calculate running maximum
        running_max = equity_curve.expanding().max()

        # Calculate drawdown
        drawdown = (equity_curve - running_max) / running_max

        current_drawdown = drawdown.min()

        return current_drawdown <= -threshold, current_drawdown

    def portfolio_risk_score(self, portfolio: Dict[str, Position],
                            equity_curve: pd.Series = None) -> float:
        """
        Calculate overall portfolio risk score (0 to 1)

        Args:
            portfolio: Current portfolio
            equity_curve: Historical equity curve

        Returns:
            Risk score (0 = low risk, 1 = high risk)
        """
        if not portfolio:
            return 0.0

        # Calculate diversification score
        num_positions = len(portfolio)
        max_positions = 10
        diversification = min(1.0, num_positions / max_positions)

        # Calculate concentration risk (largest position percentage)
        total_value = sum(p.current_price * p.shares for p in portfolio.values())
        if total_value == 0:
            return 0.0

        max_position_value = max(p.current_price * p.shares for p in portfolio.values())
        concentration = max_position_value / total_value

        # Calculate total risk from positions
        total_risk = 0.0
        for position in portfolio.values():
            # Risk based on unrealized PnL
            total_risk += abs(position.unrealized_pnl_pct)

        # Normalize risk score
        risk_score = (
            concentration * 0.5 +
            (total_risk / 100) * 0.3 +
            (1.0 - diversification) * 0.2
        )

        return min(1.0, risk_score)

    def risk_parity_weights(self, portfolio: Dict[str, Position]) -> Dict[str, float]:
        """
        Calculate risk parity weights for portfolio

        Args:
            portfolio: Current portfolio

        Returns:
            Dictionary mapping symbols to weights
        """
        if not portfolio:
            return {}

        # Calculate each position's contribution to portfolio risk
        risk_contributions = {}

        total_risk = 0.0

        for symbol, position in portfolio.items():
            # Risk contribution based on position size and volatility
            position_value = position.current_price * position.shares
            risk_contributions[symbol] = position_value
            total_risk += position_value

        # Calculate weights
        weights = {sym: contrib / total_risk for sym, contrib in risk_contributions.items()}

        return weights

    def validate_signal(self, signal: float, symbol: str) -> Dict[str, Any]:
        """
        Validate trading signal against risk rules

        Args:
            signal: Trading signal strength
            symbol: Ticker symbol

        Returns:
            Dictionary with validation results
        """
        validation = {
            "symbol": symbol,
            "signal": signal,
            "valid": True,
            "warnings": [],
            "constraints": {}
        }

        # Check max position size
        max_rule = next((r for r in self.risk_rules if r.rule_type == "max_position_size"), None)
        if max_rule and max_rule.enabled:
            max_shares = max_rule.params.get("max_shares", 1000)
            validation["constraints"]["max_shares"] = max_shares

        return validation
