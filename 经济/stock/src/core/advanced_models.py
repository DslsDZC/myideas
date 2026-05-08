"""
Enhanced Alpha Models with Probabilistic Calibration and Multi-Timeframe Analysis
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.signal import find_peaks, medfilt
from sklearn.calibration import CalibratedClassifierCV, IsotonicRegression
from sklearn.preprocessing import RobustScaler, PowerTransformer
from sklearn.metrics import brier_score_loss, log_loss

try:
    from hmmlearn import hmm
    HAS_HMM = True
except ImportError:
    HAS_HMM = False

from ..core.alpha_engine import AlphaModel, Signal


@dataclass
class ProbabilityCalibrationResult:
    """Result of probability calibration"""
    calibration_method: str
    brier_score: float
    log_loss: float
    calibration_curve: pd.DataFrame
    reliability_diagram: pd.DataFrame


class ProbabilityCalibrator:
    """Probability calibration for prediction models"""

    def __init__(self):
        self.calibrated_models = {}

    def fit_and_calibrate(self, model, X_train, y_train, X_val, y_val,
                         method: str = 'sigmoid') -> Tuple:
        """
        Calibrate probability outputs

        Args:
            model: Base model to calibrate
            X_train: Training features
            y_train: Training labels
            X_val: Validation features
            y_val: Validation labels
            method: Calibration method ('sigmoid' or 'isotonic')

        Returns:
            Tuple of (calibrated_model, calibration_result)
        """
        # Train base model
        model.fit(X_train, y_train)

        # Get raw probabilities
        y_proba_raw = model.predict_proba(X_val)[:, 1]

        # Choose calibration method
        if method == 'sigmoid':
            # Platt Scaling
            calibrated_model = CalibratedClassifierCV(
                model,
                method='sigmoid',
                cv='prefit'
            )
        else:
            # Isotonic Regression
            calibrated_model = CalibratedClassifierCV(
                model,
                method='isotonic',
                cv='prefit'
            )

        calibrated_model.fit(X_val, y_val)

        # Get calibrated probabilities
        y_proba_calibrated = calibrated_model.predict_proba(X_val)[:, 1]

        # Calculate calibration metrics
        brier = brier_score_loss(y_val, y_proba_calibrated)
        log_loss_val = log_loss(y_val, y_proba_calibrated)

        # Create calibration curve
        bin_edges = np.linspace(0, 1, 11)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

        observed_probs = []
        predicted_probs = []

        for i in range(len(bin_edges) - 1):
            mask = (y_proba_calibrated >= bin_edges[i]) & (y_proba_calibrated < bin_edges[i+1])
            if mask.sum() > 0:
                observed_probs.append(y_val[mask].mean())
                predicted_probs.append(bin_centers[i])
            else:
                observed_probs.append(np.nan)
                predicted_probs.append(bin_centers[i])

        calibration_curve = pd.DataFrame({
            'predicted_probability': predicted_probs,
            'observed_probability': observed_probs
        })

        # Create reliability diagram
        reliability_diagram = pd.DataFrame({
            'predicted': bin_centers,
            'observed': observed_probs
        })

        calibration_result = ProbabilityCalibrationResult(
            calibration_method=method,
            brier_score=brier,
            log_loss=log_loss_val,
            calibration_curve=calibration_curve,
            reliability_diagram=reliability_diagram
        )

        return calibrated_model, calibration_result

    def evaluate_calibration(self, y_true: np.ndarray, y_proba: np.ndarray) -> Dict:
        """Evaluate calibration quality"""
        metrics = {
            'brier_score': brier_score_loss(y_true, y_proba),
            'log_loss': log_loss(y_true, y_proba)
        }

        # Create confusion matrix bins
        bin_edges = np.linspace(0, 1, 6)
        bin_labels = ['0-0.2', '0.2-0.4', '0.4-0.6', '0.6-0.8', '0.8-1.0']

        confusion_matrix = []
        for i in range(len(bin_edges) - 1):
            mask = (y_proba >= bin_edges[i]) & (y_proba < bin_edges[i+1])

            if mask.sum() > 0:
                tp = ((y_true[mask] == 1) & (y_proba[mask] >= bin_edges[i+1])).sum()
                tn = ((y_true[mask] == 0) & (y_proba[mask] < bin_edges[i+1])).sum()
                fp = ((y_true[mask] == 0) & (y_proba[mask] >= bin_edges[i+1])).sum()
                fn = ((y_true[mask] == 1) & (y_proba[mask] < bin_edges[i+1])).sum()
                confusion_matrix.append({'bin': bin_labels[i], 'tp': tp, 'tn': tn, 'fp': fp, 'fn': fn})
            else:
                confusion_matrix.append({'bin': bin_labels[i], 'tp': 0, 'tn': 0, 'fp': 0, 'fn': 0})

        metrics['calibration_matrix'] = pd.DataFrame(confusion_matrix)

        return metrics


class MultiTimeframeAnalyzer:
    """Multi-timeframe technical analysis and resonance detection"""

    def __init__(self, timeframes: Dict[str, int] = None):
        self.timeframes = timeframes or {
            'intraday': 5,      # 5-minute bars
            'daily': 1,         # Daily bars
            'weekly': 7         # Weekly bars
        }

    def analyze_multi_timeframe_resonance(self, data: Dict[str, pd.DataFrame],
                                        symbol: str, current_date: datetime) -> Dict:
        """
        Analyze market resonance across multiple timeframes

        Detects alignment of trends across different timeframes
        """
        results = {
            'symbol': symbol,
            'current_date': current_date,
            'timeframe_analysis': {}
        }

        # Analyze each timeframe
        for tf_name, tf_period in self.timeframes.items():
            if tf_name not in data:
                continue

            tf_data = data[tf_name]

            if len(tf_data) == 0:
                continue

            # Get latest analysis for this timeframe
            latest_data = tf_data.iloc[-1]
            prev_data = tf_data.iloc[-2] if len(tf_data) > 1 else latest_data

            # Calculate indicators
            trends = self._calculate_trends(tf_data)
            volatility = self._calculate_volatility(tf_data)
            momentum = self._calculate_momentum(tf_data)

            # Determine trend direction
            trend_direction = self._determine_trend(latest_data, prev_data, volatility)

            # Calculate strength
            trend_strength = self._calculate_trend_strength(latest_data, prev_data, volatility)

            results['timeframe_analysis'][tf_name] = {
                'trend_direction': trend_direction,
                'trend_strength': trend_strength,
                'volatility': volatility,
                'momentum': momentum,
                'price_position': latest_data.get('close', 0)
            }

        # Calculate resonance score
        trend_alignments = []
        for tf_name, tf_analysis in results['timeframe_analysis'].items():
            direction = tf_analysis['trend_direction']
            strength = tf_analysis['trend_strength']

            # Normalize direction to -1 (bearish) to 1 (bullish)
            direction_score = 1 if direction == 'bullish' else -1 if direction == 'bearish' else 0
            trend_alignments.append(direction_score * strength)

        results['resonance_score'] = sum(trend_alignments) / len(trend_alignments)
        results['trend_alignment'] = self._determine_resonance(trend_alignments)

        return results

    def _calculate_trends(self, data: pd.DataFrame) -> Dict[str, float]:
        """Calculate trend indicators for a timeframe"""
        if len(data) < 10:
            return {}

        trends = {}

        # Simple moving averages
        trends['ma5'] = data['close'].rolling(5).mean().iloc[-1]
        trends['ma20'] = data['close'].rolling(20).mean().iloc[-1]
        trends['ma60'] = data['close'].rolling(60).mean().iloc[-1]

        # RSI
        if 'close' in data.columns:
            delta = data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            trends['rsi'] = 100 - (100 / (1 + rs)) if len(rs) > 0 else 50

        return trends

    def _calculate_volatility(self, data: pd.DataFrame, period: int = 20) -> float:
        """Calculate volatility for a timeframe"""
        if len(data) < period:
            return 0.02

        returns = data['close'].pct_change()
        volatility = returns.rolling(period).std() * np.sqrt(252)

        return volatility.iloc[-1] if len(volatility) > 0 else 0.02

    def _calculate_momentum(self, data: pd.DataFrame, periods: List[int] = None) -> Dict[str, float]:
        """Calculate momentum indicators"""
        if periods is None:
            periods = [5, 10, 20, 60]

        momentum = {}

        for period in periods:
            if len(data) >= period:
                momentum[f'momentum_{period}'] = data['close'].pct_change(period).iloc[-1]

        return momentum

    def _determine_trend(self, latest: pd.Series, previous: pd.Series,
                        volatility: float) -> str:
        """Determine trend direction"""
        if len(latest) == 0 or len(previous) == 0:
            return 'neutral'

        price_change = (latest.get('close', 0) - previous.get('close', 0)) / previous.get('close', 0)

        # Determine direction relative to volatility
        volatility_threshold = volatility * 2.0

        if price_change > volatility_threshold:
            return 'bullish'
        elif price_change < -volatility_threshold:
            return 'bearish'
        else:
            return 'neutral'

    def _calculate_trend_strength(self, latest: pd.Series, previous: pd.Series,
                                 volatility: float) -> float:
        """Calculate trend strength (0 to 1)"""
        if len(latest) == 0 or len(previous) == 0:
            return 0.0

        price_change = (latest.get('close', 0) - previous.get('close', 0)) / previous.get('close', 0)
        strength = abs(price_change) / (volatility * 2.0) if volatility > 0 else 0

        return min(max(strength, 0), 1)

    def _determine_resonance(self, trend_scores: List[float]) -> str:
        """Determine overall resonance pattern"""
        avg_score = sum(trend_scores) / len(trend_scores) if trend_scores else 0

        if avg_score > 0.5:
            return 'strong_bullish_resonance'
        elif avg_score > 0:
            return 'moderate_bullish_resonance'
        elif avg_score < -0.5:
            return 'strong_bearish_resonance'
        elif avg_score < 0:
            return 'moderate_bearish_resonance'
        else:
            return 'no_resonance'


class MarketRegimeDetector:
    """Market regime detection using Hidden Markov Models"""

    def __init__(self, n_states: int = 3):
        self.n_states = n_states
        self.hmm_models = {}

    def fit_hmm(self, returns_data: pd.DataFrame, regime_col: str = 'regime',
                volatility_window: int = 20) -> Dict:
        """
        Fit HMM model for market regime detection

        Args:
            returns_data: DataFrame with returns and volatility
            regime_col: Column for regime labels (optional)
            volatility_window: Window for volatility calculation

        Returns:
            HMM model and performance metrics
        """
        if not HAS_HMM:
            return {"error": "hmmlearn library not available"}

        try:
            # Prepare features for HMM
            features = []

            for idx, row in returns_data.iterrows():
                # Create feature vector
                feature = [
                    row.get('returns', 0),
                    row.get('volatility', 0),
                    abs(row.get('returns', 0))  # Magnitude of returns
                ]
                features.append(feature)

            X = np.array(features)

            # Fit HMM
            model = hmm.GaussianHMM(
                n_components=self.n_states,
                covariance_type="full",
                n_iter=100
            )

            model.fit(X)

            # Predict regimes
            states = model.predict(X)

            # Calculate performance
            accuracy = self._calculate_regime_accuracy(states, regime_col, returns_data)

            self.hmm_models[returns_data.name] = {
                'model': model,
                'states': states,
                'accuracy': accuracy,
                'feature_covariances': model.covars_
            }

            return {
                'model': model,
                'states': states,
                'accuracy': accuracy,
                'n_states': self.n_states
            }

        except Exception as e:
            print(f"HMM fitting error: {e}")
            return {"error": str(e)}

    def predict_regime(self, returns_data: pd.DataFrame) -> np.ndarray:
        """
        Predict market regime for new data

        Args:
            returns_data: DataFrame with returns and volatility

        Returns:
            Array of predicted regimes
        """
        if not HAS_HMM:
            return np.array([1] * len(returns_data))

        model = self.hmm_models.get(returns_data.name)

        if model is None:
            return np.array([1] * len(returns_data))

        try:
            # Prepare features
            features = []
            for idx, row in returns_data.iterrows():
                feature = [
                    row.get('returns', 0),
                    row.get('volatility', 0),
                    abs(row.get('returns', 0))
                ]
                features.append(feature)

            X = np.array(features)

            # Predict
            states = model['model'].predict(X)

            return states

        except Exception as e:
            print(f"HMM prediction error: {e}")
            return np.array([1] * len(returns_data))

    def _calculate_regime_accuracy(self, predicted_states: np.ndarray,
                                   regime_col: str, returns_data: pd.DataFrame) -> float:
        """Calculate regime prediction accuracy"""
        if regime_col not in returns_data.columns:
            return 0.0

        true_states = returns_data[regime_col]

        if len(predicted_states) != len(true_states):
            return 0.0

        # Calculate accuracy
        matches = (predicted_states == true_states).sum()
        accuracy = matches / len(predicted_states) if len(predicted_states) > 0 else 0

        return accuracy


class DynamicWeightedEnsemble:
    """Dynamic ensemble model with time-varying weights"""

    def __init__(self, base_models: List[AlphaModel]):
        self.base_models = base_models
        self.current_weights = np.array([1.0 / len(base_models)] * len(base_models))

    def train_ensemble(self, X_train: pd.DataFrame, y_train: pd.Series,
                      X_val: pd.DataFrame, y_val: pd.Series) -> Dict:
        """
        Train ensemble model with initial weights

        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features
            y_val: Validation targets

        Returns:
            Training results and performance metrics
        """
        results = {
            'models': [],
            'weights': self.current_weights.copy(),
            'performance': []
        }

        # Train each base model
        for i, model in enumerate(self.base_models):
            try:
                # Train model
                model.fit(X_train, y_train)

                # Evaluate on validation set
                predictions = model.predict(X_val)
                accuracy = accuracy_score(y_val, predictions)

                results['models'].append({
                    'model': model,
                    'index': i,
                    'accuracy': accuracy
                })

                results['performance'].append(accuracy)

            except Exception as e:
                print(f"Error training model {i}: {e}")
                results['performance'].append(0.0)

        return results

    def dynamic_weight_adjustment(self, recent_performance: Dict[str, float],
                                 time_decay: float = 0.9) -> np.ndarray:
        """
        Dynamically adjust ensemble weights based on recent performance

        Args:
            recent_performance: Dictionary of model performance
            time_decay: Decay factor for older performance

        Returns:
            Updated weight array
        """
        n_models = len(self.base_models)

        # Initialize performance array
        model_performance = np.zeros(n_models)

        for model_name, perf in recent_performance.items():
            model_idx = int(model_name.split('_')[1])
            model_performance[model_idx] = perf

        # Apply time decay
        model_performance = model_performance * time_decay + \
                          (1 - time_decay) * self.current_weights

        # Normalize weights
        total_weight = model_performance.sum()

        if total_weight > 0:
            self.current_weights = model_performance / total_weight

        return self.current_weights

    def predict_with_ensemble(self, X: pd.DataFrame) -> float:
        """
        Make prediction using weighted ensemble

        Args:
            X: Features to predict

        Returns:
            Weighted prediction
        """
        if len(self.base_models) == 0:
            return 0.0

        # Get predictions from all models
        predictions = []
        for model in self.base_models:
            try:
                pred = model.predict(X)
                predictions.append(pred)
            except Exception:
                predictions.append(0.0)

        # Calculate weighted average
        weighted_pred = sum(pred * weight for pred, weight in zip(predictions, self.current_weights))

        return weighted_pred

    def monitor_model_drift(self, recent_predictions: List[float],
                          recent_actuals: List[float],
                          psi_threshold: float = 0.1) -> Dict:
        """
        Monitor model drift using Population Stability Index

        Args:
            recent_predictions: Recent predicted values
            recent_actuals: Recent actual values
            psi_threshold: Threshold for considering drift detected

        Returns:
            Drift detection results
        """
        if len(recent_predictions) < 50:
            return {"drift_detected": False, "psi_score": 0.0}

        # Calculate PSI
        psi = self._calculate_psi(recent_predictions, recent_actuals)

        drift_detected = psi > psi_threshold

        return {
            "drift_detected": drift_detected,
            "psi_score": psi,
            "threshold": psi_threshold
        }

    def _calculate_psi(self, predicted: np.ndarray, actual: np.ndarray) -> float:
        """Calculate Population Stability Index"""
        # Bin the data
        bins = np.linspace(min(actual.min(), predicted.min()), max(actual.max(), predicted.max()), 10)
        predicted_bins = np.digitize(predicted, bins) - 1
        actual_bins = np.digitize(actual, bins) - 1

        # Calculate expected and observed frequencies
        total = len(predicted)

        expected = np.zeros(len(bins) - 1)
        observed = np.zeros(len(bins) - 1)

        for i in range(len(bins) - 1):
            expected[i] = predicted_bins.tolist().count(i) / total
            observed[i] = actual_bins.tolist().count(i) / total

        # Avoid division by zero
        expected = np.maximum(expected, 0.001)
        observed = np.maximum(observed, 0.001)

        # Calculate PSI
        psi = np.sum((expected - observed) * np.log(expected / observed))

        return psi
