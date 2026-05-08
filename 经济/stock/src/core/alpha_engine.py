"""
Alpha Engine - Signal Generation and Strategy Engine
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Tuple
from abc import ABC, abstractmethod

from ..data.datadb import DataHub


class Signal:
    """Trading signal representation"""

    def __init__(self, symbol: str, timestamp: pd.Timestamp,
                 direction: int, strength: float, confidence: float, reasoning: str = ""):
        self.symbol = symbol
        self.timestamp = timestamp
        self.direction = direction  # -1 (sell), 0 (hold), 1 (buy)
        self.strength = strength  # -1 to 1
        self.confidence = confidence  # 0 to 1
        self.reasoning = reasoning

    def __str__(self):
        direction_str = {1: "BUY", 0: "HOLD", -1: "SELL"}[self.direction]
        return f"[{self.timestamp.date()}] {self.symbol}: {direction_str} (strength: {self.strength:.2f}, confidence: {self.confidence:.2f}) - {self.reasoning}"

    def to_dict(self):
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp.isoformat(),
            "direction": self.direction,
            "strength": self.strength,
            "confidence": self.confidence,
            "reasoning": self.reasoning
        }


class AlphaModel(ABC):
    """Abstract base class for alpha models"""

    @abstractmethod
    def predict(self, factor_df: pd.DataFrame, timestamp: pd.Timestamp) -> float:
        """
        Predict future returns

        Args:
            factor_df: DataFrame with factor values
            timestamp: Current timestamp

        Returns:
            Predicted return value (typically between -1 and 1)
        """
        pass


class EqualWeightModel(AlphaModel):
    """Equal weighted model combining all factors"""

    def __init__(self, factors: List[str] = None, threshold: float = 0.3):
        self.factors = factors
        self.threshold = threshold

    def predict(self, factor_df: pd.DataFrame, timestamp: pd.Timestamp) -> float:
        """Combine factors using simple average"""
        # Determine which factors to use
        if self.factors:
            factor_cols = [f for f in factor_df.columns if f in self.factors and f != 'close' and f != 'symbol' and f != 'timestamp']
        else:
            factor_cols = [col for col in factor_df.columns if col not in ['close', 'symbol', 'timestamp']]

        if not factor_cols:
            return 0.0

        # Get latest values
        latest = factor_df[factor_cols].iloc[-1]

        # Filter out NaN values
        latest = latest.dropna()

        if len(latest) == 0:
            return 0.0

        # Calculate average of all factors
        average_score = latest.mean()

        return average_score


class ICWeightedModel(AlphaModel):
    """IC-weighted model using correlation with future returns"""

    def __init__(self, lookback: int = 60, threshold: float = 0.05):
        self.lookback = lookback
        self.threshold = threshold

    def predict(self, factor_df: pd.DataFrame, timestamp: pd.Timestamp) -> float:
        """Calculate IC-weighted average"""
        factor_cols = [col for col in factor_df.columns if col not in ['close', 'symbol', 'timestamp']]

        if not factor_cols:
            return 0.0

        # Calculate IC (Information Coefficient)
        ic_scores = []
        valid_indices = []

        for col in factor_cols:
            try:
                factor_values = factor_df[col].dropna()
                returns = factor_df['close'].pct_change().dropna()

                if len(factor_values) < self.lookback or len(returns) < self.lookback:
                    continue

                # Calculate correlation over lookback period
                ic = factor_values.iloc[-self.lookback:].corr(returns.iloc[-self.lookback:])

                if abs(ic) > self.threshold:
                    ic_scores.append(ic)
                    valid_indices.append(col)
            except Exception as e:
                continue

        if not ic_scores:
            # Fall back to equal weight
            latest = factor_df[factor_cols].iloc[-1].dropna()
            return latest.mean() if len(latest) > 0 else 0.0

        # Calculate weights based on IC
        weights = np.array([abs(ic) for ic in ic_scores])
        weights = weights / weights.sum()

        # Calculate weighted average
        latest_values = []
        for col, weight in zip(valid_indices, weights):
            try:
                latest_values.append(latest := factor_df[col].iloc[-1])
            except:
                pass

        if not latest_values:
            return 0.0

        weighted_score = sum(v * w for v, w in zip(latest_values, weights))

        return weighted_score


class SimpleRuleModel(AlphaModel):
    """Simple rule-based model using threshold crossing"""

    def __init__(self, buy_threshold: float = 0.7, sell_threshold: float = -0.7):
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold

    def predict(self, factor_df: pd.DataFrame, timestamp: pd.Timestamp) -> float:
        """Check if signals are above/below thresholds"""
        factor_cols = [col for col in factor_df.columns if col not in ['close', 'symbol', 'timestamp']]

        if not factor_cols:
            return 0.0

        latest = factor_df[factor_cols].iloc[-1].dropna()

        if len(latest) == 0:
            return 0.0

        avg_score = latest.mean()

        # Apply thresholds
        if avg_score > self.buy_threshold:
            return 1.0
        elif avg_score < self.sell_threshold:
            return -1.0
        else:
            return avg_score


class XGBoostModel(AlphaModel):
    """Machine learning model using XGBoost (placeholder for actual implementation)"""

    def __init__(self):
        self.model = None
        self.feature_names = []

    def predict(self, factor_df: pd.DataFrame, timestamp: pd.Timestamp) -> float:
        """
        Predict returns using XGBoost

        Note: This is a placeholder. In production, you would:
        1. Train the model on historical data
        2. Save and load the model
        3. Use the model to make predictions
        """
        # Mock implementation - would use actual XGBoost model
        factor_cols = [col for col in factor_df.columns if col not in ['close', 'symbol', 'timestamp']]

        if not factor_cols:
            return 0.0

        latest = factor_df[factor_cols].iloc[-1].dropna()

        if len(latest) == 0:
            return 0.0

        # Mock prediction based on factor values
        prediction = latest.mean() * 0.5

        return max(-1.0, min(1.0, prediction))


class AlphaEngine:
    """Signal generation engine"""

    def __init__(self, config: Dict = None, model: AlphaModel = None):
        self.config = config or {}
        self.factors = config.get('factors', {})
        self.factor_library = FactorLibrary(self.config)

        # Set model
        if model is None:
            model = EqualWeightModel(self.factors.get('names'))
        self.model = model

        # Signal thresholds
        self.buy_threshold = self.config.get('buy_threshold', 0.3)
        self.sell_threshold = self.config.get('sell_threshold', -0.3)

    def generate_signals(self, universe: List[str], date: pd.Timestamp,
                        start_date: str = None, end_date: str = None,
                        freq: str = "1d") -> List[Signal]:
        """
        Generate trading signals for a universe

        Args:
            universe: List of ticker symbols
            date: Target date for signal generation
            start_date: Start date for data (optional)
            end_date: End date for data (optional)
            freq: Data frequency

        Returns:
            List of Signal objects
        """
        signals = []

        # Prepare date range
        if start_date is None:
            start_date = (date - pd.Timedelta(days=90)).strftime('%Y-%m-%d')

        if end_date is None:
            end_date = date.strftime('%Y-%m-%d')

        # Get data for all symbols
        datahub = DataHub(self.config)
        all_bars = {}

        for symbol in universe:
            try:
                bars = datahub.get_bars(symbol, start_date, end_date, freq)
                if len(bars) > 0:
                    bars['symbol'] = symbol
                    all_bars[symbol] = bars
            except Exception as e:
                print(f"Warning: Could not get data for {symbol}: {e}")

        # Generate signals for each symbol
        for symbol, bars in all_bars.items():
            try:
                # Compute factors
                factor_df = self.factor_library.compute_selected(
                    symbol, start_date, end_date, freq,
                    categories=self.config.get('enabled_categories', ['technical', 'fundamental'])
                )

                if len(factor_df) == 0:
                    continue

                # Get prediction
                prediction = self.model.predict(factor_df, date)

                # Calculate confidence based on prediction magnitude
                confidence = min(abs(prediction), 1.0)

                # Determine direction
                if prediction > self.buy_threshold:
                    direction = 1
                elif prediction < self.sell_threshold:
                    direction = -1
                else:
                    direction = 0

                # Generate signal
                if direction != 0:
                    signal = Signal(
                        symbol=symbol,
                        timestamp=date,
                        direction=direction,
                        strength=prediction,
                        confidence=confidence,
                        reasoning=f"Factor score: {prediction:.2f}"
                    )
                    signals.append(signal)

            except Exception as e:
                print(f"Error generating signal for {symbol}: {e}")
                continue

        return signals

    def generate_daily_signals(self, universe: List[str],
                              date_range: Tuple[str, str],
                              freq: str = "1d") -> pd.DataFrame:
        """
        Generate signals for multiple dates

        Args:
            universe: List of ticker symbols
            date_range: Tuple of (start_date, end_date)
            freq: Data frequency

        Returns:
            DataFrame with signals
        """
        start_date, end_date = date_range
        start_dt = pd.to_datetime(start_date)
        end_dt = pd.to_datetime(end_date)

        signals_df = pd.DataFrame(columns=['timestamp', 'symbol', 'direction', 'strength', 'confidence'])

        current_date = start_dt
        while current_date <= end_dt:
            signals = self.generate_signals(universe, current_date, start_date, end_date, freq)

            for signal in signals:
                new_row = {
                    'timestamp': signal.timestamp,
                    'symbol': signal.symbol,
                    'direction': signal.direction,
                    'strength': signal.strength,
                    'confidence': signal.confidence,
                    'reasoning': signal.reasoning
                }
                signals_df = pd.concat([signals_df, pd.DataFrame([new_row])], ignore_index=True)

            current_date += pd.Timedelta(days=1)

        return signals_df

    def set_model(self, model: AlphaModel):
        """Set a new alpha model"""
        self.model = model

    def set_factor_weights(self, weights: Dict[str, float]):
        """Set custom factor weights for equal-weighted model"""
        if isinstance(self.model, EqualWeightModel):
            self.model.factors = weights
