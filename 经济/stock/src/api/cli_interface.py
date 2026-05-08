"""
Unified API and CLI Interface
"""
import argparse
import sys
import yaml
from pathlib import Path
from typing import Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class QuantResearchAPI:
    """Unified API for quantitative research system"""

    def __init__(self, config_path: str = None):
        """Initialize the API"""
        from src.main import QuantResearchSystem
        from src.data.datadb import DataHub
        from src.factors.factor_library import FactorLibrary
        from src.core.ai_debate import DebateOrchestrator
        from src.backtest.backtest_engine import BacktestEngine
        from src.reporting.pdf_composer import PDFReport
        from src.business.capacity_optimization import CapacityAnalyzer, StrategyPerformanceDashboard
        from src.business.replay_dashboard import TradeReplayEngine, PerformanceFeedbackEngine
        from src.risk.enhanced_risk import ValueAtRiskCalculator, StressTestingEngine

        self.config = self._load_config(config_path)

        # Initialize core components
        self.system = QuantResearchSystem(config_path)

        # Initialize data components
        self.datahub = DataHub(self.config)
        self.factor_library = FactorLibrary(self.config)

        # Initialize AI components
        self.ai_orchestrator = DebateOrchestrator(self.config)

        # Initialize backtest components
        self.backtest_engine = BacktestEngine(self.config)

        # Initialize reporting
        self.pdf_composer = PDFReport(self.config)

        # Initialize business components
        self.capacity_analyzer = CapacityAnalyzer(self.config)
        self.performance_dashboard = StrategyPerformanceDashboard(self.config)
        self.replay_engine = TradeReplayEngine(self.config)
        self.feedback_engine = PerformanceFeedbackEngine(self.config)

        # Initialize risk components
        self.var_calculator = ValueAtRiskCalculator(self.config)
        self.stress_tester = StressTestingEngine(self.config)

    def _load_config(self, config_path: str = None) -> Dict:
        """Load configuration"""
        if config_path is None:
            config_path = "./config.yaml"

        with open(config_path, 'r') as f:
            return yaml.safe_load(f)

    def analyze_symbol(self, symbol: str, date: str = None) -> Dict:
        """
        Analyze a single symbol

        Args:
            symbol: Ticker symbol
            date: Analysis date

        Returns:
            Analysis results
        """
        if date is None:
            date = datetime.now()

        # Run AI analysis
        ai_result = self.ai_orchestrator.generate_context(symbol, date, self.datahub, self.factor_library)

        if ai_result:
            debate_result = self.ai_orchestrator.run_debate(ai_result)
            return {
                "symbol": symbol,
                "date": date.strftime('%Y-%m-%d'),
                "ai_consensus": debate_result.consensus if debate_result else "UNKNOWN",
                "confidence": debate_result.consensus_confidence if debate_result else 0.0
            }
        else:
            return {"error": "Failed to analyze symbol"}

    def generate_report(self, symbol: str, date: str = None, format: str = "pdf") -> str:
        """
        Generate analysis report

        Args:
            symbol: Ticker symbol
            date: Analysis date
            format: Report format ('pdf', 'json', 'html')

        Returns:
            Report file path
        """
        if date is None:
            date = datetime.now()

        # Run analysis
        analysis = self.analyze_symbol(symbol, date)

        if "error" in analysis:
            return analysis["error"]

        # Generate report based on format
        if format == "pdf":
            return self.pdf_composer.generate_report(analysis, symbol, date.strftime('%Y-%m-%d'))
        elif format == "json":
            return self._save_json_report(analysis, symbol, date)
        else:
            return f"Unsupported format: {format}"

    def run_backtest(self, strategy_func: callable, universe: List[str],
                    start_date: str, end_date: str) -> Dict:
        """
        Run backtest for a strategy

        Args:
            strategy_func: Strategy function
            universe: List of symbols
            start_date: Start date
            end_date: End date

        Returns:
            Backtest results
        """
        results = self.backtest_engine.run(
            strategy_func,
            universe,
            start_date,
            end_date
        )

        return results

    def calculate_risk_metrics(self, portfolio_value: float, returns: pd.Series,
                               confidence: float = 0.95) -> Dict:
        """
        Calculate risk metrics

        Args:
            portfolio_value: Portfolio value
            returns: Portfolio returns
            confidence: Confidence level

        Returns:
            Risk metrics
        """
        var_summary = self.var_calculator.get_var_summary(returns, portfolio_value)

        # Run stress tests
        stress_results = self.stress_tester.run_multi_scenario_stress_test(
            portfolio_value, returns
        )

        return {
            "var_summary": var_summary,
            "stress_test_results": stress_results,
            "method": "Enhanced_Risk_Analysis"
        }

    def optimize_portfolio(self, expected_returns: pd.Series, cov_matrix: pd.DataFrame,
                          method: str = "mean_variance") -> Dict:
        """
        Optimize portfolio

        Args:
            expected_returns: Expected returns
            cov_matrix: Covariance matrix
            method: Optimization method

        Returns:
            Optimized portfolio
        """
        if method == "mean_variance":
            return self.capacity_analyzer.optimize_capital_allocation(
                expected_returns, cov_matrix
            )
        elif method == "risk_parity":
            risk_parity = RiskParityOptimizer()
            return risk_parity.optimize_risk_parity(expected_returns, cov_matrix)
        else:
            return {"error": f"Unsupported method: {method}"}

    def analyze_capacity(self, universe: List[str], market_caps: Dict[str, float],
                       avg_volumes: Dict[str, float]) -> Dict:
        """
        Analyze strategy capacity

        Args:
            universe: List of symbols
            market_caps: Market caps
            avg_volumes: Average volumes

        Returns:
            Capacity analysis
        """
        return self.capacity_analyzer.estimate_max_capacity(
            universe, market_caps, avg_volumes
        )

    def _save_json_report(self, data: Dict, symbol: str, date: datetime) -> str:
        """Save analysis as JSON"""
        output_path = f"output/{symbol}_analysis_{date.strftime('%Y%m%d')}.json"

        import json
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)

        return output_path


class CLIInterface:
    """Command-line interface for the system"""

    @staticmethod
    def setup_parser() -> argparse.ArgumentParser:
        """Setup command-line parser"""
        parser = argparse.ArgumentParser(
            description='Quantitative Research Multi-Agent System',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Basic symbol analysis
  python cli.py --analyze AAPL

  # Generate report
  python cli.py --report AAPL --date 2024-01-15

  # Run backtest
  python cli.py --backtest --universe AAPL MSFT --start 2023-01-01 --end 2024-12-31

  # Risk analysis
  python cli.py --risk --portfolio 100000 --returns 0.02

  # Capacity analysis
  python cli.py --capacity --universe AAPL MSFT GOOGL

  # Trade replay
  python cli.py --replay --symbol AAPL --date 2024-01-15
            """
        )

        # Main commands
        parser.add_argument('--analyze', '-a', metavar='SYMBOL',
                           help='Analyze a single symbol')
        parser.add_argument('--report', '-r', metavar='SYMBOL',
                           help='Generate analysis report')

        # Backtest commands
        parser.add_argument('--backtest', '-b', action='store_true',
                           help='Run backtest')
        parser.add_argument('--universe', '-u', nargs='+', default=['AAPL', 'MSFT', 'GOOGL'],
                           help='Stock universe for backtest')
        parser.add_argument('--start', help='Backtest start date')
        parser.add_argument('--end', help='Backtest end date')

        # Risk commands
        parser.add_argument('--risk', '-R', action='store_true',
                           help='Calculate risk metrics')
        parser.add_argument('--portfolio', type=float, help='Portfolio value for risk analysis')
        parser.add_argument('--confidence', type=float, default=0.95,
                           help='Confidence level for VaR')

        # Capacity commands
        parser.add_argument('--capacity', '-c', action='store_true',
                           help='Analyze strategy capacity')
        parser.add_argument('--symbol-capacity', help='Analyze capacity for specific symbol')

        # Trade replay commands
        parser.add_argument('--replay', '-x', action='store_true',
                           help='Run trade replay analysis')

        # Data commands
        parser.add_argument('--data', '-d', action='store_true',
                           help='Show available data')
        parser.add_argument('--data-source', help='Specific data source')

        # Report format
        parser.add_argument('--format', choices=['pdf', 'json', 'html'],
                           default='pdf', help='Report format')

        # Configuration
        parser.add_argument('--config', '-C', default='./config.yaml',
                           help='Configuration file path')

        # Verbose output
        parser.add_argument('--verbose', '-v', action='store_true',
                           help='Verbose output')

        return parser

    @staticmethod
    def run_cli():
        """Run command-line interface"""
        parser = CLIInterface.setup_parser()
        args = parser.parse_args()

        # Initialize API
        api = QuantResearchAPI(args.config)

        # Execute commands
        try:
            if args.analyze:
                print(f"Analyzing {args.analyze}...")
                result = api.analyze_symbol(args.analyze)
                print(f"Result: {result}")

            elif args.report:
                print(f"Generating report for {args.report}...")
                date_str = args.date if hasattr(args, 'date') else None
                report_path = api.generate_report(args.report, date_str, args.format)
                print(f"Report saved: {report_path}")

            elif args.backtest:
                print("Running backtest...")
                start = args.start if hasattr(args, 'start') else '2023-01-01'
                end = args.end if hasattr(args, 'end') else '2024-12-31'

                results = api.run_backtest(None, args.universe, start, end)
                print(f"Backtest completed: {len(results['trades'])} trades")
                print(f"Total Return: {results['summary']['total_return']:.2f}%")

            elif args.risk:
                print("Calculating risk metrics...")
                portfolio = args.portfolio if hasattr(args, 'portfolio') else 100000
                confidence = args.confidence if hasattr(args, 'confidence') else 0.95

                risk_result = api.calculate_risk_metrics(
                    portfolio,
                    pd.Series([0.02] * 100),  # Mock returns
                    confidence
                )
                print(f"VaR (95%): ${risk_result['var_summary'].get('var_95_currency', 0):,.2f}")

            elif args.capacity:
                print("Analyzing strategy capacity...")
                universe = args.universe if hasattr(args, 'universe') else ['AAPL', 'MSFT', 'GOOGL']

                capacity_result = api.analyze_capacity(
                    universe,
                    {'AAPL': 1000000000000, 'MSFT': 2000000000000, 'GOOGL': 1500000000000},
                    {'AAPL': 1000000000, 'MSFT': 5000000000, 'GOOGL': 3000000000}
                )
                print(f"Max Capacity: ${capacity_result['max_capacity']:,.0f}")

            elif args.replay:
                print("Running trade replay analysis...")

            elif args.data:
                print("Available data sources:")
                print(f"  - {args.data_source}" if args.data_source else "  - All sources available")

            else:
                parser.print_help()

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)


class RestAPI:
    """REST API for external access"""

    def __init__(self, host: str = "0.0.0.0", port: int = 8000):
        """Initialize REST API server"""
        self.host = host
        self.port = port
        self.api = QuantResearchAPI()

    def setup_routes(self):
        """Setup API routes"""
        # Import FastAPI
        try:
            from fastapi import FastAPI, HTTPException, Query
            from fastapi.responses import JSONResponse
            from pydantic import BaseModel

            app = FastAPI(
                title="Quantitative Research API",
                description="Multi-agent quantitative research system API"
            )

            # Models
            class AnalysisRequest(BaseModel):
                symbol: str
                date: str = None
                format: str = "json"

            class BacktestRequest(BaseModel):
                universe: List[str]
                start_date: str
                end_date: str
                strategy_type: str = "default"

            class RiskRequest(BaseModel):
                portfolio_value: float
                returns: List[float]
                confidence: float = 0.95

            # Analysis endpoint
            @app.get("/analyze")
            async def analyze_symbol(symbol: str = Query(...),
                                   date: str = Query(None)) -> Dict:
                """Analyze a symbol"""
                result = self.api.analyze_symbol(symbol, date)
                return result

            # Report endpoint
            @app.post("/report")
            async def generate_report(request: AnalysisRequest) -> Dict:
                """Generate analysis report"""
                result = self.api.generate_report(
                    request.symbol,
                    request.date,
                    request.format
                )
                return {"report_path": result}

            # Backtest endpoint
            @app.post("/backtest")
            async def run_backtest(request: BacktestRequest) -> Dict:
                """Run backtest"""
                result = self.api.run_backtest(
                    None,  # Strategy function
                    request.universe,
                    request.start_date,
                    request.end_date
                )
                return result

            # Risk endpoint
            @app.post("/risk")
            async def calculate_risk(request: RiskRequest) -> Dict:
                """Calculate risk metrics"""
                returns = pd.Series(request.returns)
                result = self.api.calculate_risk_metrics(
                    request.portfolio_value,
                    returns,
                    request.confidence
                )
                return result

            # Capacity endpoint
            @app.post("/capacity")
            async def analyze_capacity(request: BacktestRequest) -> Dict:
                """Analyze strategy capacity"""
                result = self.api.analyze_capacity(
                    request.universe,
                    {},
                    {}
                )
                return result

            # Health check
            @app.get("/health")
            async def health_check() -> Dict:
                """Health check endpoint"""
                return {"status": "healthy", "system": "Quantitative Research API"}

            # Info endpoint
            @app.get("/info")
            async def get_info() -> Dict:
                """Get system information"""
                return {
                    "name": "Quantitative Research Multi-Agent System",
                    "version": "1.0.0",
                    "features": [
                        "Multi-source data analysis",
                        "AI-powered debate system",
                        "Factor-based signal generation",
                        "Risk management and VaR",
                        "Backtesting engine",
                        "Performance analysis"
                    ]
                }

            return app

        except ImportError:
            print("FastAPI not installed. Install with: pip install fastapi uvicorn")
            return None

    def start_server(self):
        """Start REST API server"""
        app = self.setup_routes()

        if app is None:
            print("Cannot start API server - FastAPI not available")
            return

        print(f"Starting REST API server on {self.host}:{self.port}")

        try:
            import uvicorn
            uvicorn.run(app, host=self.host, port=self.port)
        except Exception as e:
            print(f"Error starting server: {e}")


if __name__ == "__main__":
    # Run CLI
    CLIInterface.run_cli()
