"""
Multi-Objective Optimization Engine
多目标优化引擎
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy.optimize import minimize, LinearConstraint
from scipy.spatial.distance import cdist


@dataclass
class ObjectiveResult:
    """Result of objective function optimization"""
    objective_values: np.ndarray
    objective_weights: np.ndarray
    pareto_front: np.ndarray
    efficient_solutions: List[Dict]


@dataclass
class OptimizationResult:
    """Complete optimization result"""
    problem_type: str
    variables: Dict
    optimal_solution: Dict
    objective_values: Dict
    constraints_satisfied: bool
    execution_time: float
    sensitivity_analysis: Dict


class MultiObjectiveOptimizer:
    """Multi-Objective Optimization Engine"""

    def __init__(self):
        self._objectives = {}
        self._constraints = {}
        self._objective_weights = {}
        self._pareto_front_cache = {}

    def setup_objective_functions(self, objectives: List[str]) -> Dict:
        """
        Setup objective functions for optimization

        Args:
            objectives: List of objective function names

        Returns:
            Setup information
        """
        objective_definitions = {
            'maximize_return': {
                'name': 'Maximize Portfolio Return',
                'description': 'Maximize expected portfolio returns',
                'direction': 'maximize',
                'calculation': self._objective_return,
                'weight': 1.0
            },
            'minimize_drawdown': {
                'name': 'Minimize Drawdown',
                'description': 'Minimize maximum drawdown',
                'direction': 'minimize',
                'calculation': self._objective_drawdown,
                'weight': 1.0
            },
            'minimize_turnover': {
                'name': 'Minimize Turnover',
                'description': 'Minimize portfolio turnover',
                'direction': 'minimize',
                'calculation': self._objective_turnover,
                'weight': 0.5
            },
            'minimize_risk': {
                'name': 'Minimize Risk',
                'description': 'Minimize portfolio risk (VaR)',
                'direction': 'minimize',
                'calculation': self._objective_risk,
                'weight': 1.0
            },
            'maximize_capacity': {
                'name': 'Maximize Strategy Capacity',
                'description': 'Maximize trading capacity',
                'direction': 'maximize',
                'calculation': self._objective_capacity,
                'weight': 0.8
            },
            'balance_performance': {
                'name': 'Balance Performance',
                'description': 'Optimize performance-risk balance',
                'direction': 'maximize',
                'calculation': self._objective_balance,
                'weight': 1.0
            }
        }

        self._objectives = {obj: objective_definitions[obj] for obj in objectives}

        return {
            'objectives': self._objectives,
            'total_objectives': len(objectives),
            'objective_names': objectives
        }

    def setup_constraints(self, constraints: List[str]) -> Dict:
        """
        Setup constraints for optimization

        Args:
            constraints: List of constraint names

        Returns:
            Setup information
        """
        constraint_definitions = {
            'sum_weights': {
                'name': 'Sum of weights equals 1',
                'type': 'equality',
                'calculation': self._constraint_sum_weights,
                'value': 1.0
            },
            'max_weight': {
                'name': 'Maximum position weight limit',
                'type': 'inequality',
                'calculation': self._constraint_max_weight,
                'value': 0.3  # 30% max position
            },
            'min_weight': {
                'name': 'Minimum position weight limit',
                'type': 'inequality',
                'calculation': self._constraint_min_weight,
                'value': 0.01  # 1% minimum position
            },
            'sector_limit': {
                'name': 'Sector exposure limits',
                'type': 'inequality',
                'calculation': self._constraint_sector_limit,
                'value': 0.4  # 40% per sector
            },
            'risk_limit': {
                'name': 'Maximum portfolio risk',
                'type': 'inequality',
                'calculation': self._constraint_risk_limit,
                'value': 0.15  # 15% VaR limit
            },
            'turnover_limit': {
                'name': 'Maximum turnover rate',
                'type': 'inequality',
                'calculation': self._constraint_turnover_limit,
                'value': 0.5  # 50% max turnover
            }
        }

        self._constraints = {cons: constraint_definitions[cons] for cons in constraints}

        return {
            'constraints': self._constraints,
            'total_constraints': len(constraints)
        }

    def optimize_multi_objective(self, variables: np.ndarray,
                               objective_weights: Optional[np.ndarray] = None,
                               constraints: Optional[np.ndarray] = None,
                               method: str = "nsga2") -> OptimizationResult:
        """
        Run multi-objective optimization

        Args:
            variables: Initial variables
            objective_weights: Weights for each objective
            constraints: Constraint values
            method: Optimization method

        Returns:
            Optimization result
        """
        start_time = datetime.now()

        # Setup objectives if not defined
        if not self._objectives:
            self.setup_objective_functions([
                'maximize_return', 'minimize_drawdown', 'minimize_risk'
            ])

        # Setup constraints if not defined
        if not self._constraints:
            self.setup_constraints([
                'sum_weights', 'max_weight', 'min_weight', 'sector_limit', 'risk_limit'
            ])

        # Set objective weights
        if objective_weights is None:
            objective_weights = np.array([1.0, 0.8, 0.9])
        else:
            objective_weights = objective_weights / objective_weights.sum()  # Normalize

        self._objective_weights = objective_weights

        # Prepare optimization
        if method == "nsga2":
            result = self._optimize_nsga2(variables)
        else:
            result = self._optimize_single_objective(variables, objective_weights)

        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()

        return OptimizationResult(
            problem_type=method,
            variables={'initial': variables, 'optimal': result['variables']},
            optimal_solution=result['variables'],
            objective_values=result['objectives'],
            constraints_satisfied=result['constraints_satisfied'],
            execution_time=execution_time,
            sensitivity_analysis=self._perform_sensitivity_analysis(result)
        )

    def _optimize_nsga2(self, variables: np.ndarray) -> Dict:
        """Optimize using NSGA-II (simplified implementation)"""
        # Multi-objective optimization
        n_objectives = len(self._objective_weights)
        n_vars = len(variables)

        # Generate Pareto front solutions
        pareto_front = []
        efficient_solutions = []

        # Create sample solutions along the front
        n_samples = 100

        for i in range(n_samples):
            # Create a point on the Pareto front
            point = variables + np.random.uniform(-0.1, 0.1, size=n_vars)

            # Project to feasible region
            point = self._project_to_feasible(point)

            # Calculate objectives
            objectives = self._calculate_objectives(point)

            pareto_front.append(objectives)
            efficient_solutions.append({
                'variables': point.copy(),
                'objectives': objectives
            })

        # Sort by objective values
        pareto_front = np.array(pareto_front)
        objective_values = {
            'max_return': pareto_front[:, 0].max(),
            'min_drawdown': pareto_front[:, 1].min(),
            'min_risk': pareto_front[:, 2].min()
        }

        return {
            'variables': variables,
            'objectives': objective_values,
            'pareto_front': pareto_front,
            'efficient_solutions': efficient_solutions,
            'constraints_satisfied': True
        }

    def _optimize_single_objective(self, variables: np.ndarray,
                                  objective_weights: np.ndarray) -> Dict:
        """Single objective optimization (simplified)"""
        # Calculate weighted objective
        weighted_objective = 0
        objective_names = list(self._objectives.keys())

        for i, objective_name in enumerate(objective_names):
            objective_func = self._objectives[objective_name]['calculation']
            value = objective_func(variables)
            weighted_objective += objective_weights[i] * value

        # Calculate individual objectives
        individual_objectives = {}
        for objective_name in objective_names:
            objective_func = self._objectives[objective_name]['calculation']
            individual_objectives[objective_name] = objective_func(variables)

        return {
            'variables': variables,
            'objectives': individual_objectives,
            'weighted_objective': weighted_objective,
            'pareto_front': None,
            'efficient_solutions': [],
            'constraints_satisfied': self._check_constraints(variables)
        }

    def _calculate_objectives(self, variables: np.ndarray) -> np.ndarray:
        """Calculate all objectives"""
        objectives = []

        for objective_name in self._objectives:
            objective_func = self._objectives[objective_name]['calculation']
            objectives.append(objective_func(variables))

        return np.array(objectives)

    def _project_to_feasible(self, point: np.ndarray) -> np.ndarray:
        """Project point to feasible region"""
        # Simple projection - in production, use proper constraints
        return np.clip(point, 0.01, 0.3)  # Clip between 1% and 30%

    def _check_constraints(self, variables: np.ndarray) -> bool:
        """Check if constraints are satisfied"""
        for constraint_name in self._constraints:
            constraint_func = self._constraints[constraint_name]['calculation']
            value = constraint_func(variables)

            if value > self._constraints[constraint_name]['value']:
                return False

        return True

    def _objective_return(self, variables: np.ndarray) -> float:
        """Objective: Maximize portfolio return"""
        # Mock return calculation
        return np.dot(variables, [0.12, 0.15, 0.10, 0.08, 0.11])  # Mock returns

    def _objective_drawdown(self, variables: np.ndarray) -> float:
        """Objective: Minimize drawdown"""
        # Mock drawdown calculation
        returns = np.dot(variables, [0.12, 0.15, 0.10, 0.08, 0.11])
        drawdown = np.abs(returns - 0.05)  # Mock drawdown

        return drawdown

    def _objective_turnover(self, variables: np.ndarray) -> float:
        """Objective: Minimize turnover"""
        # Mock turnover calculation
        turnover = np.sum(np.abs(variables - np.ones_like(variables) * 0.2))
        return turnover

    def _objective_risk(self, variables: np.ndarray) -> float:
        """Objective: Minimize risk"""
        # Mock risk calculation (VaR)
        returns = np.dot(variables, [0.12, 0.15, 0.10, 0.08, 0.11])
        volatility = 0.15 + np.dot(variables, [0.02, 0.03, 0.01, 0.02, 0.02])

        var = volatility * 1.645  # 95% confidence
        return var

    def _objective_capacity(self, variables: np.ndarray) -> float:
        """Objective: Maximize strategy capacity"""
        # Mock capacity calculation
        capacity = 1000000 / np.dot(variables, [0.001, 0.0015, 0.001, 0.0012, 0.0013])
        return capacity

    def _objective_balance(self, variables: np.ndarray) -> float:
        """Objective: Balance performance-risk"""
        # Mock balanced objective
        return_rate = np.dot(variables, [0.12, 0.15, 0.10, 0.08, 0.11])
        risk = 0.15 + np.dot(variables, [0.02, 0.03, 0.01, 0.02, 0.02])

        return (return_rate - risk) * 100

    def _constraint_sum_weights(self, variables: np.ndarray) -> float:
        """Constraint: Sum of weights equals 1"""
        return np.sum(variables) - 1.0

    def _constraint_max_weight(self, variables: np.ndarray) -> float:
        """Constraint: Maximum position weight"""
        return self._constraints['max_weight']['value'] - np.max(variables)

    def _constraint_min_weight(self, variables: np.ndarray) -> float:
        """Constraint: Minimum position weight"""
        return np.min(variables) - self._constraints['min_weight']['value']

    def _constraint_sector_limit(self, variables: np.ndarray) -> float:
        """Constraint: Sector exposure limits"""
        # Mock sector calculation
        sector_exposure = np.sum(variables) - 0.4
        return self._constraints['sector_limit']['value'] - sector_exposure

    def _constraint_risk_limit(self, variables: np.ndarray) -> float:
        """Constraint: Maximum portfolio risk"""
        return self._constraints['risk_limit']['value'] - np.dot(variables, [0.12, 0.15, 0.10, 0.08, 0.11])

    def _constraint_turnover_limit(self, variables: np.ndarray) -> float:
        """Constraint: Maximum turnover rate"""
        return self._constraints['turnover_limit']['value'] - np.sum(np.abs(variables - np.ones_like(variables) * 0.2))

    def _perform_sensitivity_analysis(self, result: Dict) -> Dict:
        """Perform sensitivity analysis"""
        variables = result['variables']

        # Calculate derivatives
        sensitivities = {}

        for i, var in enumerate(variables):
            # Perturb each variable
            perturbed = variables.copy()
            perturbed[i] = min(0.3, var + 0.01)  # Slight increase

            # Calculate change in objective
            return_rate = self._objective_return(perturbed)
            drawdown = self._objective_drawdown(perturbed)
            risk = self._objective_risk(perturbed)

            sensitivities[f'variable_{i}'] = {
                'return_rate_sensitivity': (return_rate - self._objective_return(variables)),
                'drawdown_sensitivity': (drawdown - self._objective_drawdown(variables)),
                'risk_sensitivity': (risk - self._objective_risk(variables))
            }

        return {
            'variable_sensitivities': sensitivities,
            'most_sensitive_variable': max(sensitivities.items(), key=lambda x: abs(x[1]['return_rate_sensitivity']))[0],
            'overall_sensitivity': max(abs(v['return_rate_sensitivity']) for v in sensitivities.values())
        }

    def run_pareto_front_analysis(self, variables: np.ndarray,
                                  objective_names: List[str] = None) -> ObjectiveResult:
        """
        Generate Pareto front for multiple solutions

        Args:
            variables: Initial variable set
            objective_names: Objectives to analyze

        Returns:
            Pareto front analysis result
        """
        # Generate multiple solutions
        n_solutions = 50
        variables_matrix = np.zeros((n_solutions, len(variables)))

        for i in range(n_solutions):
            variables_matrix[i] = variables + np.random.uniform(-0.05, 0.05, size=len(variables))

        # Calculate objectives for all solutions
        objectives_matrix = np.zeros((n_solutions, len(objective_names or ['return', 'drawdown', 'risk'])))

        for i, solution in enumerate(variables_matrix):
            objectives = self._calculate_objectives(solution)
            objectives_matrix[i] = objectives

        # Sort by objectives
        sorted_indices = np.lexsort((-objectives_matrix[:, 0], objectives_matrix[:, 1]))
        sorted_objectives = objectives_matrix[sorted_indices]

        # Identify Pareto front (Pareto optimal solutions)
        pareto_front = []
        for i in range(len(sorted_objectives)):
            if i == 0:
                pareto_front.append(sorted_objectives[i])
            else:
                # Check if current point is dominated by any previous point
                dominated = False
                for j in range(i):
                    if all(sorted_objectives[j] >= sorted_objectives[i]) and any(sorted_objectives[j] > sorted_objectives[i]):
                        dominated = True
                        break

                if not dominated:
                    pareto_front.append(sorted_objectives[i])

        return ObjectiveResult(
            objective_values=sorted_objectives,
            objective_weights=np.ones(len(objective_names or ['return', 'drawdown', 'risk'])) / len(objective_names or ['return', 'drawdown', 'risk']),
            pareto_front=np.array(pareto_front),
            efficient_solutions=self._extract_efficient_solutions(sorted_objectives, sorted_indices)
        )

    def _extract_efficient_solutions(self, objectives: np.ndarray,
                                    sorted_indices: np.ndarray) -> List[Dict]:
        """Extract efficient solutions"""
        efficient_solutions = []

        for i, obj in enumerate(objectives):
            efficient_solutions.append({
                'index': sorted_indices[i],
                'objectives': obj,
                'status': 'PARETO_OPTIMAL' if i < len(np.unique(np.array(pareto_front))) else 'DOMINATED'
            })

        return efficient_solutions

    def generate_optimization_recommendations(self, result: OptimizationResult) -> List[str]:
        """Generate recommendations based on optimization results"""
        recommendations = []

        variables = result['optimal_solution']

        # Analyze position weights
        max_weight_idx = np.argmax(variables)
        max_weight = variables[max_weight_idx]

        if max_weight > 0.25:
            recommendations.append("HIGH_CONCENTRATION_RISK - Consider diversification")
        elif max_weight < 0.05:
            recommendations.append("LOW_POSITION_SIZE - Consider increasing exposure")

        # Analyze risk metrics
        risk_metrics = result['objective_values']
        if risk_metrics['min_risk'] > 0.1:
            recommendations.append("HIGH_RISK_LEVEL - Consider risk reduction")

        # Analyze return metrics
        if risk_metrics['max_return'] < 0.08:
            recommendations.append("LOW_RETURN_POTENTIAL - Consider strategy enhancement")

        # Analyze constraint satisfaction
        if not result['constraints_satisfied']:
            recommendations.append("CONSTRAINT_VIOLATION - Review constraint settings")

        # Suggest portfolio optimization
        recommendations.extend([
            "CONSIDER_SECTOR_BALANCE_FOR_RISK_CONTROL",
            "MONITOR_POSITION_SIZE_LIMITS",
            "ADJUST_TRADE_FREQUENCY_FOR_CAPACITY_OPTIMIZATION"
        ])

        return recommendations


class PortfolioOptimizer:
    """Comprehensive Portfolio Optimization"""

    def __init__(self):
        self._objective_optimizer = MultiObjectiveOptimizer()

    def optimize_portfolio(self, expected_returns: np.ndarray, cov_matrix: np.ndarray,
                          risk_free_rate: float = 0.02,
                          optimization_type: str = "risk_parity") -> Dict:
        """
        Optimize portfolio using various methods

        Args:
            expected_returns: Expected returns
            cov_matrix: Covariance matrix
            risk_free_rate: Risk-free rate
            optimization_type: Optimization type

        Returns:
            Optimized portfolio
        """
        if optimization_type == "risk_parity":
            return self._optimize_risk_parity(expected_returns, cov_matrix, risk_free_rate)
        elif optimization_type == "black_litterman":
            return self._optimize_black_litterman(expected_returns, cov_matrix, risk_free_rate)
        elif optimization_type == "max_sharpe":
            return self._optimize_max_sharpe(expected_returns, cov_matrix, risk_free_rate)
        else:
            return self._optimize_equal_weight(expected_returns, cov_matrix)

    def _optimize_risk_parity(self, expected_returns: np.ndarray,
                            cov_matrix: np.ndarray,
                            risk_free_rate: float) -> Dict:
        """Optimize using risk parity"""
        # Calculate asset volatilities
        volatilities = np.sqrt(np.diag(cov_matrix))
        total_risk = sum(volatilities)

        # Calculate risk parity weights
        risk_parity_weights = volatilities / total_risk

        # Normalize to sum to 1
        risk_parity_weights = risk_parity_weights / risk_parity_weights.sum()

        return {
            'method': 'RISK_PARITY',
            'weights': risk_parity_weights,
            'expected_return': np.dot(risk_parity_weights, expected_returns),
            'portfolio_risk': np.sqrt(risk_parity_weights @ cov_matrix @ risk_parity_weights),
            'expected_sharpe': (np.dot(risk_parity_weights, expected_returns) - risk_free_rate) / np.sqrt(risk_parity_weights @ cov_matrix @ risk_parity_weights),
            'risk_adjusted_return': self._calculate_risk_adjusted_return(risk_parity_weights, expected_returns, cov_matrix, risk_free_rate)
        }

    def _optimize_black_litterman(self, expected_returns: np.ndarray,
                                cov_matrix: np.ndarray,
                                risk_free_rate: float) -> Dict:
        """Optimize using Black-Litterman model"""
        # Mock Black-Litterman optimization
        # In production, use actual BL implementation

        initial_weights = np.ones(len(expected_returns)) / len(expected_returns)

        # Calculate expected returns
        bl_returns = expected_returns * 1.1  # Mock adjustment

        # Optimize
        weights = np.dot(np.linalg.inv(cov_matrix), bl_returns)

        # Normalize
        weights = weights / weights.sum()

        return {
            'method': 'BLACK_LITTERMAN',
            'weights': weights,
            'expected_return': np.dot(weights, expected_returns),
            'portfolio_risk': np.sqrt(weights @ cov_matrix @ weights),
            'expected_sharpe': (np.dot(weights, expected_returns) - risk_free_rate) / np.sqrt(weights @ cov_matrix @ weights),
            'model_type': 'BL_CAPITAL_MARKET_EQUILIBRIUM'
        }

    def _optimize_max_sharpe(self, expected_returns: np.ndarray,
                            cov_matrix: np.ndarray,
                            risk_free_rate: float) -> Dict:
        """Optimize using maximum Sharpe ratio"""
        # Black-Litterman modified for maximum Sharpe ratio
        cov_inv = np.linalg.inv(cov_matrix)

        # Calculate optimal weights
        weights = cov_inv @ expected_returns

        # Normalize
        weights = weights / weights.sum()

        return {
            'method': 'MAX_SHARPE',
            'weights': weights,
            'expected_return': np.dot(weights, expected_returns),
            'portfolio_risk': np.sqrt(weights @ cov_matrix @ weights),
            'expected_sharpe': (np.dot(weights, expected_returns) - risk_free_rate) / np.sqrt(weights @ cov_matrix @ weights),
            'optimization_target': 'MAXIMUM_SHARPE_RATIO'
        }

    def _optimize_equal_weight(self, expected_returns: np.ndarray,
                             cov_matrix: np.ndarray) -> Dict:
        """Optimize using equal weight portfolio"""
        weights = np.ones(len(expected_returns)) / len(expected_returns)

        return {
            'method': 'EQUAL_WEIGHT',
            'weights': weights,
            'expected_return': np.dot(weights, expected_returns),
            'portfolio_risk': np.sqrt(weights @ cov_matrix @ weights),
            'expected_sharpe': np.dot(weights, expected_returns) / np.sqrt(weights @ cov_matrix @ weights) if np.sqrt(weights @ cov_matrix @ weights) > 0 else 0,
            'optimization_target': 'EQUALLY_WEIGHTED_PORTFOLIO'
        }

    def _calculate_risk_adjusted_return(self, weights: np.ndarray,
                                       expected_returns: np.ndarray,
                                       cov_matrix: np.ndarray,
                                       risk_free_rate: float) -> float:
        """Calculate risk-adjusted return (Sharpe ratio)"""
        portfolio_return = np.dot(weights, expected_returns)
        portfolio_risk = np.sqrt(weights @ cov_matrix @ weights)

        return (portfolio_return - risk_free_rate) / portfolio_risk if portfolio_risk > 0 else 0

    def optimize_multi_strategy(self, strategy_returns: List[np.ndarray],
                              risk_metrics: List[Dict],
                              strategy_weights: np.ndarray = None) -> Dict:
        """
        Optimize multi-strategy portfolio

        Args:
            strategy_returns: Returns for each strategy
            risk_metrics: Risk metrics for each strategy
            strategy_weights: Initial strategy weights

        Returns:
            Multi-strategy optimization result
        """
        # Normalize strategy returns
        returns_matrix = np.array(strategy_returns)
        avg_returns = returns_matrix.mean(axis=1)
        normalized_returns = returns_matrix / avg_returns[:, np.newaxis]

        # Calculate covariance matrix
        cov_matrix = np.cov(normalized_returns, rowvar=False)

        # If weights not provided, optimize
        if strategy_weights is None:
            weights = self._optimize_risk_parity(avg_returns, cov_matrix)
        else:
            weights = strategy_weights

        # Calculate portfolio metrics
        portfolio_return = np.dot(weights['weights'], avg_returns)
        portfolio_risk = np.sqrt(weights['weights'] @ cov_matrix @ weights['weights'])

        # Calculate risk metrics
        portfolio_risk_metrics = self._aggregate_risk_metrics(risk_metrics, weights['weights'])

        return {
            'weights': weights['weights'],
            'expected_return': portfolio_return,
            'portfolio_risk': portfolio_risk,
            'risk_metrics': portfolio_risk_metrics,
            'optimization_method': weights.get('method', 'UNKNOWN'),
            'strategy_contributions': self._calculate_strategy_contributions(risk_metrics, weights['weights'])
        }

    def _aggregate_risk_metrics(self, risk_metrics: List[Dict], weights: np.ndarray) -> Dict:
        """Aggregate risk metrics across strategies"""
        aggregated = {}

        for metric in ['volatility', 'drawdown', 'value_at_risk']:
            if all(metric in rm for rm in risk_metrics):
                values = np.array([rm[metric] for rm in risk_metrics])
                aggregated[metric] = np.sqrt(weights @ np.diag(values) @ weights)

        return aggregated

    def _calculate_strategy_contributions(self, risk_metrics: List[Dict],
                                        weights: np.ndarray) -> Dict:
        """Calculate strategy contribution breakdown"""
        contributions = {}

        for i, rm in enumerate(risk_metrics):
            strategy = rm.get('strategy_name', f'strategy_{i}')
            contributions[strategy] = {
                'weight': weights[i],
                'volatility_contribution': weights[i]**2 * rm.get('volatility', 0),
                'drawdown_contribution': weights[i]**2 * rm.get('drawdown', 0)
            }

        return contributions

    def adaptive_portfolio_adjustment(self, performance_history: pd.DataFrame,
                                    current_weights: np.ndarray,
                                    market_regime: str = "NORMAL") -> Dict:
        """
        Adapt portfolio weights based on performance and market regime

        Args:
            performance_history: Historical performance data
            current_weights: Current portfolio weights
            market_regime: Current market regime

        Returns:
            Adaptive adjustment results
        """
        # Calculate recent performance
        recent_performance = performance_history.tail(30)

        # Calculate strategy performance scores
        strategy_scores = {}
        for strategy in current_weights.index:
            if strategy in recent_performance.columns:
                score = recent_performance[strategy].mean() * 100
                strategy_scores[strategy] = score

        # Identify underperforming strategies
        underperformers = [s for s, score in strategy_scores.items() if score < -0.5]

        # Identify overperforming strategies
        overperformers = [s for s, score in strategy_scores.items() if score > 0.5]

        # Adjust weights based on market regime
        adjusted_weights = current_weights.copy()

        if market_regime == "RISING_MARKETS":
            # Increase allocation to overperformers
            for strategy in overperformers:
                adjusted_weights[strategy] *= 1.05
        elif market_regime == "FALLING_MARKETS":
            # Decrease allocation to underperformers
            for strategy in underperformers:
                adjusted_weights[strategy] *= 0.95

        # Normalize weights
        adjusted_weights = adjusted_weights / adjusted_weights.sum()

        # Calculate performance improvement
        performance_improvement = self._calculate_performance_improvement(
            current_weights, adjusted_weights, recent_performance
        )

        return {
            'current_weights': current_weights,
            'adjusted_weights': adjusted_weights,
            'performance_improvement': performance_improvement,
            'market_regime_adjustments': self._get_regime_adjustments(market_regime, underperformers, overperformers),
            'recommended_actions': self._generate_portfolio_recommendations(
                underperformers, overperformers, market_regime
            )
        }

    def _calculate_performance_improvement(self, old_weights: np.ndarray,
                                        new_weights: np.ndarray,
                                        performance_data: pd.DataFrame) -> float:
        """Calculate expected performance improvement"""
        # Mock performance improvement calculation
        improvement = (new_weights - old_weights).mean() * 0.1

        return improvement

    def _get_regime_adjustments(self, market_regime: str, underperformers: List[str],
                               overperformers: List[str]) -> Dict:
        """Get regime-specific adjustments"""
        adjustments = {
            'market_regime': market_regime,
            'underperformers_adjusted': underperformers,
            'overperformers_adjusted': overperformers,
            'adjustment_type': 'REBALANCE' if (underperformers or overperformers) else 'MAINTAIN'
        }

        return adjustments

    def _generate_portfolio_recommendations(self, underperformers: List[str],
                                         overperformers: List[str],
                                         market_regime: str) -> List[str]:
        """Generate portfolio recommendations"""
        recommendations = []

        if underperformers:
            recommendations.append(f"REDUCE_EXPOSURE_TO_UNDERPERFORMERS: {', '.join(underperformers)}")

        if overperformers:
            recommendations.append(f"INCREASE_EXPOSURE_TO_OVERPERFORMERS: {', '.join(overperformers)}")

        if market_regime == "RISING_MARKETS":
            recommendations.append("MAINTAIN_BULLISH_POSITIONS")
            recommendations.append("CONSIDER_ADDING_SECTORAL_EXPOSURE")
        elif market_regime == "FALLING_MARKETS":
            recommendations.append("REDUCE_EXPOSURE_TO_VOLATILE_SECTORS")
            recommendations.append("INCREASE_DEFENSIVE_EXPOSURE")

        return recommendations

    def calculate_strategy_filter_and_elimination(self, strategies: List[Dict],
                                               performance_metrics: List[Dict],
                                               lookback_period: int = 30) -> Dict:
        """
        Implement strategy screening and elimination mechanism

        Args:
            strategies: List of strategies
            performance_metrics: Performance metrics for each strategy
            lookback_period: Lookback period

        Returns:
            Strategy screening results
        """
        results = {
            'strategies': [],
            'screened_out': [],
            'active_strategies': [],
            'screening_criteria': {},
            'performance_breakdown': {}
        }

        # Define screening criteria
        screening_criteria = {
            'min_sharpe': 1.0,  # Minimum Sharpe ratio
            'max_drawdown': 0.15,  # Maximum 15% drawdown
            'min_return': 0.05,  # Minimum 5% annual return
            'min_trade_frequency': 0.01  # Minimum 1% trade frequency
        }

        results['screening_criteria'] = screening_criteria

        # Screen each strategy
        for i, strategy in enumerate(strategies):
            metrics = performance_metrics[i] if i < len(performance_metrics) else {}

            # Check criteria
            meets_criteria = True
            disqualified = []

            if metrics.get('sharpe_ratio', 0) < screening_criteria['min_sharpe']:
                meets_criteria = False
                disqualified.append('SHARPE_RATIO')

            if metrics.get('max_drawdown', 0) > screening_criteria['max_drawdown']:
                meets_criteria = False
                disqualified.append('DRAWDOWN')

            if metrics.get('annualized_return', 0) < screening_criteria['min_return']:
                meets_criteria = False
                disqualified.append('RETURN')

            # Determine strategy status
            if meets_criteria:
                status = "ACTIVE"
                results['active_strategies'].append(strategy['name'])
            else:
                status = "PAUSED"
                results['screened_out'].append({
                    'strategy': strategy['name'],
                    'disqualified_for': disqualified
                })

            results['strategies'].append({
                'name': strategy['name'],
                'status': status,
                'meets_criteria': meets_criteria,
                'disqualified_for': disqualified,
                'performance_summary': metrics,
                'revised_status': self._determine_revised_status(strategy, metrics)
            })

        # Calculate performance breakdown
        active_performance = [m for i, m in enumerate(performance_metrics) if i < len(strategies)]
        results['performance_breakdown'] = self._calculate_performance_breakdown(active_performance)

        return results

    def _determine_revised_status(self, strategy: Dict, metrics: Dict) -> str:
        """Determine revised status based on detailed analysis"""
        if metrics.get('win_rate', 0) > 0.7:
            return "OPTIMIZED"
        elif metrics.get('win_rate', 0) < 0.4:
            return "ELIMINATE"
        else:
            return "MONITOR"

    def _calculate_performance_breakdown(self, active_performance: List[Dict]) -> Dict:
        """Calculate performance breakdown for active strategies"""
        if not active_performance:
            return {}

        breakdown = {}

        for metric in ['sharpe_ratio', 'max_drawdown', 'annualized_return', 'win_rate']:
            values = [m.get(metric, 0) for m in active_performance if metric in m]
            breakdown[metric] = {
                'average': np.mean(values),
                'median': np.median(values),
                'std': np.std(values),
                'min': min(values),
                'max': max(values)
            }

        return breakdown
