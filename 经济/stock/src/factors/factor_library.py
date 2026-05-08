"""
Factor Library - Technical and Fundamental Factor Calculation
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..providers import DataProvider, FundamentalData


@dataclass
class FactorMetadata:
    name: str
    category: str  # 'technical', 'fundamental', 'sentiment'
    description: str
    calc_type: str  # 'vectorized', 'rolling'
    params: Dict


class Factor(ABC):
    """Abstract base class for factors"""

    def __init__(self, name: str, category: str, description: str, params: Dict = None):
        self.name = name
        self.category = category
        self.description = description
        self.params = params or {}
        self.metadata = FactorMetadata(name, category, description, "vectorized", self.params)

    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate factor values

        Args:
            data: DataFrame with OHLCV data (columns: open, high, low, close, volume, timestamp, symbol)

        Returns:
            Series with factor values
        """
        pass

    def get_signals(self, factor_values: pd.Series, threshold: float = 0.5) -> pd.Series:
        """
        Convert factor values to signals

        Args:
            factor_values: Calculated factor values
            threshold: Signal threshold

        Returns:
            Series with signals (-1: bearish, 0: neutral, 1: bullish)
        """
        signals = pd.Series(index=factor_values.index, dtype=int)

        for idx, val in factor_values.items():
            if val > threshold:
                signals[idx] = 1  # Bullish
            elif val < -threshold:
                signals[idx] = -1  # Bearish
            else:
                signals[idx] = 0  # Neutral

        return signals


class MovingAverageFactor(Factor):
    """Moving Average Factor"""

    def __init__(self, period: int = 20):
        super().__init__(
            name=f"MA{period}",
            category="technical",
            description=f"Moving average of period {period}",
            params={"period": period}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate moving average"""
        return data.groupby('symbol')['close'].transform(lambda x: x.rolling(
            window=self.params['period'], min_periods=1
        ).mean())


class RSIFactor(Factor):
    """Relative Strength Index Factor"""

    def __init__(self, period: int = 14):
        super().__init__(
            name=f"RSI{period}",
            category="technical",
            description=f"Relative Strength Index of period {period}",
            params={"period": period}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate RSI"""
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            delta = symbol_data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(
                window=self.params['period'], min_periods=1
            ).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(
                window=self.params['period'], min_periods=1
            ).mean()

            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            results[symbol_data.index] = rsi

        return results


class MACDFactor(Factor):
    """MACD (Moving Average Convergence Divergence) Factor"""

    def __init__(self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9):
        super().__init__(
            name=f"MACD",
            category="technical",
            description=f"MACD indicator (fast:{fast_period}, slow:{slow_period})",
            params={"fast_period": fast_period, "slow_period": slow_period, "signal_period": signal_period}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate MACD"""
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            ema_fast = symbol_data['close'].ewm(span=self.params['fast_period'], adjust=False).mean()
            ema_slow = symbol_data['close'].ewm(span=self.params['slow_period'], adjust=False).mean()

            macd = ema_fast - ema_slow
            results[symbol_data.index] = macd

        return results


class PEFactor(Factor):
    """Price-to-Earnings Ratio Factor"""

    def __init__(self):
        super().__init__(
            name="PE",
            category="fundamental",
            description="Price to Earnings Ratio",
            params={}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate PE ratio"""
        # Mock implementation - in production, use fundamental data
        # For now, use historical PE from price and historical EPS
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()
            # Mock PE calculation
            pe = symbol_data['close'] / (symbol_data['close'] * 0.1)  # Mock EPS
            results[symbol_data.index] = pe

        return results


class PBFactor(Factor):
    """Price-to-Book Ratio Factor"""

    def __init__(self):
        super().__init__(
            name="PB",
            category="fundamental",
            description="Price to Book Ratio",
            params={}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate PB ratio"""
        # Mock implementation
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()
            pb = symbol_data['close'] / (symbol_data['close'] * 0.3)  # Mock book value
            results[symbol_data.index] = pb

        return results


class VolatilityFactor(Factor):
    """Historical Volatility Factor"""

    def __init__(self, period: int = 20):
        super().__init__(
            name=f"Volatility{period}",
            category="technical",
            description=f"Annualized volatility of period {period}",
            params={"period": period}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate volatility"""
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            returns = symbol_data['close'].pct_change()
            volatility = returns.rolling(
                window=self.params['period'], min_periods=1
            ).std() * np.sqrt(252)  # Annualize
            results[symbol_data.index] = volatility

        return results


class VolumeRatioFactor(Factor):
    """Volume Ratio Factor"""

    def __init__(self):
        super().__init__(
            name="VolumeRatio",
            category="technical",
            description="Volume ratio to 20-day average",
            params={}
        )

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate volume ratio"""
        results = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            avg_volume = symbol_data['volume'].rolling(
                window=20, min_periods=1
            ).mean()

            volume_ratio = symbol_data['volume'] / avg_volume
            results[symbol_data.index] = volume_ratio

        return results


class FactorLibrary:
    """Repository and calculator for factors"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.factors = {}
        self._register_default_factors()

    def _register_default_factors(self):
        """Register default factors"""
        factors_to_register = [
            MovingAverageFactor(period=5),
            MovingAverageFactor(period=20),
            MovingAverageFactor(period=60),
            RSIFactor(period=14),
            MACDFactor(),
            VolatilityFactor(period=20),
            VolumeRatioFactor(),
            PEFactor(),
            PBFactor()
        ]

        for factor in factors_to_register:
            self.register(factor)

    def register(self, factor: Factor):
        """Register a factor"""
        self.factors[factor.name] = factor

    def get_factor(self, name: str) -> Factor:
        """Get a factor by name"""
        if name not in self.factors:
            raise ValueError(f"Factor {name} not registered")
        return self.factors[name]

    def compute_all(self, symbol: str, start: str, end: str, freq: str = "1d") -> pd.DataFrame:
        """
        Compute all registered factors for a symbol

        Args:
            symbol: Ticker symbol
            start: Start date
            end: End date
            freq: Frequency

        Returns:
            DataFrame with factor values
        """
        # Get price data
        data = pd.DataFrame()
        try:
            price_data = DataHub(self.config).get_bars(symbol, start, end, freq)
            price_data['symbol'] = symbol
            data = price_data
        except Exception as e:
            print(f"Error getting price data: {e}")
            return pd.DataFrame()

        if len(data) == 0:
            return pd.DataFrame()

        # Compute each factor
        factor_results = {}
        for factor_name, factor in self.factors.items():
            try:
                factor_values = factor.calculate(data)
                factor_results[factor_name] = factor_values
            except Exception as e:
                print(f"Error computing factor {factor_name}: {e}")

        # Combine into DataFrame
        result_df = data[['timestamp', 'close', 'symbol']].copy()
        for name, values in factor_results.items():
            result_df[name] = values

        return result_df

    def compute_selected(self, symbol: str, start: str, end: str, freq: str = "1d",
                         categories: List[str] = None) -> pd.DataFrame:
        """Compute factors by category"""
        if categories is None:
            categories = self.config.get('enabled_categories', ['technical', 'fundamental'])

        selected_factors = [f for f in self.factors.values() if f.category in categories]

        data = pd.DataFrame()
        try:
            price_data = DataHub(self.config).get_bars(symbol, start, end, freq)
            price_data['symbol'] = symbol
            data = price_data
        except Exception as e:
            print(f"Error getting price data: {e}")
            return pd.DataFrame()

        if len(data) == 0:
            return pd.DataFrame()

        factor_results = {}
        for factor in selected_factors:
            try:
                factor_values = factor.calculate(data)
                factor_results[factor.name] = factor_values
            except Exception as e:
                print(f"Error computing factor {factor.name}: {e}")

        result_df = data[['timestamp', 'close', 'symbol']].copy()
        for name, values in factor_results.items():
            result_df[name] = values

        return result_df

    def get_factor_metadata(self, name: str) -> FactorMetadata:
        """Get metadata for a factor"""
        return self.factors[name].metadata

    def get_all_metadata(self) -> Dict[str, FactorMetadata]:
        """Get metadata for all registered factors"""
        return {name: factor.metadata for name, factor in self.factors.items()}
