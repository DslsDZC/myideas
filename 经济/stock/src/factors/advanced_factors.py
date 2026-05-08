"""
Enhanced Factor Library with Advanced Features
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass
from scipy import stats
from scipy.signal import find_peaks

from ..data.datadb import DataProvider, FundamentalData
from ..data.altdata.altdata_provider import AlternativeDataPipeline


@dataclass
class FactorResult:
    """Result of factor calculation"""
    factor_name: str
    values: pd.Series
    metadata: Dict
    quality_score: float


@dataclass
class FactorPerformance:
    """Factor performance metrics"""
    factor_name: str
    ic_mean: float
    ic_std: float
    ir: float
    decay: float
    top_quartile_return: float
    bottom_quartile_return: float
    turnover: float
    capacity: float


class BarraStyleFactor:
    """Barra style factor implementation"""

    def __init__(self, factor_name: str, category: str = "style"):
        self.name = factor_name
        self.category = category

    def calculate_market_cap_factor(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate market capitalization factor

        Based on CNE6 market cap style factor
        """
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            if len(symbol_data) == 0:
                continue

            # Calculate market cap (mock using price * volume)
            price = symbol_data['close'].iloc[-1]
            volume = symbol_data['volume'].sum()

            # Simplified market cap calculation
            market_cap = price * volume

            # Normalize within symbol
            values[symbol_data.index] = 0.5  # Mock normalization

        return values

    def calculate_beta_factor(self, data: pd.DataFrame, market_benchmark: pd.DataFrame) -> pd.Series:
        """
        Calculate beta factor (market sensitivity)

        Based on CNE6 beta style factor
        """
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()
            benchmark_data = market_benchmark

            if len(symbol_data) < 20 or len(benchmark_data) < 20:
                continue

            # Calculate beta using regression
            returns = symbol_data['close'].pct_change().dropna()
            market_returns = benchmark_data['close'].pct_change().dropna()

            common_index = returns.index.intersection(market_returns.index)

            if len(common_index) > 0:
                returns_common = returns.loc[common_index]
                market_returns_common = market_returns.loc[common_index]

                slope, intercept, rvalue, _, _ = stats.linregress(
                    market_returns_common.values, returns_common.values
                )

                values[symbol_data.index] = slope

        return values

    def calculate_value_factor(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate value factor (dividend yield, book-to-price)

        Based on CNE6 value style factor
        """
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            if len(symbol_data) < 20:
                continue

            # Mock value calculation using price ratios
            price = symbol_data['close'].iloc[-1]
            price_200dma = symbol_data['close'].rolling(200).mean().iloc[-1]

            value_score = (price - price_200dma) / price_200dma

            values[symbol_data.index] = value_score

        return values

    def calculate_growth_factor(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate growth factor (earnings growth, revenue growth)

        Based on CNE6 growth style factor
        """
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            if len(symbol_data) < 20:
                continue

            # Mock growth calculation
            price = symbol_data['close'].iloc[-1]
            price_52w_low = symbol_data['close'].min()

            growth_score = (price - price_52w_low) / price_52w_low

            values[symbol_data.index] = growth_score

        return values


class FactorNeutralizer:
    """Factor neutralization and decontamination"""

    @staticmethod
    def industry_neutralize(factor_values: pd.Series, industry_codes: pd.Series) -> pd.Series:
        """
        Neutralize factor by industry

        Removes industry-specific effects from factor values
        """
        # Mock implementation - in production, use industry classification data
        neutralized = factor_values.copy()

        for industry in industry_codes.unique():
            industry_mask = industry_codes == industry
            industry_values = factor_values[industry_mask]

            if len(industry_values) > 0:
                industry_mean = industry_values.mean()
                industry_std = industry_values.std()

                # Normalize within industry
                if industry_std > 0:
                    neutralized[industry_mask] = (factor_values[industry_mask] - industry_mean) / industry_std

        return neutralized

    @staticmethod
    def market_cap_neutralize(factor_values: pd.Series, market_caps: pd.Series) -> pd.Series:
        """
        Neutralize factor by market cap

        Removes size bias from factor values
        """
        neutralized = factor_values.copy()

        # Convert market caps to deciles
        market_deciles = pd.qcut(market_caps, q=5, labels=False, duplicates='drop')

        for decile in range(5):
            decile_mask = market_deciles == decile
            decile_values = factor_values[decile_mask]

            if len(decile_values) > 0:
                decile_mean = decile_values.mean()
                decile_std = decile_values.std()

                # Normalize within decile
                if decile_std > 0:
                    neutralized[decile_mask] = (factor_values[decile_mask] - decile_mean) / decile_std

        return neutralized

    @staticmethod
    def portfolio_neutralize(factor_values: pd.Series, portfolio_weights: pd.Series) -> pd.Series:
        """
        Neutralize factor by portfolio exposure

        Ensures factor is uncorrelated with portfolio construction
        """
        neutralized = factor_values.copy()

        # Remove systematic exposure
        weights_sum = portfolio_weights.sum()
        if weights_sum > 0:
            weighted_avg = (factor_values * portfolio_weights).sum() / weights_sum
            neutralized = factor_values - weighted_avg

        return neutralized


class FactorMonitor:
    """Real-time factor performance monitoring"""

    def __init__(self, lookback_period: int = 60):
        self.lookback_period = lookback_period
        self.factor_history = {}

    def calculate_ic(self, factor_values: pd.Series, future_returns: pd.Series) -> float:
        """
        Calculate Information Coefficient (IC)

        IC measures correlation between factor values and future returns
        """
        # Ensure aligned data
        common_idx = factor_values.index.intersection(future_returns.index)

        if len(common_idx) < 10:
            return 0.0

        factor_aligned = factor_values.loc[common_idx]
        returns_aligned = future_returns.loc[common_idx]

        # Calculate rolling IC
        ic = factor_aligned.corr(returns_aligned)

        return ic

    def calculate_rolling_ic_series(self, factor_values: pd.Series,
                                    future_returns: pd.Series,
                                    window: int = 20) -> pd.Series:
        """
        Calculate rolling IC series

        Tracks factor effectiveness over time
        """
        ic_series = pd.Series(index=factor_values.index, dtype=float)

        for i in range(window, len(factor_values)):
            window_data = factor_values.iloc[i-window:i]
            window_returns = future_returns.iloc[i-window:i]

            common_idx = window_data.index.intersection(window_returns.index)

            if len(common_idx) >= 5:
                window_factor = window_data.loc[common_idx]
                window_return = window_returns.loc[common_idx]

                if len(window_factor) >= 5 and len(window_return) >= 5:
                    ic = window_factor.corr(window_return)
                    ic_series.iloc[i] = ic

        return ic_series

    def calculate_rolling_turnover(self, factor_values: pd.Series,
                                  threshold: float = 0.5) -> pd.Series:
        """
        Calculate rolling turnover

        Measures how often factor rankings change
        """
        turnover = pd.Series(index=factor_values.index, dtype=float)

        for i in range(10, len(factor_values)):
            window_data = factor_values.iloc[:i+1]

            # Calculate current ranking
            current_ranking = window_data.groupby('symbol').rank(method='first')

            # Calculate previous ranking
            prev_window = window_data.iloc[:-1]
            prev_ranking = prev_window.groupby('symbol').rank(method='first')

            # Calculate turnover
            turnover_rate = 1 - (current_ranking == prev_ranking).sum() / (2 * len(current_ranking))

            turnover.iloc[i] = turnover_rate

        return turnover

    def detect_factor_decay(self, ic_series: pd.Series) -> float:
        """
        Detect factor decay rate

        Measures how quickly factor effectiveness deteriorates
        """
        if len(ic_series) < 20:
            return 0.0

        # Calculate slope of decay
        ic_linear = ic_series.rolling(window=min(20, len(ic_series)), min_periods=1).mean()

        if len(ic_linear) >= 2:
            slope, _, _, _, _ = stats.linregress(range(len(ic_linear)), ic_linear.values)
            return -slope  # Negative slope indicates decay

        return 0.0

    def run_factor_backtest(self, factor_values: pd.Series,
                           future_returns: pd.Series,
                           position_size: float = 0.5) -> Dict:
        """
        Run factor-based backtest

        Tests factor effectiveness using standard portfolio construction
        """
        # Prepare data
        common_idx = factor_values.index.intersection(future_returns.index)
        factor_data = factor_values.loc[common_idx]
        return_data = future_returns.loc[common_idx]

        # Calculate long/short portfolio
        long_portfolio = []
        short_portfolio = []

        for date in common_idx:
            if date in return_data.index:
                # Rank stocks by factor
                daily_factors = factor_data.loc[:date]

                # Select top and bottom deciles
                long_stocks = daily_factors.nlargest(10, key=lambda x: x if isinstance(x, pd.Series) else daily_factors.index.isin([x]))
                short_stocks = daily_factors.nsmallest(10, key=lambda x: x if isinstance(x, pd.Series) else daily_factors.index.isin([x]))

                long_portfolio.extend(long_stocks)
                short_portfolio.extend(short_stocks)

        # Calculate performance
        long_avg = np.mean([v for v in long_portfolio if isinstance(v, pd.Series)])
        short_avg = np.mean([v for v in short_portfolio if isinstance(v, pd.Series)])

        if short_avg != 0:
            factor_return = (long_avg - short_avg) / short_avg
        else:
            factor_return = 0.0

        return {
            "factor_return": factor_return,
            "long_avg_factor": long_avg,
            "short_avg_factor": short_avg,
            "number_of_signals": len(long_portfolio)
        }


class AdvancedFactorLibrary:
    """Enhanced factor library with advanced features"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.factors = {}
        self.perf_monitor = FactorMonitor()
        self.alt_data_pipeline = AlternativeDataPipeline()

        # Register Barra-style factors
        self._register_barra_factors()

    def _register_barra_factors(self):
        """Register Barra style factors"""
        barra_factors = [
            BarraStyleFactor("market_cap", "style"),
            BarraStyleFactor("beta", "style"),
            BarraStyleFactor("value", "value"),
            BarraStyleFactor("growth", "growth")
        ]

        for factor in barra_factors:
            self.register(factor)

    def register(self, factor):
        """Register a factor"""
        self.factors[factor.name] = factor

    def calculate_high_frequency_factors(self, tick_data: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        Calculate high-frequency factors from tick data

        Minute-level order flow and volume data
        """
        factors = {}

        if len(tick_data) == 0:
            return factors

        # Calculate order flow imbalance
        if 'bid' in tick_data.columns and 'ask' in tick_data.columns:
            bid_ask_diff = tick_data['ask'] - tick_data['bid']

            # High frequency volume imbalance
            volume_imbalance = tick_data.groupby(tick_data.index.floor('1min'))['size'].sum()
            bid_volume = tick_data.groupby(tick_data.index.floor('1min'))['bid_size'].sum()
            ask_volume = tick_data.groupby(tick_data.index.floor('1min'))['ask_size'].sum()

            imbalances = (bid_volume - ask_volume) / (bid_volume + ask_volume)

            factors['vwap_imbalance'] = imbalances
            factors['order_flow'] = bid_ask_diff

        # Calculate volume weighted price
        if 'price' in tick_data.columns and 'volume' in tick_data.columns:
            vwap = (tick_data['price'] * tick_data['volume']).groupby(tick_data.index.floor('1min')).sum() / tick_data['volume'].groupby(tick_data.index.floor('1min')).sum()
            factors['vwap'] = vwap

        # Calculate price impact
        price_changes = tick_data['price'].diff().abs()
        volume_impact = price_changes / tick_data['size']

        factors['price_impact'] = volume_impact

        return factors

    def calculate_autoencoder_factors(self, price_data: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        Generate factors using autoencoder features

        Detects non-linear patterns in price series
        """
        factors = {}

        # Mock implementation - in production, use trained autoencoder
        # Extract feature from price series
        for symbol in price_data['symbol'].unique():
            symbol_data = price_data[price_data['symbol'] == symbol].copy()

            if len(symbol_data) < 100:
                continue

            # Calculate rolling statistics
            returns = symbol_data['close'].pct_change()
            rolling_std = returns.rolling(20).std()

            # Normalize
            normalized_std = rolling_std / (rolling_std + 1e-6)

            factors[f'autoenc_{symbol}'] = normalized_std

        return factors

    def calculate_symbolic_factors(self, price_data: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        Generate symbolic expression factors

        Uses symbolic regression to find complex patterns
        """
        factors = {}

        # Mock symbolic regression - in production, use PySR
        for symbol in price_data['symbol'].unique():
            symbol_data = price_data[price_data['symbol'] == symbol].copy()

            if len(symbol_data) < 30:
                continue

            # Mock complex expression: MA5 * MA20 - MA60
            ma5 = symbol_data['close'].rolling(5).mean()
            ma20 = symbol_data['close'].rolling(20).mean()
            ma60 = symbol_data['close'].rolling(60).mean()

            complex_factor = ma5 * ma20 - ma60

            factors[f'symbolic_{symbol}'] = complex_factor

        return factors

    def calculate_alternative_data_factors(self, symbol: str) -> Dict[str, pd.Series]:
        """
        Calculate factors from alternative data sources

        Satellite, credit, logistics, etc.
        """
        factors = {}

        # Generate signal from alternative data
        alt_signal = self.alt_data_pipeline.generate_alt_data_signal(symbol, pd.Timestamp.now())

        # Time series for the symbol
        ts_data = self.alt_data_pipeline.get_time_series_alt_data(symbol, days=30)

        if len(ts_data) > 0:
            factors['alt_signal'] = ts_data['signal_score']
            factors['alt_momentum'] = ts_data['signal_score'].pct_change(5)

        return factors

    def neutralize_factors(self, factor_values: pd.DataFrame,
                          neutralization_type: str = "industry") -> pd.DataFrame:
        """
        Apply factor neutralization

        Removes unwanted correlations from factor values
        """
        neutralized = factor_values.copy()

        if neutralization_type == "industry":
            # Mock industry neutralization
            for col in neutralized.columns:
                if col in ['symbol', 'timestamp']:
                    continue

                neutralized[col] = FactorNeutralizer.industry_neutralize(
                    neutralized[col],
                    neutralized['industry'] if 'industry' in neutralized.columns else pd.Series(0, index=neutralized.index)
                )

        elif neutralization_type == "market_cap":
            # Mock market cap neutralization
            for col in neutralized.columns:
                if col in ['symbol', 'timestamp']:
                    continue

                neutralized[col] = FactorNeutralizer.market_cap_neutralize(
                    neutralized[col],
                    neutralized['market_cap'] if 'market_cap' in neutralized.columns else pd.Series(1, index=neutralized.index)
                )

        return neutralized

    def monitor_factor_performance(self, factor_values: pd.Series,
                                  future_returns: pd.Series) -> FactorPerformance:
        """
        Monitor and analyze factor performance

        Calculates IC, IR, decay, etc.
        """
        # Calculate IC
        ic = self.perf_monitor.calculate_ic(factor_values, future_returns)

        # Rolling IC series
        rolling_ic = self.perf_monitor.calculate_rolling_ic_series(
            factor_values, future_returns, window=20
        )

        # Decay rate
        decay = self.perf_monitor.detect_factor_decay(rolling_ic)

        # Calculate return deciles
        # Split factor values into quartiles
        if len(factor_values) > 20:
            quintile_returns = []

            for quintile in range(5):
                quintile_mask = (factor_values.rank(pct=True) > quintile * 0.2) & \
                               (factor_values.rank(pct=True) <= (quintile + 1) * 0.2)

                quintile_idx = factor_values[quintile_mask].index.intersection(future_returns.index)

                if len(quintile_idx) > 5:
                    quintile_ret = future_returns[quintile_idx].mean()
                    quintile_returns.append(quintile_ret)

            if len(quintile_returns) > 0:
                top_return = max(quintile_returns)
                bottom_return = min(quintile_returns)
            else:
                top_return = 0.0
                bottom_return = 0.0
        else:
            top_return = 0.0
            bottom_return = 0.0

        # Turnover rate
        turnover = self.perf_monitor.calculate_rolling_turnover(factor_values)

        performance = FactorPerformance(
            factor_name=factor_values.name if hasattr(factor_values, 'name') else 'unknown',
            ic_mean=ic,
            ic_std=rolling_ic.std() if len(rolling_ic) > 0 else 0.0,
            ir=ic / (rolling_ic.std() if len(rolling_ic) > 0 else 1.0),
            decay=decay,
            top_quartile_return=top_return,
            bottom_quartile_return=bottom_return,
            turnover=turnover.iloc[-1] if len(turnover) > 0 else 0.0,
            capacity=0.0  # Would calculate from AUM and trading costs
        )

        return performance
