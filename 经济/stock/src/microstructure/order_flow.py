"""
Microstructure Analysis and Order Flow Analysis
订单流分析与微观结构分析模块
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.signal import filtfilt
from scipy.signal.windows import gaussian
import matplotlib.pyplot as plt


@dataclass
class OrderFlowMetrics:
    """Order flow metrics"""
    obi: float  # Order Balance Indicator
    obi_percentile: float
    volume_profile: Dict[str, float]
    vwap_bullish: float
    vwap_bearish: float
    buy_volume_ratio: float
    sell_volume_ratio: float
    absorption: float


@dataclass
class OrderFlowImbalanceResult:
    """Order flow imbalance analysis result"""
    current_obi: float
    trend: str
    strength: float
    volume_pressure: str
    confidence: float
    signal: str
    metadata: Dict


class OrderFlowImbalanceAnalyzer:
    """Order Flow Imbalance (OBI) Analyzer"""

    def __init__(self, window_size: int = 20, confidence_threshold: float = 1.5):
        self.window_size = window_size
        self.confidence_threshold = confidence_threshold
        self._calculate_rolling_stats = None

    def calculate_obi(self, bid_volume: pd.Series, ask_volume: pd.Series,
                     timestamp: pd.Series) -> OrderFlowMetrics:
        """
        Calculate Order Balance Indicator (OBI)

        OBI measures net buying pressure by comparing bid and ask volumes
        """
        # Calculate volume differences
        volume_diff = bid_volume - ask_volume
        total_volume = bid_volume + ask_volume

        # Calculate order flow imbalance ratio
        obi = volume_diff / total_volume if total_volume > 0 else 0

        # Calculate percentile for market state
        obi_percentile = (volume_diff > volume_diff.quantile(0.75)).astype(int)

        # Calculate volume ratios
        buy_ratio = bid_volume.sum() / total_volume.sum()
        sell_ratio = ask_volume.sum() / total_volume.sum()

        # Calculate VWAP bias
        vwap_bullish = bid_volume.sum() / bid_volume.sum() if bid_volume.sum() > 0 else 0
        vwap_bearish = ask_volume.sum() / ask_volume.sum() if ask_volume.sum() > 0 else 0

        # Calculate absorption (how much volume is absorbed)
        avg_bid = bid_volume.mean()
        avg_ask = ask_volume.mean()
        absorption = (avg_bid - avg_ask) / avg_bid if avg_bid > 0 else 0

        metrics = OrderFlowMetrics(
            obi=obi,
            obi_percentile=obi_percentile,
            volume_profile=self._calculate_volume_profile(bid_volume, ask_volume),
            vwap_bullish=vwap_bullish,
            vwap_bearish=vwap_bearish,
            buy_volume_ratio=buy_ratio,
            sell_volume_ratio=sell_ratio,
            absorption=absorption
        )

        return metrics

    def calculate_rolling_obi(self, bid_volume: pd.Series, ask_volume: pd.Series,
                            window: int = 20) -> pd.Series:
        """
        Calculate rolling OBI over time window
        """
        obi_series = pd.Series(index=bid_volume.index, dtype=float)

        for i in range(window, len(bid_volume)):
            window_bid = bid_volume.iloc[i-window:i]
            window_ask = ask_volume.iloc[i-window:i]

            total_volume = window_bid.sum() + window_ask.sum()
            if total_volume > 0:
                obi = (window_bid.sum() - window_ask.sum()) / total_volume
            else:
                obi = 0

            obi_series.iloc[i] = obi

        return obi_series

    def _calculate_volume_profile(self, bid_volume: pd.Series, ask_volume: pd.Series) -> Dict[str, float]:
        """Calculate volume profile by price levels"""
        profile = {}

        # Group by price levels
        bid_levels = bid_volume.groupby(lambda x: round(x, 2))
        ask_levels = ask_volume.groupby(lambda x: round(x, 2))

        # Calculate volume at each level
        for level, volume in bid_levels:
            profile[f'bid_{level}'] = volume.sum()

        for level, volume in ask_levels:
            profile[f'ask_{level}'] = volume.sum()

        return profile

    def analyze_order_flow_pressure(self, obi: float, window_obi: pd.Series) -> OrderFlowImbalanceResult:
        """
        Analyze order flow pressure and generate signals

        Args:
            obi: Current OBI value
            window_obi: Rolling OBI values over time window

        Returns:
            Order flow analysis result
        """
        # Calculate trend (z-score of OBI)
        z_score = (obi - window_obi.mean()) / window_obi.std() if window_obi.std() > 0 else 0

        # Determine trend direction
        if z_score > self.confidence_threshold:
            trend = "STRONG_BULLISH"
        elif z_score > self.confidence_threshold * 0.5:
            trend = "BULLISH"
        elif z_score < -self.confidence_threshold:
            trend = "STRONG_BEARISH"
        elif z_score < -self.confidence_threshold * 0.5:
            trend = "BEARISH"
        else:
            trend = "NEUTRAL"

        # Calculate trend strength
        trend_strength = abs(z_score) / self.confidence_threshold

        # Determine volume pressure
        if obi > 0.3:
            volume_pressure = "STRONG_BUYING_PRESSURE"
        elif obi > 0.1:
            volume_pressure = "MODERATE_BUYING_PRESSURE"
        elif obi < -0.3:
            volume_pressure = "STRONG_SELLING_PRESSURE"
        elif obi < -0.1:
            volume_pressure = "MODERATE_SELLING_PRESSURE"
        else:
            volume_pressure = "BALANCED"

        # Calculate confidence based on volume and trend
        confidence = min(abs(z_score) + abs(obi) * 2, 1.0)

        # Generate signal
        signal = self._generate_order_flow_signal(trend, volume_pressure, obi, confidence)

        result = OrderFlowImbalanceResult(
            current_obi=obi,
            trend=trend,
            strength=trend_strength,
            volume_pressure=volume_pressure,
            confidence=confidence,
            signal=signal,
            metadata={
                'z_score': z_score,
                'volume_pressure_ratio': abs(obi),
                'imbalance_ratio': obi
            }
        )

        return result

    def _generate_order_flow_signal(self, trend: str, volume_pressure: str,
                                   obi: float, confidence: float) -> str:
        """Generate trading signal based on order flow"""
        if trend in ["STRONG_BULLISH", "BULLISH"] and volume_pressure in ["STRONG_BUYING_PRESSURE", "MODERATE_BUYING_PRESSURE"]:
            return "BUY_SIGNAL" if confidence > 0.6 else "WATCH_BUY"
        elif trend in ["STRONG_BEARISH", "BEARISH"] and volume_pressure in ["STRONG_SELLING_PRESSURE", "MODERATE_SELLING_PRESSURE"]:
            return "SELL_SIGNAL" if confidence > 0.6 else "WATCH_SELL"
        else:
            return "NO_SIGNAL"


class VolumeProfileAnalyzer:
    """Volume Profile Analyzer for Support/Resistance Detection"""

    def __init__(self, price_range: Tuple[float, float] = None, price_levels: int = 10):
        self.price_range = price_range
        self.price_levels = price_levels

    def calculate_volume_profile(self, prices: pd.Series, volumes: pd.Series,
                                bar_width: float = 0.01) -> Dict:
        """
        Calculate Volume Profile for a given price range

        Args:
            prices: Price series
            volumes: Volume series
            bar_width: Width of price bars for volume profile

        Returns:
            Volume profile with high volume nodes
        """
        # Define price range if not specified
        if self.price_range is None:
            min_price = prices.min() * (1 - bar_width)
            max_price = prices.max() * (1 + bar_width)
        else:
            min_price, max_price = self.price_range

        # Create price bins
        price_bins = np.linspace(min_price, max_price, self.price_levels)

        # Assign prices to bins
        price_bin_assignments = np.digitize(prices, price_bins) - 1
        price_bin_assignments = np.clip(price_bin_assignments, 0, self.price_levels - 1)

        # Calculate volume per price bin
        volume_profile = {}
        total_volume = 0

        for i in range(self.price_levels):
            mask = price_bin_assignments == i
            volume = volumes[mask].sum()
            volume_profile[f'level_{i}'] = {
                'price': price_bins[i],
                'volume': volume,
                'volume_percent': 0.0,
                'is_high_volume': False,
                'is_support': False,
                'is_resistance': False
            }
            total_volume += volume

        # Calculate volume percentages
        for i in range(self.price_levels):
            if total_volume > 0:
                volume_profile[f'level_{i}']['volume_percent'] = (
                    volume_profile[f'level_{i}']['volume'] / total_volume
                )

        # Identify high volume nodes (30% threshold)
        high_volume_threshold = 0.3
        for i in range(self.price_levels):
            if volume_profile[f'level_{i}']['volume_percent'] > high_volume_threshold:
                volume_profile[f'level_{i}']['is_high_volume'] = True

        # Determine support and resistance levels
        self._identify_support_resistance(volume_profile)

        return volume_profile

    def _identify_support_resistance(self, volume_profile: Dict):
        """Identify support and resistance levels from volume profile"""
        sorted_levels = sorted(volume_profile.items(), key=lambda x: x[1]['price'])

        # Support levels are below current price
        for i, (key, level_data) in enumerate(sorted_levels):
            if level_data['is_high_volume']:
                level_data['is_support'] = True

        # Resistance levels are above current price
        for i, (key, level_data) in enumerate(reversed(sorted_levels)):
            if level_data['is_high_volume']:
                level_data['is_resistance'] = True

    def find_market_structure_nodes(self, prices: pd.Series, volumes: pd.Series,
                                   lookback: int = 20) -> Dict:
        """
        Find market structure nodes (swing highs/lows) based on volume profile

        Args:
            prices: Price series
            volumes: Volume series
            lookback: Lookback period for structure identification

        Returns:
            Dictionary of market structure nodes
        """
        nodes = {
            'swing_highs': [],
            'swing_lows': []
        }

        # Find local maxima and minima using volume profile
        for i in range(lookback, len(prices) - lookback):
            current_price = prices.iloc[i]
            current_volume = volumes.iloc[i]

            # Check for local high
            is_high = True
            for j in range(i - lookback, i + lookback + 1):
                if j != i and prices.iloc[j] > current_price:
                    is_high = False
                    break

            if is_high:
                nodes['swing_highs'].append({
                    'price': current_price,
                    'volume': current_volume,
                    'index': i,
                    'timestamp': prices.index[i]
                })

            # Check for local low
            is_low = True
            for j in range(i - lookback, i + lookback + 1):
                if j != i and prices.iloc[j] < current_price:
                    is_low = False
                    break

            if is_low:
                nodes['swing_lows'].append({
                    'price': current_price,
                    'volume': current_volume,
                    'index': i,
                    'timestamp': prices.index[i]
                })

        return nodes

    def analyze_volume_profile_at_price(self, volume_profile: Dict, price: float,
                                       lookback_bars: int = 5) -> Dict:
        """
        Analyze volume profile at specific price level

        Args:
            volume_profile: Volume profile data
            price: Target price level
            lookback_bars: Number of bars to look back

        Returns:
            Analysis of volume profile at target price
        """
        # Find nearest price level
        price_levels = [float(k.split('_')[1]) for k in volume_profile.keys() if k.startswith('level_')]
        nearest_level = min(price_levels, key=lambda x: abs(x - price))

        level_data = volume_profile[f'level_{price_levels.index(nearest_level)}']

        return {
            'price_level': nearest_level,
            'volume_at_level': level_data['volume'],
            'volume_percent': level_data['volume_percent'],
            'is_high_volume': level_data['is_high_volume'],
            'is_support': level_data['is_support'],
            'is_resistance': level_data['is_resistance'],
            'support_resistance_rating': self._calculate_s_r_rating(level_data)
        }

    def _calculate_s_r_rating(self, level_data: Dict) -> str:
        """Calculate support/resistance rating"""
        if level_data['is_support'] and level_data['is_high_volume']:
            return "STRONG_SUPPORT"
        elif level_data['is_support']:
            return "MODERATE_SUPPORT"
        elif level_data['is_resistance'] and level_data['is_high_volume']:
            return "STRONG_RESISTANCE"
        elif level_data['is_resistance']:
            return "MODERATE_RESISTANCE"
        else:
            return "NEUTRAL"

    def detect_volume_surge(self, prices: pd.Series, volumes: pd.Series,
                          window: int = 10, threshold: float = 2.0) -> pd.Series:
        """
        Detect volume surges using z-score analysis

        Args:
            prices: Price series
            volumes: Volume series
            window: Window size for z-score calculation
            threshold: Z-score threshold for surge detection

        Returns:
            Series with surge flags
        """
        surge_flags = pd.Series(index=prices.index, dtype=float)

        for i in range(window, len(volumes)):
            window_volumes = volumes.iloc[i-window:i]
            current_volume = volumes.iloc[i]

            z_score = (current_volume - window_volumes.mean()) / window_volumes.std()

            if abs(z_score) > threshold:
                surge_flags.iloc[i] = z_score
            else:
                surge_flags.iloc[i] = 0

        return surge_flags

    def calculate_vwap_imbalance(self, prices: pd.Series, volumes: pd.Series,
                                bid_prices: pd.Series, bid_volumes: pd.Series,
                                ask_prices: pd.Series, ask_volumes: pd.Series,
                                window: int = 20) -> pd.Series:
        """
        Calculate VWAP Imbalance between bid and ask sides

        Args:
            prices: Prices at each time point
            volumes: Volumes at each time point
            bid_prices: Bid prices
            bid_volumes: Bid volumes
            ask_prices: Ask prices
            ask_volumes: Ask volumes
            window: Window size for calculation

        Returns:
            Series with VWAP imbalance values
        """
        imbalance = pd.Series(index=prices.index, dtype=float)

        for i in range(window, len(prices)):
            # Calculate VWAP for bid and ask
            bid_weighted_price = (bid_prices.iloc[i-window:i] * bid_volumes.iloc[i-window:i]).sum() / bid_volumes.iloc[i-window:i].sum()
            ask_weighted_price = (ask_prices.iloc[i-window:i] * ask_volumes.iloc[i-window:i]).sum() / ask_volumes.iloc[i-window:i].sum()

            # Calculate imbalance as price difference ratio
            if ask_weighted_price > 0:
                imbalance_ratio = (bid_weighted_price - ask_weighted_price) / ask_weighted_price
                imbalance.iloc[i] = imbalance_ratio
            else:
                imbalance.iloc[i] = 0

        return imbalance

    def generate_volume_profile_chart(self, volume_profile: Dict,
                                     current_price: float = None,
                                     save_path: str = None) -> plt.Figure:
        """
        Generate visual representation of volume profile

        Args:
            volume_profile: Volume profile data
            current_price: Current market price for reference
            save_path: Path to save chart

        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(12, 6))

        # Prepare data
        levels = []
        volumes = []
        colors = []

        for level_key, level_data in sorted(volume_profile.items(), level_key=lambda x: float(x.split('_')[1])):
            levels.append(level_data['price'])
            volumes.append(level_data['volume_percent'] * 100)  # Convert to percentage
            colors.append('red' if level_data['is_resistance'] else 'green' if level_data['is_support'] else 'blue')

        # Plot volume profile bars
        ax.barh(levels, volumes, height=0.8, alpha=0.7, color=colors)

        # Add current price line
        if current_price is not None:
            ax.axvline(x=current_price, color='black', linestyle='--', linewidth=2, label='Current Price')

        # Add labels and title
        ax.set_xlabel('Volume Percentage (%)')
        ax.set_ylabel('Price Level')
        ax.set_title('Volume Profile Analysis')
        ax.grid(True, alpha=0.3)
        ax.legend()

        # Add annotations for high volume nodes
        for level_key, level_data in sorted(volume_profile.items()):
            if level_data['is_high_volume']:
                ax.annotate(
                    f"{level_data['price']:.2f}",
                    xy=(level_data['volume_percent'] * 100, level_data['price']),
                    xytext=(5, 0),
                    textcoords='offset points',
                    ha='left',
                    va='center',
                    fontsize=8
                )

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')

        return fig

    def analyze_volume_pressure(self, volume_profile: Dict, current_price: float) -> Dict:
        """
        Analyze volume pressure at current price level

        Args:
            volume_profile: Volume profile data
            current_price: Current market price

        Returns:
            Volume pressure analysis
        """
        # Find nearest level
        levels = [float(k.split('_')[1]) for k in volume_profile.keys() if k.startswith('level_')]
        nearest_level = min(levels, key=lambda x: abs(x - current_price))

        level_data = volume_profile[f'level_{levels.index(nearest_level)}']

        # Calculate pressure metrics
        pressure_score = 0.0

        # Check support/resistance alignment
        if level_data['is_support']:
            pressure_score += 1.0 if current_price > level_data['price'] else -1.0
        if level_data['is_resistance']:
            pressure_score += 1.0 if current_price < level_data['price'] else -1.0

        # Add volume importance
        pressure_score += level_data['volume_percent'] * 5

        # Determine pressure direction
        if pressure_score > 1.0:
            pressure_direction = "STRONG_BUYING_PRESSURE"
        elif pressure_score > 0.5:
            pressure_direction = "MODERATE_BUYING_PRESSURE"
        elif pressure_score < -1.0:
            pressure_direction = "STRONG_SELLING_PRESSURE"
        elif pressure_score < -0.5:
            pressure_direction = "MODERATE_SELLING_PRESSURE"
        else:
            pressure_direction = "NEUTRAL_PRESSURE"

        return {
            'nearest_level': nearest_level,
            'level_data': level_data,
            'pressure_score': pressure_score,
            'pressure_direction': pressure_direction,
            'volume_at_level_percent': level_data['volume_percent'] * 100
        }


class OrderFlowVolatilityAnalysis:
    """Advanced Order Flow Volatility Analysis"""

    def __init__(self, lookback: int = 20):
        self.lookback = lookback

    def calculate_order_flow_volatility(self, obi_series: pd.Series,
                                       window: int = 10) -> pd.Series:
        """
        Calculate volatility of order flow

        Args:
            obi_series: OBI time series
            window: Window size for volatility calculation

        Returns:
            Volatility time series
        """
        volatility = pd.Series(index=obi_series.index, dtype=float)

        for i in range(window, len(obi_series)):
            window_obi = obi_series.iloc[i-window:i]
            volatility.iloc[i] = window_obi.std()

        return volatility

    def detect_order_flow_inversion(self, obi_series: pd.Series,
                                   threshold: float = 0.1) -> pd.Series:
        """
        Detect order flow inversion points

        Args:
            obi_series: OBI time series
            threshold: Threshold for inversion detection

        Returns:
            Series with inversion flags
        """
        inversions = pd.Series(index=obi_series.index, dtype=float)

        for i in range(1, len(obi_series)):
            prev_obi = obi_series.iloc[i-1]
            current_obi = obi_series.iloc[i]

            # Detect sign change
            if (prev_obi > threshold and current_obi < -threshold) or \
               (prev_obi < -threshold and current_obi > threshold):
                inversions.iloc[i] = 1.0  # Inversion detected
            else:
                inversions.iloc[i] = 0.0

        return inversions

    def analyze_order_flow_accumulation(self, obi_series: pd.Series,
                                       current_obi: float, window: int = 50) -> Dict:
        """
        Analyze order flow accumulation and distribution

        Args:
            obi_series: OBI time series
            current_obi: Current OBI value
            window: Window size

        Returns:
            Accumulation analysis
        """
        recent_obi = obi_series.tail(window)

        # Calculate mean and std of recent OBI
        recent_mean = recent_obi.mean()
        recent_std = recent_obi.std()

        # Calculate Z-score
        z_score = (current_obi - recent_mean) / recent_std if recent_std > 0 else 0

        # Calculate accumulation rate
        accumulation_rate = (current_obi - recent_mean) / recent_std

        # Determine phase
        if z_score > 2.0:
            phase = "STRONG_ACCUMULATION"
        elif z_score > 1.0:
            phase = "ACCUMULATION"
        elif z_score < -2.0:
            phase = "STRONG_DISTRIBUTION"
        elif z_score < -1.0:
            phase = "DISTRIBUTION"
        else:
            phase = "NEUTRAL"

        return {
            'phase': phase,
            'z_score': z_score,
            'accumulation_rate': accumulation_rate,
            'current_obi': current_obi,
            'recent_mean': recent_mean,
            'recent_std': recent_std
        }

    def calculate_order_flow_efficiency_ratio(self, obi_series: pd.Series) -> pd.Series:
        """
        Calculate order flow efficiency ratio

        This measures how effectively order flow moves price in the expected direction
        """
        efficiency = pd.Series(index=obi_series.index, dtype=float)

        for i in range(1, len(obi_series)):
            prev_obi = obi_series.iloc[i-1]
            current_obi = obi_series.iloc[i]

            # Calculate price change in percentage
            price_change_pct = current_obi / prev_obi if prev_obi != 0 else 0

            # Efficiency is how well OBI change matches price change
            if price_change_pct > 0 and current_obi > prev_obi:
                efficiency.iloc[i] = 1.0  # Perfect alignment
            elif price_change_pct < 0 and current_obi < prev_obi:
                efficiency.iloc[i] = 1.0  # Perfect alignment
            elif abs(price_change_pct) > abs(current_obi - prev_obi):
                efficiency.iloc[i] = 0.5  # Partial alignment
            else:
                efficiency.iloc[i] = 0.0  # Misalignment

        return efficiency
