"""
Macroeconomic Quantitative Model and Policy Simulator
宏观量化模型与央行政策模拟器
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.optimize import minimize
from scipy.interpolate import CubicSpline


@dataclass
class CentralBankPolicy:
    """Central bank policy information"""
    policy_rate: float
    target_inflation: float
    inflation_rate: float
    unemployment_rate: float
    gdp_growth: float
    policy_stance: str  # "TIGHT", "MODERATE", "ACCOMMODATIVE"
    confidence_level: float


@dataclass
class PolicySimulatorResult:
    """Result of policy simulation"""
    predicted_rate_change: float
    probability_hike: float
    probability_cut: float
    probability_hold: float
    expected_rate: float
    timing: str


@dataclass
class MacroFactorShock:
    """Macro factor shock analysis"""
    factor_name: str
    shock_type: str  # "positive", "negative", "zero"
    impact_magnitude: float
    market_response: str
    duration: int


class CentralBankPolicySimulator:
    """Central Bank Policy Simulator based on Taylor Rule"""

    def __init__(self, base_rate: float = 2.5):
        self.base_rate = base_rate
        self.taylor_rule_params = {
            'r_star': 2.0,      # Natural interest rate
            'inflation_target': 2.0,  # 2% target
            'output_gap_weight': 0.5,
            'inflation_weight': 0.5
        }

    def calculate_taylor_rule_rate(self, current_rate: float, inflation_rate: float,
                                   output_gap: float) -> float:
        """
        Calculate optimal policy rate using Taylor Rule

        Args:
            current_rate: Current interest rate
            inflation_rate: Current inflation rate
            output_gap: GDP output gap (positive = above potential)

        Returns:
            Taylor rule recommended rate
        """
        r_star = self.taylor_rule_params['r_star']
        target_inflation = self.taylor_rule_params['inflation_target']
        inflation_gap = inflation_rate - target_inflation
        output_gap_weight = self.taylor_rule_params['output_gap_weight']
        inflation_weight = self.taylor_rule_params['inflation_weight']

        # Taylor rule formula
        recommended_rate = r_star + inflation_gap * inflation_weight + \
                          output_gap * output_gap_weight * 0.5

        return recommended_rate

    def simulate_policy_response(self, current_rate: float, inflation_rate: float,
                                 output_gap: float) -> PolicySimulatorResult:
        """
        Simulate central bank policy response

        Args:
            current_rate: Current policy rate
            inflation_rate: Current inflation rate
            output_gap: GDP output gap

        Returns:
            Policy simulation result
        """
        recommended_rate = self.calculate_taylor_rule_rate(current_rate, inflation_rate, output_gap)

        rate_change = recommended_rate - current_rate

        # Calculate probabilities
        probability_hike = self._calculate_probability(rate_change, 0.01, 'positive')
        probability_cut = self._calculate_probability(rate_change, -0.01, 'negative')
        probability_hold = 1 - probability_hike - probability_cut

        # Determine timing
        if abs(rate_change) < 0.005:
            timing = "NEXT_MEETING"
        elif rate_change > 0:
            timing = "IMMEDIATE" if rate_change > 0.25 else "NEXT_MEETING"
        else:
            timing = "NEXT_MEETING"

        # Determine policy stance
        if rate_change > 0.25:
            policy_stance = "TIGHT"
        elif rate_change < -0.25:
            policy_stance = "ACCOMMODATIVE"
        else:
            policy_stance = "MODERATE"

        return PolicySimulatorResult(
            predicted_rate_change=rate_change,
            probability_hike=probability_hike,
            probability_cut=probability_cut,
            probability_hold=probability_hold,
            expected_rate=recommended_rate,
            timing=timing
        )

    def _calculate_probability(self, rate_change: float, threshold: float,
                              direction: str) -> float:
        """Calculate probability based on rate change"""
        if direction == 'positive' and rate_change > threshold:
            # Use logistic function
            x = rate_change / threshold
            prob = 1 / (1 + np.exp(-x))
            return min(max(prob, 0.1), 0.9)
        elif direction == 'negative' and rate_change < -threshold:
            x = abs(rate_change) / threshold
            prob = 1 / (1 + np.exp(-x))
            return min(max(prob, 0.1), 0.9)
        else:
            return 0.1

    def analyze_macro_conditions(self, inflation_rate: float, output_gap: float,
                                unemployment_rate: float) -> Dict:
        """
        Analyze macroeconomic conditions for policy recommendations

        Args:
            inflation_rate: Current inflation rate
            output_gap: GDP output gap
            unemployment_rate: Unemployment rate

        Returns:
            Macroeconomic analysis
        """
        conditions = {
            'inflation': {
                'current': inflation_rate,
                'status': 'HIGH' if inflation_rate > 2.5 else 'NORMAL' if inflation_rate < 1.5 else 'LOW'
            },
            'output': {
                'current': output_gap,
                'status': 'OVERHEATED' if output_gap > 1.5 else 'UNDERPERFORMING' if output_gap < -1.5 else 'NORMAL'
            },
            'employment': {
                'current': unemployment_rate,
                'status': 'HIGH_UNEMPLOYMENT' if unemployment_rate > 6 else 'LOW_UNEMPLOYMENT' if unemployment_rate < 4 else 'NORMAL'
            }
        }

        # Overall assessment
        if conditions['inflation']['status'] == 'HIGH' and conditions['output']['status'] == 'OVERHEATED':
            overall = "INFLATIONARY_PRESSURE"
        elif conditions['inflation']['status'] == 'LOW' and conditions['output']['status'] == 'UNDERPERFORMING':
            overall = "DEFlationary_RISK"
        else:
            overall = "STABLE"

        conditions['overall_assessment'] = overall

        return conditions

    def generate_macro_forecast(self, current_rate: float, inflation_rate: float,
                              output_gap: float, forecast_horizon: int = 12) -> pd.DataFrame:
        """
        Generate macroeconomic forecast over time horizon

        Args:
            current_rate: Current policy rate
            inflation_rate: Current inflation rate
            output_gap: Current output gap
            forecast_horizon: Number of periods to forecast

        Returns:
            Forecast time series
        """
        forecast_periods = []

        current_inflation = inflation_rate
        current_output = output_gap
        current_rate_temp = current_rate

        for period in range(forecast_horizon):
            # Taylor rule for next period
            next_rate = self.calculate_taylor_rule_rate(
                current_rate_temp, current_inflation, current_output
            )

            # Update variables (simplified dynamics)
            current_rate_temp = next_rate
            current_inflation += np.random.normal(0, 0.1)  # Random walk
            current_output += np.random.normal(0, 0.05)

            forecast_periods.append({
                'period': period,
                'predicted_rate': next_rate,
                'predicted_inflation': current_inflation,
                'predicted_output_gap': current_output,
                'policy_stance': self._get_policy_stance(next_rate, current_rate)
            })

        return pd.DataFrame(forecast_periods)

    def _get_policy_stance(self, rate: float, current_rate: float) -> str:
        """Determine policy stance based on rate change"""
        rate_change = rate - current_rate

        if rate_change > 0.25:
            return "TIGHT"
        elif rate_change < -0.25:
            return "ACCOMMODATIVE"
        else:
            return "MODERATE"


class MacroFactorShockModel:
    """Macro Factor Shock Model for economic data releases"""

    def __init__(self, lookback_periods: int = 20):
        self.lookback_periods = lookback_periods
        self._market_regimes = {}
        self._impact_history = {}

    def analyze_macro_shock(self, data_name: str, actual_value: float,
                           expected_value: float, surprise_direction: str) -> MacroFactorShock:
        """
        Analyze macroeconomic data shock

        Args:
            data_name: Name of economic indicator
            actual_value: Actual reported value
            expected_value: Market expected value
            surprise_direction: 'positive', 'negative', or 'zero'

        Returns:
            Shock analysis
        """
        # Calculate surprise magnitude
        surprise_magnitude = abs(actual_value - expected_value) / abs(expected_value) if expected_value != 0 else 0

        # Determine market response
        market_response = self._determine_market_response(data_name, surprise_direction)

        # Determine duration impact
        duration = self._determine_impact_duration(data_name, surprise_direction)

        # Calculate risk
        risk_level = min(surprise_magnitude * 100, 1.0)

        return MacroFactorShock(
            factor_name=data_name,
            shock_type=surprise_direction,
            impact_magnitude=surprise_magnitude,
            market_response=market_response,
            duration=duration
        )

    def _determine_market_response(self, data_name: str, surprise_direction: str) -> str:
        """Determine market response to data surprise"""
        if data_name == 'CPI':
            if surprise_direction == 'positive':
                return "INFLATION_RISK_INCREASE"
            else:
                return "INFLATION_RISK_DECREASE"
        elif data_name == 'NON_FARM_PAYROLL':
            if surprise_direction == 'positive':
                return "BULLISH_LABOR_MARKET"
            else:
                return "BULLISH_UNEMPLOYMENT"
        elif data_name == 'GDP_GROWTH':
            if surprise_direction == 'positive':
                return "STRONG_ECONOMIC_GROWTH"
            else:
                return "WEAK_ECONOMIC_GROWTH"
        else:
            return "NEUTRAL_MARKET_RESPONSE"

    def _determine_impact_duration(self, data_name: str, surprise_direction: str) -> int:
        """Determine impact duration"""
        if data_name in ['CPI', 'GDP_GROWTH', 'NON_FARM_PAYROLL']:
            return 30  # Impact for 30 days
        elif data_name in ['UNEMPLOYMENT_RATE', 'FEDERAL_FUNDS_RATE']:
            return 60  # Impact for 60 days
        else:
            return 14  # Impact for 14 days

    def run_scenario_stress_test(self, current_rates: Dict, scenario: str) -> Dict:
        """
        Run scenario stress test for macro events

        Args:
            current_rates: Current interest rate levels
            scenario: Scenario name (e.g., 'high_inflation', 'recession')

        Returns:
            Stress test results
        """
        results = {
            'scenario': scenario,
            'market_impact': {},
            'portfolio_impact': {},
            'recommended_actions': []
        }

        if scenario == 'high_inflation':
            results['market_impact'] = {
                'stock_market': -0.15,  # 15% decline
                'bond_market': -0.20,  # 20% decline
                'commodity_market': 0.25,  # 25% increase
                'rate_curve': 'INVERTED_TILT'
            }

            results['recommended_actions'] = [
                'Increase position in commodities',
                'Reduce duration in bond portfolio',
                'Consider inflation-protected securities'
            ]

        elif scenario == 'recession':
            results['market_impact'] = {
                'stock_market': -0.30,  # 30% decline
                'bond_market': 0.10,  # 10% increase (flight to safety)
                'commodity_market': -0.20,  # 20% decline
                'rate_curve': 'FLATTENING_TILT'
            }

            results['recommended_actions'] = [
                'Increase allocation to high-quality bonds',
                'Reduce equity exposure',
                'Consider defensive sectors'
            ]

        elif scenario == 'tapering':
            results['market_impact'] = {
                'stock_market': -0.10,  # 10% decline
                'bond_market': -0.15,  # 15% decline
                'commodity_market': -0.10,  # 10% decline
                'rate_curve': 'STEEPENING_TILT'
            }

            results['recommended_actions'] = [
                'Monitor rate risk exposure',
                'Consider shorter duration bonds',
                'Be prepared for increased volatility'
            ]

        else:  # baseline scenario
            results['market_impact'] = {
                'stock_market': 0.0,
                'bond_market': 0.0,
                'commodity_market': 0.0,
                'rate_curve': 'NORMAL'
            }

        return results

    def analyze_geopolitical_risk(self, events: List[Dict],
                                 market_data: Dict) -> Dict:
        """
        Analyze geopolitical risk using news NLP

        Args:
            events: List of geopolitical events
            market_data: Current market data

        Returns:
            Geopolitical risk analysis
        """
        # Calculate risk score from events
        total_risk_score = 0.0
        event_impacts = []

        for event in events:
            event_risk = event.get('risk_level', 0.5)
            event_impact = event.get('market_impact', 0.3)

            total_risk_score += event_risk * event_impact

            event_impacts.append({
                'event': event.get('name', 'Unknown'),
                'risk_level': event_risk,
                'market_impact': event_impact,
                'affected_markets': event.get('affected_markets', []),
                'timeline': event.get('timeline', 'unknown')
            })

        # Calculate overall risk
        overall_risk = min(total_risk_score / len(events) if events else 0.5, 1.0)

        # Determine risk category
        if overall_risk > 0.7:
            risk_category = "CRITICAL"
        elif overall_risk > 0.5:
            risk_category = "HIGH"
        elif overall_risk > 0.3:
            risk_category = "MODERATE"
        else:
            risk_category = "LOW"

        return {
            'overall_risk_score': overall_risk,
            'risk_category': risk_category,
            'risk_direction': "ELEVATED" if overall_risk > 0.5 else "DECREASED" if overall_risk < 0.5 else "STABLE",
            'event_impacts': event_impacts,
            'affected_sectors': self._analyze_sector_exposure(event_impacts),
            'recommendations': self._generate_geopolitical_recommendations(risk_category)
        }

    def _analyze_sector_exposure(self, event_impacts: List[Dict]) -> Dict:
        """Analyze sector exposure based on geopolitical events"""
        sector_exposure = {}

        for impact in event_impacts:
            affected_markets = impact.get('affected_markets', [])

            for market in affected_markets:
                if market not in sector_exposure:
                    sector_exposure[market] = 0

                # Add risk exposure based on event severity
                risk_weight = impact['risk_level'] * impact['market_impact']
                sector_exposure[market] += risk_weight

        return sector_exposure

    def _generate_geopolitical_recommendations(self, risk_category: str) -> List[str]:
        """Generate recommendations based on risk category"""
        recommendations = []

        if risk_category == "CRITICAL":
            recommendations.extend([
                "Maintain high cash position",
                "Reduce equity exposure",
                "Consider hedging with options",
                "Monitor sector-specific risks"
            ])
        elif risk_category == "HIGH":
            recommendations.extend([
                "Reduce concentrated positions",
                "Consider inflation-protected securities",
                "Increase liquidity reserves"
            ])
        elif risk_category == "MODERATE":
            recommendations.extend([
                "Review sector exposure",
                "Consider defensive positioning",
                "Maintain adequate hedging"
            ])
        else:  # LOW
            recommendations.extend([
                "Continue current strategy",
                "Maintain adequate diversification",
                "Monitor geopolitical developments"
            ])

        return recommendations


class GlobalCapitalFlowTracker:
    """Global Capital Flow Tracking"""

    def __init__(self):
        self._capital_flows = {}
        self._cross_border_data = {}

    def analyze_foreign_capital_inflow(self, country: str,
                                      period: str = "quarterly") -> Dict:
        """
        Analyze foreign capital inflows for specific country

        Args:
            country: Country to analyze
            period: Period of analysis

        Returns:
            Capital flow analysis
        """
        # Mock capital flow data
        inflow_volume = np.random.uniform(10, 100)  # Billions USD
        inflow_trend = np.random.choice(['increasing', 'decreasing', 'stable'])

        outflow_volume = np.random.uniform(5, 50)  # Billions USD

        net_flow = inflow_volume - outflow_volume
        net_flow_percentage = (net_flow / inflow_volume * 100) if inflow_volume > 0 else 0

        return {
            'country': country,
            'period': period,
            'inflow_volume': inflow_volume,
            'inflow_trend': inflow_trend,
            'outflow_volume': outflow_volume,
            'net_flow': net_flow,
            'net_flow_percentage': net_flow_percentage,
            'capital_inflow_stability': "STABLE" if inflow_trend == 'stable' else "VOLATILE",
            'investment_climate': self._assess_investment_climate(net_flow_percentage)
        }

    def _assess_investment_climate(self, net_flow_percentage: float) -> str:
        """Assess investment climate based on net flows"""
        if net_flow_percentage > 50:
            return "STRONG_INVESTMENT_CLIMATE"
        elif net_flow_percentage > 20:
            return "GOOD_INVESTMENT_CLIMATE"
        elif net_flow_percentage < -30:
            return "POOR_INVESTMENT_CLIMATE"
        elif net_flow_percentage < -10:
            return "DECREASING_INVESTMENT_CLIMATE"
        else:
            return "STABLE_INVESTMENT_CLIMATE"

    def track_emerging_market_exposure(self, portfolio_value: float) -> Dict:
        """
        Track exposure to emerging markets

        Args:
            portfolio_value: Total portfolio value

        Returns:
            Emerging market exposure analysis
        """
        # Mock emerging market exposure
        total_emerging_exposure = portfolio_value * np.random.uniform(0.1, 0.3)

        region_exposure = {
            'asia': portfolio_value * np.random.uniform(0.4, 0.7),
            'latin_america': portfolio_value * np.random.uniform(0.1, 0.4),
            'emerging_europe': portfolio_value * np.random.uniform(0.05, 0.2),
            'middle_east': portfolio_value * np.random.uniform(0.05, 0.3)
        }

        risk_rating = self._calculate_emerging_market_risk(total_emerging_exposure)

        return {
            'total_emerging_exposure': total_emerging_exposure,
            'portfolio_percentage': total_emerging_exposure / portfolio_value,
            'region_exposure': region_exposure,
            'risk_rating': risk_rating,
            'suggested_rebalancing': self._generate_rebalancing_recommendations(total_emerging_exposure, portfolio_value)
        }

    def _calculate_emerging_market_risk(self, exposure_value: float) -> str:
        """Calculate emerging market risk rating"""
        exposure_ratio = exposure_value / (exposure_value + 1)  # Mock calculation

        if exposure_ratio > 0.5:
            return "HIGH_RISK"
        elif exposure_ratio > 0.3:
            return "MODERATE_RISK"
        else:
            return "LOW_RISK"

    def _generate_rebalancing_recommendations(self, exposure_value: float,
                                             portfolio_value: float) -> List[str]:
        """Generate rebalancing recommendations"""
        recommendations = []

        current_ratio = exposure_value / portfolio_value if portfolio_value > 0 else 0

        if current_ratio > 0.3:
            recommendations.append("Reduce emerging market exposure")
            recommendations.append("Consider developed market hedge")
        elif current_ratio < 0.1:
            recommendations.append("Increase emerging market allocation")
            recommendations.append("Explore frontier market opportunities")

        return recommendations

    def analyze_cds_implied_default_probability(self, country: str,
                                               market_value: float) -> Dict:
        """
        Analyze sovereign CDS implied default probability

        Args:
            country: Country to analyze
            market_value: Current CDS spread in basis points

        Returns:
            CDS analysis
        """
        # Mock default probability calculation
        spread = market_value / 1000  # Convert basis points to decimal

        # Default probability using simplified model
        default_prob = spread ** 2  # Simplified relationship

        # Calculate recovery rate
        recovery_rate = 1.0 - default_prob * 0.5  # Simplified

        return {
            'country': country,
            'cds_spread': market_value,
            'implied_default_probability': default_prob,
            'recovery_rate': recovery_rate,
            'credit_rating': self._get_credit_rating(default_prob),
            'risk_tier': "HIGH_RISK" if default_prob > 0.1 else "MEDIUM_RISK" if default_prob > 0.05 else "LOW_RISK"
        }

    def _get_credit_rating(self, default_prob: float) -> str:
        """Get credit rating based on default probability"""
        if default_prob > 0.1:
            return "JUNK_BOND"
        elif default_prob > 0.05:
            return "BBB"
        elif default_prob > 0.03:
            return "A"
        else:
            return "AAA"


class MonetaryPolicyTransmissionModel:
    """Monetary Policy Transmission Model"""

    def __init__(self):
        self._transmission_lag = {}

    def model_transmission_lag(self, policy_event: str, initial_impact: float) -> Dict:
        """
        Model monetary policy transmission lag

        Args:
            policy_event: Type of monetary policy event
            initial_impact: Initial market impact

        Returns:
            Transmission lag analysis
        """
        # Different policies have different transmission lags
        transmission_lags = {
            'interest_rate_hike': {'quarter': 3, 'month': 9, 'day': 45},
            'interest_rate_cut': {'quarter': 2, 'month': 6, 'day': 30},
            'quantitative_easing': {'quarter': 6, 'month': 18, 'day': 120},
            'quantitative_tightening': {'quarter': 4, 'month': 12, 'day': 90}
        }

        lag_data = transmission_lags.get(policy_event, {'quarter': 2, 'month': 6, 'day': 30})

        return {
            'policy_event': policy_event,
            'initial_impact': initial_impact,
            'transmission_lag': lag_data,
            'peak_impact': initial_impact * 0.8,  # Peak impact at end of lag
            'duration': lag_data['month'] * 30,
            'transmission_efficiency': initial_impact / lag_data['month']
        }

    def calculate_expectations_effect(self, policy_action: str,
                                     market_expectations: Dict) -> Dict:
        """
        Calculate expectations effect of policy action

        Args:
            policy_action: Monetary policy action
            market_expectations: Current market expectations

        Returns:
            Expectations analysis
        """
        # Calculate surprise component
        policy_parity = market_expectations.get('expected_action', policy_action)
        surprise_component = self._calculate_surprise(parity=policy_parity, actual=policy_action)

        # Calculate expectation effect
        if surprise_component > 0:
            effect = "SURPRISE_POSITIVE"
        else:
            effect = "SURPRISE_NEGATIVE"

        return {
            'policy_action': policy_action,
            'expected_action': policy_parity,
            'surprise_component': surprise_component,
            'expectations_effect': effect,
            'market_reaction': self._predict_market_reaction(effect)
        }

    def _calculate_surprise(self, parity: str, actual: str) -> float:
        """Calculate policy surprise"""
        if parity == actual:
            return 0
        elif parity < actual:
            return abs(actual - parity) / (actual + 1)
        else:
            return abs(actual - parity) / (abs(actual) + 1)

    def _predict_market_reaction(self, effect: str) -> str:
        """Predict market reaction to expectations effect"""
        if effect == "SURPRISE_POSITIVE":
            return "MARKET_POSITIVE_REACTION"
        elif effect == "SURPRISE_NEGATIVE":
            return "MARKET_NEGATIVE_REACTION"
        else:
            return "MARKET_NEUTRAL_REACTION"
