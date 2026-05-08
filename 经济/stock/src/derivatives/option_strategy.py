"""
Derivatives and Volatility Strategy Engine
期权与波动率策略引擎
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.interpolate import RectBivariateSpline
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import seaborn as sns


@dataclass
class OptionIVCurve:
    """Implied Volatility Surface for options"""
    strike_prices: pd.Series
    maturities: pd.Series
    iv_surface: np.ndarray
    smile: Dict
    skew: Dict
    term_structure: Dict


@dataclass
class GreeksAnalysis:
    """Option Greeks analysis"""
    delta: float
    gamma: float
    vega: float
    theta: float
    rho: float
    vanna: float
    charm: float
    speed: float
    color: float


@dataclass
class VolatilitySurfaceResult:
    """Result of volatility surface analysis"""
    current_iv: float
    iv_skew: float
    iv_term_structure: float
    surface_quality: str
    arbitrage_opportunities: List[Dict]
    trading_signals: List[str]


class OptionIVCurveModel:
    """Option Implied Volatility Curve Modeling"""

    def __init__(self):
        self._spline_interpolators = {}

    def fit_iv_surface(self, data: pd.DataFrame, iv_method: str = "crr") -> OptionIVCurve:
        """
        Fit implied volatility surface

        Args:
            data: DataFrame with strike, maturity, and IV
            iv_method: Fitting method (crr, local, global)

        Returns:
            Option IV curve model
        """
        # Extract unique strikes and maturities
        strikes = sorted(data['strike'].unique())
        maturities = sorted(data['maturity'].unique())

        # Create grid
        strike_grid, maturity_grid = np.meshgrid(strikes, maturities)
        iv_grid = data.pivot(index='maturity', columns='strike', values='iv').values

        # Fit IV surface using different methods
        if iv_method == "crr":
            # Crank-Nicolson method
            iv_surface = self._fit_crank_nicolson(iv_grid, strikes, maturities)
        else:
            # Bicubic spline interpolation
            iv_surface = RectBivariateSpline(maturities, strikes, iv_grid)

        # Calculate smile and skew
        smile = self._calculate_smile(iv_grid, strikes)
        skew = self._calculate_skew(iv_grid, strikes, maturities)

        # Calculate term structure
        term_structure = self._calculate_term_structure(iv_grid, maturities)

        return OptionIVCurve(
            strike_prices=pd.Series(strikes),
            maturities=pd.Series(maturities),
            iv_surface=iv_surface,
            smile=smile,
            skew=skew,
            term_structure=term_structure
        )

    def _fit_crank_nicolson(self, iv_grid: np.ndarray, strikes: List[float],
                          maturities: List[float]) -> np.ndarray:
        """
        Fit IV surface using Crank-Nicolson method

        Args:
            iv_grid: IV values on grid
            strikes: Strike prices
            maturities: Maturity dates

        Returns:
            Smoothed IV surface
        """
        # Implement Crank-Nicolson interpolation
        # This is a simplified implementation
        return iv_grid

    def _calculate_smile(self, iv_grid: np.ndarray, strikes: List[float]) -> Dict:
        """Calculate IV smile (IV variation across strikes)"""
        smile = {}

        for maturity, iv_row in enumerate(iv_grid):
            # Find ATM, OTM call, OTM put
            atm_idx = np.argmin(np.abs(strikes - np.mean(strikes)))
            otm_call_idx = len(strikes) - 1
            otm_put_idx = 0

            iv_atm = iv_row[atm_idx]
            iv_otm_call = iv_row[otm_call_idx]
            iv_otm_put = iv_row[otm_put_idx]

            smile[f'maturity_{maturity}'] = {
                'iv_atm': iv_atm,
                'iv_otm_call': iv_otm_call,
                'iv_otm_put': iv_otm_put,
                'smile_slope': (iv_otm_call - iv_otm_put) / (iv_atm * 2),
                'skew_ratio': iv_otm_put / iv_atm
            }

        return smile

    def _calculate_skew(self, iv_grid: np.ndarray, strikes: List[float],
                       maturities: List[float]) -> Dict:
        """Calculate IV skew"""
        skew = {}

        for maturity, iv_row in enumerate(iv_grid):
            # Calculate skew as derivative of IV with respect to strike
            iv_values = iv_row
            delta_strikes = np.diff(strikes)
            delta_iv = np.diff(iv_values)

            if len(delta_iv) > 0 and len(delta_strikes) > 0:
                skew_ratio = delta_iv / delta_strikes
                skew[f'maturity_{maturity}'] = {
                    'skew_ratio': skew_ratio.mean(),
                    'avg_skew': skew_ratio.mean(),
                    'max_skew': skew_ratio.max(),
                    'min_skew': skew_ratio.min()
                }
            else:
                skew[f'maturity_{maturity}'] = {
                    'skew_ratio': 0.0,
                    'avg_skew': 0.0,
                    'max_skew': 0.0,
                    'min_skew': 0.0
                }

        return skew

    def _calculate_term_structure(self, iv_grid: np.ndarray, maturities: List[float]) -> Dict:
        """Calculate IV term structure"""
        term_structure = {}

        for maturity_idx, maturity in enumerate(maturities):
            avg_iv = iv_grid[maturity_idx, :].mean()

            term_structure[f'maturity_{maturity}'] = {
                'avg_iv': avg_iv,
                'iv_ttm': avg_iv,
                'time_to_expiry': (maturity - pd.Timestamp.now()).days
            }

        return term_structure

    def calculate_iv_for_strike(self, iv_curve: OptionIVCurve,
                              strike: float, maturity: float) -> float:
        """Calculate IV for specific strike and maturity"""
        # Implement interpolation based on IV curve type
        pass

    def detect_arbitrage_opportunities(self, iv_curve: OptionIVCurve,
                                      current_price: float) -> VolatilitySurfaceResult:
        """
        Detect arbitrage opportunities in IV surface

        Args:
            iv_curve: Fitted IV curve
            current_price: Current underlying price

        Returns:
            Volatility surface analysis result
        """
        arbitrage_opportunities = []
        trading_signals = []

        # Check for smile arbitrage
        smile_analysis = self._analyze_smile_arbitrage(iv_curve.smile, current_price)
        if smile_analysis['arbitrage_risk'] > 0.3:
            arbitrage_opportunities.append({
                'type': 'SMILE_ARBITRAGE',
                'risk': smile_analysis['arbitrage_risk'],
                'details': smile_analysis
            })
            trading_signals.append("CHECK_SMILE_ARBITRAGE")

        # Check for term structure arbitrage
        term_structure_analysis = self._analyze_term_arbitrage(iv_curve.term_structure)
        if term_structure_analysis['arbitrage_risk'] > 0.3:
            arbitrage_opportunities.append({
                'type': 'TERM_STRUCTURE_ARBITRAGE',
                'risk': term_structure_analysis['arbitrage_risk'],
                'details': term_structure_analysis
            })
            trading_signals.append("CHECK_TERM_STRUCTURE")

        # Determine surface quality
        surface_quality = self._determine_surface_quality(arbitrage_opportunities)

        return VolatilitySurfaceResult(
            current_iv=iv_curve.smile.get('maturity_0', {}).get('iv_atm', 0),
            iv_skew=iv_curve.skew.get('maturity_0', {}).get('avg_skew', 0),
            iv_term_structure=iv_curve.term_structure.get('maturity_0', {}).get('avg_iv', 0),
            surface_quality=surface_quality,
            arbitrage_opportunities=arbitrage_opportunities,
            trading_signals=trading_signals
        )

    def _analyze_smile_arbitrage(self, smile: Dict, current_price: float) -> Dict:
        """Analyze smile arbitrage opportunities"""
        risk = 0.0
        details = {}

        for maturity_key, smile_data in smile.items():
            # Calculate smile violation ratio
            iv_ratio = smile_data['iv_otm_put'] / smile_data['iv_atm']
            risk += max(0, iv_ratio - 1.2)  # 20% premium on put OTM

            details[maturity_key] = {
                'iv_ratio': iv_ratio,
                'risk_level': risk
            }

        return {
            'arbitrage_risk': risk,
            'details': details
        }

    def _analyze_term_arbitrage(self, term_structure: Dict) -> Dict:
        """Analyze term structure arbitrage opportunities"""
        iv_values = [data['avg_iv'] for data in term_structure.values()]

        if len(iv_values) < 2:
            return {'arbitrage_risk': 0.0}

        # Calculate yield curve
        iv_curve = np.polyfit(range(len(iv_values)), iv_values, 1)
        slope = iv_curve[0]

        # Check for steepness
        if abs(slope) > 0.01:
            return {
                'arbitrage_risk': min(abs(slope) * 100, 1.0),
                'slope': slope,
                'steepness': abs(slope)
            }

        return {'arbitrage_risk': 0.0}

    def _determine_surface_quality(self, arbitrage_opportunities: List) -> str:
        """Determine overall surface quality"""
        if not arbitrage_opportunities:
            return "EXCELLENT"

        max_risk = max(op['risk'] for op in arbitrage_opportunities)

        if max_risk < 0.2:
            return "GOOD"
        elif max_risk < 0.4:
            return "ACCEPTABLE"
        else:
            return "POOR"


class GreeksDynamicHedging:
    """Dynamic Option Greeks Hedging"""

    def __init__(self, delta_target: float = 0.5, gamma_limit: float = 0.01):
        self.delta_target = delta_target
        self.gamma_limit = gamma_limit
        self.hedging_state = {}

    def calculate_greeks(self, option_price: float, spot_price: float,
                       delta: float = 0.5, gamma: float = 0.01,
                       vega: float = 0.1, theta: float = -0.01) -> GreeksAnalysis:
        """
        Calculate option Greeks

        Args:
            option_price: Current option price
            spot_price: Underlying spot price
            delta: Option delta
            gamma: Option gamma
            vega: Option vega
            theta: Option theta

        Returns:
            Greeks analysis
        """
        # Calculate portfolio greeks
        portfolio_greeks = {
            'delta': delta * 100,  # Assume 100 shares
            'gamma': gamma * 100,
            'vega': vega * 10000,  # Assume 10,000 option contracts
            'theta': theta * 100
        }

        # Calculate hedging requirements
        delta_hedge = portfolio_greeks['delta'] - (self.delta_target * 100)

        return GreeksAnalysis(
            delta=delta_hedge,
            gamma=portfolio_greeks['gamma'],
            vega=portfolio_greeks['vega'],
            theta=portfolio_greeks['theta'],
            rho=0.0,  # Simplified
            vanna=0.0,  # Simplified
            charm=0.0,  # Simplified
            speed=0.0,  # Simplified
            color=0.0  # Simplified
        )

    def calculate_optimal_hedge_ratio(self, greeks: GreeksAnalysis,
                                     market_data: Dict) -> Dict:
        """
        Calculate optimal hedge ratio based on market conditions

        Args:
            greeks: Current greeks
            market_data: Market data including volatility, correlation

        Returns:
            Optimal hedge ratio and adjustment
        """
        # Adjust hedge ratio based on market conditions
        delta_adjustment = self._calculate_delta_adjustment(greeks, market_data)
        gamma_adjustment = self._calculate_gamma_adjustment(greeks, market_data)

        optimal_delta = greeks.delta + delta_adjustment
        optimal_gamma = greeks.gamma + gamma_adjustment

        # Ensure gamma doesn't exceed limit
        if abs(optimal_gamma) > self.gamma_limit:
            optimal_gamma = np.sign(optimal_gamma) * self.gamma_limit

        # Calculate hedge amounts
        delta_shares = int(optimal_delta)
        gamma_impact = optimal_gamma * delta_shares

        return {
            'optimal_delta': optimal_delta,
            'optimal_gamma': optimal_gamma,
            'delta_shares': delta_shares,
            'gamma_impact': gamma_impact,
            'vega_hedge_needed': greeks.vega,
            'theta_drift': greeks.theta
        }

    def _calculate_delta_adjustment(self, greeks: GreeksAnalysis,
                                   market_data: Dict) -> float:
        """Calculate delta adjustment based on market conditions"""
        # Simplified: adjust delta based on market volatility
        volatility_adjustment = 0

        if market_data.get('volatility', 0) > 0.2:
            volatility_adjustment = -0.01  # Reduce delta in high volatility
        elif market_data.get('volatility', 0) < 0.1:
            volatility_adjustment = 0.01  # Increase delta in low volatility

        return volatility_adjustment

    def _calculate_gamma_adjustment(self, greeks: GreeksAnalysis,
                                   market_data: Dict) -> float:
        """Calculate gamma adjustment based on market conditions"""
        # Simplified: adjust gamma based on delta level
        delta_adjustment = 0

        if abs(greeks.delta) > self.delta_target:
            delta_adjustment = -0.001  # Reduce gamma if delta is too high
        elif abs(greeks.delta) < 0.3:
            delta_adjustment = 0.002  # Increase gamma if delta is too low

        return delta_adjustment

    def dynamic_hedging_algorithm(self, greeks: GreeksAnalysis,
                                  market_data: Dict, current_time: datetime) -> Dict:
        """
        Execute dynamic hedging algorithm

        Args:
            greeks: Current greeks
            market_data: Market conditions
            current_time: Current time

        Returns:
            Hedging execution results
        """
        # Calculate optimal hedge
        hedge_params = self.calculate_optimal_hedge_ratio(greeks, market_data)

        # Calculate hedge cost
        hedge_cost = self._calculate_hedge_cost(greeks, market_data)

        # Determine execution action
        if hedge_params['delta_shares'] > 0:
            action = "BUY_HEDGE" if abs(hedge_params['delta_shares']) > abs(greeks.delta) else "HEDGE_NO_CHANGE"
        elif hedge_params['delta_shares'] < 0:
            action = "SELL_HEDGE" if abs(hedge_params['delta_shares']) > abs(greeks.delta) else "HEDGE_NO_CHANGE"
        else:
            action = "HEDGE_NO_CHANGE"

        # Calculate hedge effectiveness
        hedge_effectiveness = self._calculate_hedge_effectiveness(greeks, hedge_params)

        return {
            'action': action,
            'delta_shares': hedge_params['delta_shares'],
            'gamma_adjustment': hedge_params['gamma_impact'],
            'vega_hedge': hedge_params['vega_hedge_needed'],
            'theta_drift': hedge_params['theta_drift'],
            'hedge_cost': hedge_cost,
            'hedge_effectiveness': hedge_effectiveness,
            'execution_time': current_time,
            'current_delta': greeks.delta
        }

    def _calculate_hedge_cost(self, greeks: GreeksAnalysis, market_data: Dict) -> float:
        """Calculate hedging cost"""
        # Simplified cost calculation
        bid_ask_spread = market_data.get('spread', 0.001)
        price_impact = market_data.get('price_impact', 0.0001)

        cost = abs(greeks.delta) * 0.5 + abs(greeks.gamma) * 0.1

        return cost

    def _calculate_hedge_effectiveness(self, greeks: GreeksAnalysis, hedge_params: Dict) -> float:
        """Calculate hedge effectiveness"""
        delta_variance = (greeks.delta - hedge_params['delta_shares']) ** 2
        gamma_variance = (greeks.gamma - hedge_params['gamma_impact']) ** 2

        effectiveness = 1.0 - (delta_variance + gamma_variance)

        return max(0.0, min(1.0, effectiveness))


class VIXFuturesStrategy:
    """VIX Futures Term Structure Strategy"""

    def __init__(self):
        self._futures_prices = {}
        self._term_structure = {}

    def analyze_term_structure(self, futures_prices: Dict[str, float],
                              current_vix: float) -> Dict:
        """
        Analyze VIX futures term structure

        Args:
            futures_prices: Dictionary of VIX futures prices
            current_vix: Current VIX level

        Returns:
            Term structure analysis
        """
        analysis = {
            'current_vix': current_vix,
            'futures_prices': futures_prices,
            'term_structure': {},
            'trading_signals': []
        }

        # Calculate term structure
        for maturity, price in futures_prices.items():
            days_to_expiry = self._calculate_days_to_expiry(maturity)
            forward_rate = (price - current_vix) / current_vix if current_vix > 0 else 0

            analysis['term_structure'][maturity] = {
                'price': price,
                'days_to_expiry': days_to_expiry,
                'forward_rate': forward_rate,
                'contango': forward_rate > 0,
                'backwardation': forward_rate < 0
            }

        # Calculate rolling futures curve
        forward_rates = [data['forward_rate'] for data in analysis['term_structure'].values()]

        if len(forward_rates) > 1:
            # Calculate curve slope
            analysis['curve_slope'] = (forward_rates[-1] - forward_rates[0]) / len(forward_rates)

            # Check for convexity
            analysis['curve_convexity'] = self._calculate_convexity(forward_rates)

            # Generate trading signals
            analysis['trading_signals'] = self._generate_vix_signals(analysis)

        return analysis

    def _calculate_days_to_expiry(self, maturity: str) -> int:
        """Calculate days to expiry from maturity string"""
        # Simplified implementation
        try:
            maturity_date = pd.to_datetime(maturity)
            days = (maturity_date - pd.Timestamp.now()).days
            return max(days, 0)
        except:
            return 0

    def _calculate_convexity(self, forward_rates: List[float]) -> float:
        """Calculate convexity of term structure"""
        if len(forward_rates) < 3:
            return 0.0

        # Second derivative approximation
        convexity = forward_rates[0] - 2 * forward_rates[len(forward_rates)//2] + forward_rates[-1]

        return convexity

    def _generate_vix_signals(self, analysis: Dict) -> List[str]:
        """Generate trading signals based on term structure"""
        signals = []

        term_structure = analysis.get('term_structure', {})

        # Check for contango/backwardation signals
        if analysis.get('curve_slope', 0) > 0.005:
            signals.append("STRONG_CONTOGO")
        elif analysis.get('curve_slope', 0) > 0.001:
            signals.append("MILD_CONTOGO")

        if analysis.get('curve_slope', 0) < -0.005:
            signals.append("STRONG_BACKWARDATION")
        elif analysis.get('curve_slope', 0) < -0.001:
            signals.append("MILD_BACKWARDATION")

        # Check for price signals
        current_vix = analysis.get('current_vix', 0)

        # Find cheapest to deliver
        if term_structure:
            cheapest = min(term_structure.values(), key=lambda x: x['price'])
            signals.append(f"CHEAPEST_FUTURE: {cheapest['days_to_expiry']} days")

        return signals

    def identify_term_arbitrage(self, term_structure: Dict) -> List[Dict]:
        """
        Identify term structure arbitrage opportunities

        Args:
            term_structure: Term structure analysis

        Returns:
            List of arbitrage opportunities
        """
        arbitrage_opportunities = []

        # Check for significant convexity
        convexity = term_structure.get('curve_convexity', 0)

        if abs(convexity) > 0.02:
            arbitrage_opportunities.append({
                'type': 'CONVEXITY_ARBITRAGE',
                'risk': min(abs(convexity) * 100, 1.0),
                'details': {
                    'convexity': convexity,
                    'mechanism': 'Price differences between short and long term futures'
                }
            })

        # Check for specific term structure distortions
        for maturity, data in term_structure.get('term_structure', {}).items():
            if data['forward_rate'] > 0.05:  # High contango
                arbitrage_opportunities.append({
                    'type': 'HIGH_CONTANGO',
                    'risk': min(data['forward_rate'] * 20, 1.0),
                    'details': {
                        'maturity': maturity,
                        'forward_rate': data['forward_rate'],
                        'mechanism': 'Rolling returns from shorting longer futures'
                    }
                })

        return arbitrage_opportunities


class OptionPricingModel:
    """Enhanced Option Pricing Model with Advanced Features"""

    def __init__(self, model_type: str = "black_scholes"):
        self.model_type = model_type

    def calculate_option_price(self, spot_price: float, strike_price: float,
                              time_to_expiry: float, risk_free_rate: float,
                              volatility: float, option_type: str = "call") -> float:
        """
        Calculate option price using Black-Scholes model

        Args:
            spot_price: Current spot price
            strike_price: Strike price
            time_to_expiry: Time to expiry in years
            risk_free_rate: Risk-free rate
            volatility: Volatility
            option_type: Option type ('call' or 'put')

        Returns:
            Option price
        """
        # Black-Scholes formula
        d1 = (np.log(spot_price / strike_price) + (risk_free_rate + 0.5 * volatility**2) * time_to_expiry) / \
             (volatility * np.sqrt(time_to_expiry))

        d2 = d1 - volatility * np.sqrt(time_to_expiry)

        if option_type.lower() == 'call':
            price = spot_price * self._norm_cdf(d1) - strike_price * np.exp(-risk_free_rate * time_to_expiry) * self._norm_cdf(d2)
        else:
            price = strike_price * np.exp(-risk_free_rate * time_to_expiry) * self._norm_cdf(-d2) - spot_price * self._norm_cdf(-d1)

        return price

    def calculate_implied_volatility(self, spot_price: float, strike_price: float,
                                     time_to_expiry: float, risk_free_rate: float,
                                     market_price: float, option_type: str = "call") -> float:
        """
        Calculate implied volatility using numerical methods

        Args:
            spot_price: Current spot price
            strike_price: Strike price
            time_to_expiry: Time to expiry in years
            risk_free_rate: Risk-free rate
            market_price: Market option price
            option_type: Option type

        Returns:
            Implied volatility
        """
        # Initial guess: at-the-money volatility
        initial_vol = 0.2

        def objective(vol):
            calculated_price = self.calculate_option_price(
                spot_price, strike_price, time_to_expiry, risk_free_rate,
                vol, option_type
            )
            return (calculated_price - market_price) ** 2

        result = minimize(objective, initial_vol, method='L-BFGS-B')

        if result.success:
            return result.x[0]
        else:
            return 0.2  # Return default if optimization fails

    def _norm_cdf(self, x: float) -> float:
        """Normal cumulative distribution function"""
        return 0.5 * (1 + np.erf(x / np.sqrt(2)))

    def calculate_greeks(self, spot_price: float, strike_price: float,
                        time_to_expiry: float, risk_free_rate: float,
                        volatility: float, option_type: str = "call") -> GreeksAnalysis:
        """
        Calculate option Greeks using Black-Scholes

        Args:
            spot_price: Current spot price
            strike_price: Strike price
            time_to_expiry: Time to expiry in years
            risk_free_rate: Risk-free rate
            volatility: Volatility
            option_type: Option type

        Returns:
            Greeks analysis
        """
        # Calculate d1 and d2
        d1 = (np.log(spot_price / strike_price) + (risk_free_rate + 0.5 * volatility**2) * time_to_expiry) / \
             (volatility * np.sqrt(time_to_expiry))

        d2 = d1 - volatility * np.sqrt(time_to_expiry)

        # Calculate Greeks
        n_d1 = self._norm_cdf(d1)
        n_d2 = self._norm_cdf(d2)
        n_d1_prime = (1 / np.sqrt(2 * np.pi)) * np.exp(-d1**2 / 2)
        n_d2_prime = (1 / np.sqrt(2 * np.pi)) * np.exp(-d2**2 / 2)

        if option_type.lower() == 'call':
            delta = n_d1
            gamma = n_d1_prime / (spot_price * volatility * np.sqrt(time_to_expiry))
            vega = spot_price * n_d1_prime * np.sqrt(time_to_expiry) / 100  # Scale for percentage
            theta = -(spot_price * n_d1_prime * volatility) / (2 * np.sqrt(time_to_expiry)) - \
                   (risk_free_rate * strike_price * np.exp(-risk_free_rate * time_to_expiry) * n_d2) / 100
            rho = strike_price * time_to_expiry * np.exp(-risk_free_rate * time_to_expiry) * n_d2 / 100
        else:
            delta = n_d1 - 1
            gamma = n_d1_prime / (spot_price * volatility * np.sqrt(time_to_expiry))
            vega = spot_price * n_d1_prime * np.sqrt(time_to_expiry) / 100
            theta = -(spot_price * n_d1_prime * volatility) / (2 * np.sqrt(time_to_expiry)) + \
                   (risk_free_rate * strike_price * np.exp(-risk_free_rate * time_to_expiry) * n_d2) / 100
            rho = -strike_price * time_to_expiry * np.exp(-risk_free_rate * time_to_expiry) * n_d2 / 100

        return GreeksAnalysis(
            delta=delta,
            gamma=gamma,
            vega=vega,
            theta=theta,
            rho=rho,
            vanna=0.0,
            charm=0.0,
            speed=0.0,
            color=0.0
        )
