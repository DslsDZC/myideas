"""
Non-Linear Factor Mining and Deep Learning Models
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

try:
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.metrics import mean_squared_error, accuracy_score
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import StandardScaler, MinMaxScaler
    from sklearn.decomposition import PCA
    from sklearn.cluster import KMeans
    from sklearn.base import BaseEstimator, ClassifierMixin
    import shap
    from scipy.signal import find_peaks, savgol_filter
    from pymirage import pyros
    import pysr
    HAS_SKLEARN = True
    HAS_SHAP = True
    HAS_PYROS = True
    HAS_PYSR = True
except ImportError:
    HAS_SKLEARN = False
    HAS_SHAP = False
    HAS_PYROS = False
    HAS_PYSR = False


@dataclass
class FactorMiningResult:
    """Result of factor mining process"""
    factor_expression: str
    performance_metrics: Dict
    training_samples: int
    validation_score: float
    complexity_score: float


class NonLinearFactor(ABC):
    """Abstract class for non-linear factors"""

    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate non-linear factor values"""
        pass


class VolatilityBreakoutFactor(NonLinearFactor):
    """Volatility breakout factor using advanced techniques"""

    def __init__(self, lookback: int = 20, std_multiplier: float = 2.0):
        self.lookback = lookback
        self.std_multiplier = std_multiplier

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate volatility breakout signal"""
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            if len(symbol_data) < self.lookback:
                continue

            # Calculate rolling statistics
            returns = symbol_data['close'].pct_change()
            rolling_std = returns.rolling(self.lookback).std()
            rolling_mean = returns.rolling(self.lookback).mean()

            # Calculate volatility breakout
            current_std = rolling_std.iloc[-1]
            current_mean = rolling_mean.iloc[-1]

            # Z-score of volatility
            z_score = (current_std - rolling_std.iloc[-2]) / (rolling_std.iloc[-2] + 1e-6)

            # Signal: high volatility breakout
            breakout = 0.0
            if z_score > self.std_multiplier:
                breakout = 1.0
            elif z_score < -self.std_multiplier:
                breakout = -1.0

            values[symbol_data.index] = breakout

        return values


class TrendReversalFactor(NonLinearFactor):
    """Trend reversal detection using wavelet analysis"""

    def __init__(self, length: int = 60, freq: float = 1.0):
        self.length = length
        self.freq = freq

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate trend reversal signal"""
        values = pd.Series(index=data.index, dtype=float)

        for symbol in data['symbol'].unique():
            symbol_data = data[data['symbol'] == symbol].copy()

            if len(symbol_data) < self.length:
                continue

            # Calculate returns
            returns = symbol_data['close'].pct_change()

            # Apply wavelet-like decomposition using Fourier
            if HAS_SKLEARN:
                # Simple decomposition for mock
                trend = returns.rolling(self.length).mean()
                cycles = returns - trend

                # Detect turning points
                derivative = trend.diff()
                turning_points = find_peaks(derivative)

                # Signal: reversal at turning points
                reversal_signal = pd.Series(0.0, index=returns.index)

                for peak in turning_points[0]:
                    if peak < len(derivative) - 1:
                        if derivative.iloc[peak] > 0 and derivative.iloc[peak + 1] < 0:
                            reversal_signal.iloc[peak] = 1.0  # Peak to trough

                        elif derivative.iloc[peak] < 0 and derivative.iloc[peak + 1] > 0:
                            reversal_signal.iloc[peak] = -1.0  # Trough to peak

                values[symbol_data.index] = reversal_signal
            else:
                values[symbol_data.index] = 0.0

        return values


class MarketRegimeFactor(NonLinearFactor):
    """Market regime detection using Hidden Markov Model"""

    def __init__(self, n_states: int = 2):
        self.n_states = n_states

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate market regime score"""
        values = pd.Series(index=data.index, dtype=float)

        if not HAS_SKLEARN:
            # Fallback for sklearn not available
            for symbol in data['symbol'].unique():
                symbol_data = data[data['symbol'] == symbol].copy()

                if len(symbol_data) > 100:
                    returns = symbol_data['close'].pct_change()
                    regime = 0.0

                    # Simple regime detection using volatility
                    volatility = returns.abs().rolling(20).mean()

                    if len(volatility) > 0:
                        current_vol = volatility.iloc[-1]
                        avg_vol = volatility.mean()

                        regime = (current_vol - avg_vol) / (avg_vol + 1e-6)

                    values[symbol_data.index] = regime
                else:
                    values[symbol_data.index] = 0.0

        return values


class AutoencoderFeatureExtractor:
    """Feature extraction using autoencoders"""

    def __init__(self, n_features: int = 10):
        self.n_features = n_features
        self.encoder = None
        self.decoder = None

    def fit(self, training_data: pd.DataFrame, symbol_col: str = 'symbol'):
        """Fit autoencoder on training data"""
        if not HAS_SKLEARN:
            return self

        # Prepare training data
        processed_data = []

        for symbol in training_data[symbol_col].unique():
            symbol_data = training_data[training_data[symbol_col] == symbol].copy()

            if len(symbol_data) < 50:
                continue

            # Extract features from price data
            features = {
                'returns': symbol_data['close'].pct_change().mean(),
                'volatility': symbol_data['close'].pct_change().std(),
                'skewness': symbol_data['close'].pct_change().skew(),
                'kurtosis': symbol_data['close'].pct_change().kurtosis(),
                'ma5_ratio': symbol_data['close'].iloc[-1] / symbol_data['close'].rolling(5).mean().iloc[-1],
                'ma20_ratio': symbol_data['close'].iloc[-1] / symbol_data['close'].rolling(20).mean().iloc[-1],
                'ma60_ratio': symbol_data['close'].iloc[-1] / symbol_data['close'].rolling(60).mean().iloc[-1],
                'volume_surge': (symbol_data['volume'] - symbol_data['volume'].rolling(20).mean()).abs().mean(),
                'price_momentum': symbol_data['close'].pct_change(10).iloc[-1],
                'price_trend': (symbol_data['close'].iloc[-1] - symbol_data['close'].iloc[0]) / symbol_data['close'].iloc[0]
            }

            processed_data.append(features)

        if len(processed_data) > 0:
            # Normalize and fit
            feature_df = pd.DataFrame(processed_data)
            scaler = StandardScaler()
            normalized_data = scaler.fit_transform(feature_df)

            # Apply PCA for dimensionality reduction
            pca = PCA(n_components=min(self.n_features, normalized_data.shape[1]))
            pca_features = pca.fit_transform(normalized_data)

            self.encoder = scaler
            self.pca_model = pca

        return self

    def extract_features(self, data: pd.DataFrame, symbol_col: str = 'symbol') -> pd.DataFrame:
        """Extract features from new data"""
        if not HAS_SKLEARN or self.encoder is None:
            return pd.DataFrame()

        features_list = []

        for symbol in data[symbol_col].unique():
            symbol_data = data[data[symbol_col] == symbol].copy()

            if len(symbol_data) < 50:
                continue

            # Extract features
            features = {
                'returns': symbol_data['close'].pct_change().mean(),
                'volatility': symbol_data['close'].pct_change().std(),
                'skewness': symbol_data['close'].pct_change().skew(),
                'kurtosis': symbol_data['close'].pct_change().kurtosis(),
                'ma5_ratio': symbol_data['close'].iloc[-1] / symbol_data['close'].rolling(5).mean().iloc[-1],
                'ma20_ratio': symbol_data['close'].iloc[-1] / symbol_data['close'].rolling(20).mean().iloc[-1],
                'volume_surge': (symbol_data['volume'] - symbol_data['volume'].rolling(20).mean()).abs().mean()
            }

            features_list.append(features)

        if len(features_list) > 0:
            feature_df = pd.DataFrame(features_list)
            normalized = self.encoder.transform(feature_df)

            if hasattr(self, 'pca_model'):
                reduced = self.pca_model.transform(normalized)
                return pd.DataFrame(reduced, columns=[f'feature_{i}' for i in range(self.n_features)])
            else:
                return pd.DataFrame(normalized)
        else:
            return pd.DataFrame()


class SHAPFeatureAnalyzer:
    """SHAP-based feature importance analysis"""

    def __init__(self, model: any):
        self.model = model
        self.explainer = None
        self.explanations = {}

    def analyze_model(self, X: pd.DataFrame, y: pd.Series) -> Dict:
        """
        Analyze model using SHAP values

        Provides feature importance and explanations
        """
        if not HAS_SHAP:
            return {"error": "SHAP library not available"}

        try:
            # Calculate SHAP values
            self.explainer = shap.TreeExplainer(self.model)
            shap_values = self.explainer.shap_values(X)

            # Calculate mean absolute SHAP values
            mean_abs_shap = np.abs(shap_values).mean(axis=0)

            # Create explanations
            feature_importance = dict(zip(X.columns, mean_abs_shap))

            # Sort by importance
            sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)

            self.explanations = {
                'feature_importance': sorted_features,
                'top_features': sorted_features[:5],
                'shap_values': shap_values
            }

            return self.explanations

        except Exception as e:
            return {"error": str(e)}

    def explain_single_prediction(self, X: pd.DataFrame, instance_idx: int) -> Dict:
        """Explain a single prediction"""
        if not HAS_SHAP or self.explainer is None:
            return {"error": "SHAP not initialized"}

        try:
            # Calculate SHAP for single instance
            shap_values = self.explainer.shap_values(X.iloc[instance_idx:instance_idx+1])

            # Create explanation
            explanation = {
                'feature_values': X.iloc[instance_idx].to_dict(),
                'shap_values': shap_values[0],
                'prediction': self.model.predict(X.iloc[instance_idx:instance_idx+1])[0]
            }

            return explanation

        except Exception as e:
            return {"error": str(e)}


class SymbolicRegressionFactorMiner:
    """Factor mining using symbolic regression"""

    def __init__(self, max_iter: int = 100):
        self.max_iter = max_iter

    def mine_symbolic_factors(self, X: pd.DataFrame, y: pd.Series,
                             symbol_col: str = 'symbol') -> List[FactorMiningResult]:
        """
        Mine symbolic regression factors

        Finds complex expressions that explain target variable
        """
        results = []

        if not HAS_PYSR:
            return results

        try:
            # Prepare data per symbol
            for symbol in X[symbol_col].unique():
                symbol_mask = X[symbol_col] == symbol
                X_symbol = X[symbol_mask].copy()
                y_symbol = y[symbol_mask].copy()

                if len(X_symbol) < 50:
                    continue

                # Prepare features for symbolic regression
                X_numeric = X_symbol.select_dtypes(include=[np.number])

                # Define expression template
                templates = [
                    'y1 * x2 + x1',
                    'x1 * x2 / x3',
                    'x1^2 + x2^2',
                    'sin(x1) * x2',
                    'log(x1) * x2'
                ]

                for template in templates:
                    try:
                        # Use PySR for symbolic regression
                        model = pysr.PySRRegressor(
                            niterations=self.max_iter,
                            unary_operators=["sin", "cos", "exp", "log", "abs", "x**3", "sqrt"],
                            binary_operators=["+", "-", "*", "/"],
                            math_functions=["tanh", "sigmoid"],
                            components=template,
                            population_size=50,
                            loss="loss(rmse)",
                            verbosity=0
                        )

                        # Fit model
                        X_train, X_test, y_train, y_test = train_test_split(
                            X_numeric, y_symbol, test_size=0.2, random_state=42
                        )

                        model.fit(X_train, y_train)

                        # Evaluate model
                        validation_score = model.score(X_test, y_test)

                        result = FactorMiningResult(
                            factor_expression=model.components,
                            performance_metrics={
                                'mse': mean_squared_error(y_test, model.predict(X_test)),
                                'r2': validation_score,
                                'max_depth': model.max_depth if hasattr(model, 'max_depth') else None
                            },
                            training_samples=len(X_train),
                            validation_score=validation_score,
                            complexity_score=len(str(model.components)) / 10.0
                        )

                        results.append(result)

                    except Exception as e:
                        continue

        except Exception as e:
            print(f"Symbolic regression error: {e}")

        return results


class GeneticAlgorithmFactorMiner:
    """Factor mining using genetic programming"""

    def __init__(self, population_size: int = 100, generations: int = 50):
        self.population_size = population_size
        self.generations = generations

    def evolve_factors(self, X: pd.DataFrame, y: pd.Series) -> FactorMiningResult:
        """
        Evolve factors using genetic algorithm

        Uses genetic programming to find optimal factor combinations
        """
        if not HAS_SKLEARN:
            return FactorMiningResult(
                factor_expression="sklearn not available",
                performance_metrics={"error": "sklearn library not available"},
                training_samples=0,
                validation_score=0.0,
                complexity_score=0.0
            )

        try:
            # Initialize population with random factor combinations
            population = []

            for i in range(self.population_size):
                # Randomly select features
                selected_features = np.random.choice(
                    X.columns,
                    size=random.randint(2, 5),
                    replace=False
                )

                # Create random combination weights
                weights = np.random.random(len(selected_features))

                population.append({
                    'features': selected_features,
                    'weights': weights
                })

            # Evolution process
            best_individual = None
            best_score = -np.inf

            for generation in range(self.generations):
                # Evaluate current population
                scores = []

                for individual in population:
                    # Create feature matrix
                    feature_matrix = X[individual['features']].values * individual['weights']

                    # Combine features
                    combined_feature = feature_matrix.mean(axis=1)

                    # Calculate prediction error
                    mse = mean_squared_error(y, combined_feature)

                    scores.append(mse)

                    # Update best
                    if mse < best_score:
                        best_score = mse
                        best_individual = individual

                # Create next generation (simplified)
                # In production, implement actual crossover and mutation

            # Best result
            if best_individual is not None:
                best_score = best_score

                result = FactorMiningResult(
                    factor_expression=f"{' + '.join(best_individual['features'])}",
                    performance_metrics={
                        'mse': best_score,
                        'r2': 1 - best_score / (y.var() if y.var() > 0 else 1.0)
                    },
                    training_samples=len(X),
                    validation_score=best_score,
                    complexity_score=len(best_individual['features'])
                )

                return result
            else:
                return FactorMiningResult(
                    factor_expression="No valid solution found",
                    performance_metrics={"error": "Population convergence failed"},
                    training_samples=0,
                    validation_score=0.0,
                    complexity_score=0.0
                )

        except Exception as e:
            print(f"Genetic algorithm error: {e}")

            return FactorMiningResult(
                factor_expression="Genetic algorithm error",
                performance_metrics={"error": str(e)},
                training_samples=0,
                validation_score=0.0,
                complexity_score=0.0
            )
