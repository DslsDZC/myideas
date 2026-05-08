"""
Backtest Engine - Event-driven backtesting framework
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import copy

from ..data.datadb import DataHub
from ..factors.factor_library import FactorLibrary
from .alpha_engine import AlphaEngine, Signal
from .risk_manager import RiskManager, Position


class Order:
    """Trading order representation"""

    def __init__(self, symbol: str, order_type: str, quantity: int,
                 price: float, timestamp: datetime, side: str = "buy"):
        self.symbol = symbol
        self.order_type = order_type  # "market" or "limit"
        self.quantity = quantity
        self.price = price
        self.timestamp = timestamp
        self.side = side  # "buy" or "sell"
        self.status = "pending"  # "pending", "filled", "cancelled"
        self.fill_price = None

    def __str__(self):
        side = "BUY" if self.side == "buy" else "SELL"
        return f"{self.timestamp} {side} {self.quantity} {self.symbol} @ {self.price}"


class Trade:
    """Filled trade representation"""

    def __init__(self, order: Order, fill_price: float, commission: float):
        self.symbol = order.symbol
        self.order_type = order.order_type
        self.quantity = order.quantity
        self.price = fill_price
        self.commission = commission
        self.timestamp = order.timestamp
        self.side = order.side


class BacktestEngine:
    """Event-driven backtesting engine"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.datahub = DataHub(self.config)
        self.factor_library = FactorLibrary(self.config)
        self.risk_manager = RiskManager(self.config)

        # Backtest parameters
        self.initial_capital = self.config.get('initial_capital', 100000)
        self.commission_rate = self.config.get('commission_rate', 0.001)
        self.slippage_rate = self.config.get('slippage_rate', 0.001)

        # Performance tracking
        self.portfolio = {}
        self.equity_curve = []
        self.trades = []
        self.orders = []
        self.events = []

    def set_datafeed(self, datahub: DataHub, factor_library: FactorLibrary):
        """Set data and factor library"""
        self.datahub = datahub
        self.factor_library = factor_library

    def run(self, strategy_func: callable, universe: List[str],
            start_date: str, end_date: str, freq: str = "1d") -> Dict:
        """
        Run backtest

        Args:
            strategy_func: Function that receives data and returns signals
            universe: List of ticker symbols
            start_date: Backtest start date
            end_date: Backtest end date
            freq: Data frequency

        Returns:
            Backtest results dictionary
        """
        # Reset state
        self.portfolio = {}
        self.equity_curve = []
        self.trades = []
        self.orders = []
        self.events = []

        # Get date range
        start_dt = pd.to_datetime(start_date)
        end_dt = pd.to_datetime(end_date)

        # Initialize portfolio
        current_equity = self.initial_capital

        # Generate signals for each date
        current_date = start_dt
        while current_date <= end_dt:
            # Generate signals
            try:
                # Mock signal generation - in production, use your strategy
                signals = self._generate_signals_mock(universe, current_date)

                # Process signals
                for signal in signals:
                    self._process_signal(signal, current_date)

                # Record equity
                total_equity = self._calculate_total_equity()
                self.equity_curve.append({
                    "timestamp": current_date,
                    "equity": total_equity,
                    "portfolio_value": total_equity,
                    "trades": len(self.trades),
                    "orders": len(self.orders)
                })

            except Exception as e:
                print(f"Error on {current_date}: {e}")

            # Move to next date
            current_date += pd.Timedelta(days=1)

        # Create backtest results
        return self._create_results()

    def _generate_signals_mock(self, universe: List[str], date: datetime) -> List[Signal]:
        """
        Mock signal generation for backtesting

        In production, you would:
        1. Get factor data
        2. Run your strategy to generate signals
        3. Return actual signals
        """
        # Mock implementation - generate random signals for demonstration
        import random
        signals = []

        for symbol in universe:
            # Random signal generation for demo
            if random.random() > 0.7:  # 30% chance of signal
                direction = random.choice([-1, 0, 1])
                strength = random.uniform(-1, 1)
                confidence = random.uniform(0.5, 0.95)

                if direction != 0:
                    signal = Signal(
                        symbol=symbol,
                        timestamp=date,
                        direction=direction,
                        strength=strength,
                        confidence=confidence,
                        reasoning=f"Mock signal for {symbol}"
                    )
                    signals.append(signal)

        return signals

    def _process_signal(self, signal: Signal, timestamp: datetime):
        """Process a trading signal"""
        order = Order(
            symbol=signal.symbol,
            order_type="market",
            quantity=100,  # Fixed quantity for demo
            price=0.0,  # Will be filled at market price
            timestamp=timestamp,
            side="buy" if signal.direction > 0 else "sell"
        )

        self.orders.append(order)

        # Fill order
        fill_price = self._calculate_fill_price(signal.symbol, order)
        self._fill_order(order, fill_price, timestamp)

    def _calculate_fill_price(self, symbol: str, order: Order) -> float:
        """
        Calculate fill price with slippage

        Args:
            symbol: Ticker symbol
            order: Order to fill

        Returns:
            Fill price
        """
        try:
            # Get latest market data
            bars = self.datahub.get_bars(symbol, (order.timestamp - timedelta(days=1)).strftime('%Y-%m-%d'),
                                        order.timestamp.strftime('%Y-%m-%d'))
            if len(bars) > 0:
                last_close = bars['close'].iloc[-1]
                slippage = last_close * self.slippage_rate
                return last_close + slippage
        except Exception as e:
            print(f"Error calculating fill price: {e}")

        # Fallback
        return order.price

    def _fill_order(self, order: Order, fill_price: float, timestamp: datetime):
        """Fill an order"""
        # Calculate commission
        commission = fill_price * order.quantity * self.commission_rate

        # Update order
        order.fill_price = fill_price
        order.status = "filled"
        order.price = fill_price

        # Create trade
        trade = Trade(order, fill_price, commission)
        self.trades.append(trade)

        # Update portfolio
        if order.side == "buy":
            # Check if we have enough cash
            total_cost = fill_price * order.quantity + commission
            if total_cost <= self.initial_capital:
                self.portfolio[order.symbol] = Position(
                    symbol=order.symbol,
                    shares=order.quantity,
                    entry_price=fill_price,
                    current_price=fill_price,
                    unrealized_pnl=0.0,
                    unrealized_pnl_pct=0.0
                )
                self.initial_capital -= total_cost

        elif order.side == "sell":
            if order.symbol in self.portfolio:
                position = self.portfolio[order.symbol]
                total_value = fill_price * order.quantity - commission

                # Add to cash
                self.initial_capital += total_value

                # Remove position
                del self.portfolio[order.symbol]

                # Update position current price
                position.current_price = fill_price
                position.unrealized_pnl = total_value - (position.entry_price * position.shares)
                position.unrealized_pnl_pct = position.unrealized_pnl / (position.entry_price * position.shares)

    def _calculate_total_equity(self) -> float:
        """Calculate total portfolio equity"""
        # Cash value
        equity = self.initial_capital

        # Add current value of positions
        for symbol, position in self.portfolio.items():
            equity += position.current_price * position.shares

        return equity

    def _calculate_metrics(self) -> Dict:
        """Calculate performance metrics"""
        if len(self.equity_curve) < 2:
            return {}

        equity_df = pd.DataFrame(self.equity_curve)

        # Calculate returns
        equity_df['returns'] = equity_df['equity'].pct_change()

        # Basic metrics
        total_return = (equity_df['equity'].iloc[-1] / equity_df['equity'].iloc[0] - 1) * 100
        annualized_return = (1 + total_return / 100) ** (252 / len(equity_df)) - 1
        sharpe_ratio = equity_df['returns'].mean() / equity_df['returns'].std() * np.sqrt(252) if len(equity_df) > 1 else 0

        # Calculate drawdown
        equity_df['cummax'] = equity_df['equity'].cummax()
        equity_df['drawdown'] = (equity_df['equity'] - equity_df['cummax']) / equity_df['cummax']
        max_drawdown = equity_df['drawdown'].min() * 100

        # Win rate (simplified)
        win_trades = [t for t in self.trades if (t.side == 'buy' and t.order.price > 0)]
        win_rate = len(win_trades) / len(self.trades) if self.trades else 0

        return {
            "total_return": total_return,
            "annualized_return": annualized_return * 100,
            "sharpe_ratio": sharpe_ratio,
            "max_drawdown": max_drawdown,
            "win_rate": win_rate,
            "num_trades": len(self.trades),
            "num_orders": len(self.orders),
            "final_equity": equity_df['equity'].iloc[-1],
            "initial_equity": equity_df['equity'].iloc[0]
        }

    def _create_results(self) -> Dict:
        """Create backtest results dictionary"""
        metrics = self._calculate_metrics()

        return {
            "summary": metrics,
            "equity_curve": pd.DataFrame(self.equity_curve),
            "trades": pd.DataFrame([t.__dict__ for t in self.trades]),
            "orders": pd.DataFrame([o.__dict__ for o in self.orders]),
            "portfolio": self.portfolio
        }

    def set_slippage(self, rate: float):
        """Set slippage rate"""
        self.slippage_rate = rate

    def set_commission(self, rate: float):
        """Set commission rate"""
        self.commission_rate = rate
