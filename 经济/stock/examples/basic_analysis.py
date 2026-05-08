"""
Example: Basic Analysis Script
演示基本分析功能
"""
from datetime import datetime
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import QuantResearchSystem


def basic_analysis():
    """Run basic analysis on a symbol"""
    symbol = "AAPL"
    date = datetime.now()

    system = QuantResearchSystem()

    print(f"Running analysis for {symbol}...")
    print(f"Date: {date.strftime('%Y-%m-%d')}")

    # Run AI analysis
    ai_result = system.run_ai_analysis(symbol, date)

    if "error" in ai_result:
        print(f"Error: {ai_result['error']}")
        return

    # Print results
    print("\n" + "="*50)
    print(f"Symbol: {ai_result['symbol']}")
    print(f"Analysis Date: {ai_result['analysis_date']}")
    print("="*50)
    print(f"\nAI Consensus: {ai_result['final_recommendation']}")
    print(f"Confidence: {ai_result['final_confidence']:.0%}")
    print(f"Number of Debate Agents: {ai_result['debate_rounds']}")

    print("\nAgent Opinions:")
    for agent in ai_result['ai_agents']:
        print(f"\n  {agent['name']}:")
        print(f"    Position: {agent['position']}")
        print(f"    Confidence: {agent['confidence']:.0%}")
        print(f"    Reasoning: {agent['reasoning']}")

    # Generate report
    report_path = system.generate_report(
        ai_result,
        symbol,
        ai_result['analysis_date']
    )

    print(f"\nReport generated: {report_path}")


def batch_analysis():
    """Analyze multiple symbols"""
    symbols = ["AAPL", "MSFT", "GOOGL"]
    date = datetime.now()

    system = QuantResearchSystem()

    print(f"Running batch analysis for {len(symbols)} symbols...")

    results = []
    for symbol in symbols:
        print(f"\n[{symbol}] Analyzing...")
        ai_result = system.run_ai_analysis(symbol, date)

        if "error" in ai_result:
            print(f"  Error: {ai_result['error']}")
            continue

        # Save report
        report_path = system.generate_report(
            ai_result,
            symbol,
            ai_result['analysis_date']
        )

        results.append({
            'symbol': symbol,
            'recommendation': ai_result['final_recommendation'],
            'confidence': ai_result['final_confidence'],
            'report': report_path
        })

    # Print summary
    print("\n" + "="*50)
    print("Batch Analysis Summary:")
    print("="*50)
    for result in results:
        print(f"{result['symbol']:6s}: {result['recommendation']:6s} "
              f"(confidence: {result['confidence']:.0%})")

    print(f"\nReports saved to: {system.config['system']['output_dir']}")


def analyze_with_date():
    """Analyze with specific date"""
    symbol = "TSLA"
    date = datetime(2024, 1, 15)

    system = QuantResearchSystem()

    print(f"Running analysis for {symbol} on {date.strftime('%Y-%m-%d')}...")

    ai_result = system.run_ai_analysis(symbol, date)

    if "error" in ai_result:
        print(f"Error: {ai_result['error']}")
        return

    # Print detailed results
    print(f"\nSymbol: {ai_result['symbol']}")
    print(f"Analysis Date: {ai_result['analysis_date']}")
    print(f"Final Recommendation: {ai_result['final_recommendation']}")
    print(f"Confidence: {ai_result['final_confidence']:.0%}")

    print("\nAgent Analysis:")
    for agent in ai_result['ai_agents']:
        print(f"\n  {agent['name']}:")
        print(f"    Position: {agent['position']}")
        print(f"    Confidence: {agent['confidence']:.0%}")
        print(f"    Reasoning: {agent['reasoning']}")

    # Generate report
    report_path = system.generate_report(
        ai_result,
        symbol,
        ai_result['analysis_date']
    )

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Quantitative Research Examples')
    parser.add_argument('--type', '-t', default='basic',
                       choices=['basic', 'batch', 'date'],
                       help='Analysis type')

    args = parser.parse_args()

    if args.type == 'basic':
        basic_analysis()
    elif args.type == 'batch':
        batch_analysis()
    elif args.type == 'date':
        analyze_with_date()
