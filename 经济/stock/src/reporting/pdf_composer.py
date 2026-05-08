"""
PDF Report Composer - Professional report generation
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
from typing import Dict, List, Optional
import os

try:
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
except ImportError:
    print("Warning: matplotlib not available, charts will be skipped")

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
except ImportError:
    print("Warning: reportlab not available, PDF generation will be limited")


class PDFReport:
    """PDF report generation system"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.output_dir = self.config.get('output_dir', './output')
        self.template = self.config.get('template', 'professional')
        self.dpi = self.config.get('chart_dpi', 150)
        self.include_debate_log = self.config.get('include_debate_log', False)

        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

        # Chart styles
        self.chart_style = {
            'figsize': (12, 6),
            'dpi': self.dpi,
            'style': 'seaborn-v0_8-darkgrid'
        }

    def generate_report(self, analysis_result: Dict, symbol: str, date: str) -> str:
        """
        Generate comprehensive PDF report

        Args:
            analysis_result: Analysis results from the system
            symbol: Ticker symbol
            date: Analysis date

        Returns:
            Path to generated PDF file
        """
        # Create document
        filename = f"{self.output_dir}/{symbol}_analysis_{date}.pdf"
        doc = SimpleDocTemplate(filename, pagesize=A4)

        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            alignment=TA_CENTER,
            spaceAfter=30,
            textColor=colors.HexColor('#2c3e50')
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.HexColor('#34495e')
        )

        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['BodyText'],
            fontSize=10,
            spaceAfter=12,
            alignment=TA_LEFT,
            leading=16
        )

        # Build report content
        elements = []

        # Cover Page
        elements.append(Paragraph(f"Stock Analysis Report", title_style))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"Symbol: {symbol}", body_style))
        elements.append(Paragraph(f"Analysis Date: {date}", body_style))
        elements.append(Spacer(1, 24))

        # Executive Summary
        elements.append(Paragraph("1. EXECUTIVE SUMMARY", heading_style))
        self._add_executive_summary(elements, analysis_result)
        elements.append(PageBreak())

        # Market Overview
        elements.append(Paragraph("2. MARKET OVERVIEW", heading_style))
        self._add_market_overview(elements, analysis_result)
        elements.append(PageBreak())

        # Technical Analysis
        elements.append(Paragraph("3. TECHNICAL ANALYSIS", heading_style))
        self._add_technical_analysis(elements, analysis_result)
        elements.append(PageBreak())

        # Fundamental Analysis
        elements.append(Paragraph("4. FUNDAMENTAL ANALYSIS", heading_style))
        self._add_fundamental_analysis(elements, analysis_result)
        elements.append(PageBreak())

        # Risk Analysis
        elements.append(Paragraph("5. RISK ANALYSIS", heading_style))
        self._add_risk_analysis(elements, analysis_result)
        elements.append(PageBreak())

        # Performance Metrics
        elements.append(Paragraph("6. PERFORMANCE METRICS", heading_style))
        self._add_performance_metrics(elements, analysis_result)
        elements.append(PageBreak())

        # Disclaimer
        elements.append(Paragraph("DISCLAIMER", heading_style))
        self._add_disclaimer(elements)

        # Build PDF
        doc.build(elements)

        return filename

    def _add_executive_summary(self, elements, analysis_result):
        """Add executive summary section"""
        recommendation = analysis_result.get('recommendation', 'HOLD')
        confidence = analysis_result.get('confidence', 0.5)
        key_points = analysis_result.get('key_points', [])

        self._add_section(elements, "Investment Recommendation", f"<b>{recommendation}</b> with {confidence:.0%} confidence")

        if key_points:
            for point in key_points:
                elements.append(Paragraph(f"• {point}", self.body_style))

    def _add_market_overview(self, elements, analysis_result):
        """Add market overview section"""
        current_price = analysis_result.get('current_price', 0)
        change = analysis_result.get('change', 0)
        change_pct = analysis_result.get('change_percent', 0)

        self._add_section(elements, "Current Price", f"${current_price:,.2f} ({change_pct:+.2f}%)")

        self._add_section(elements, "52-Week Range",
                        f"${analysis_result.get('52w_low', 0):,.2f} - ${analysis_result.get('52w_high', 0):,.2f}")

        self._add_section(elements, "Market Cap",
                        f"${analysis_result.get('market_cap', 0):,.0f}")

    def _add_technical_analysis(self, elements, analysis_result):
        """Add technical analysis section"""
        indicators = analysis_result.get('technical_indicators', {})

        self._add_section(elements, "Moving Averages")
        for period, value in indicators.get('moving_averages', {}).items():
            status = "▲" if value > current_price else "▼" if value < current_price else "•"
            self._add_section(elements, f"MA{period}", f"{value:,.2f} {status}")

        self._add_section(elements, "RSI (14)")
        self._add_section(elements, "", f"{indicators.get('rsi', 0):.2f}")

        self._add_section(elements, "MACD")
        self._add_section(elements, "", f"{indicators.get('macd', 0):.4f}")

        self._add_section(elements, "Volume Ratio")
        self._add_section(elements, "", f"{indicators.get('volume_ratio', 0):.2f}")

    def _add_fundamental_analysis(self, elements, analysis_result):
        """Add fundamental analysis section"""
        metrics = analysis_result.get('fundamental_metrics', {})

        self._add_section(elements, "Valuation Metrics")
        self._add_section(elements, "P/E Ratio", f"{metrics.get('pe_ratio', 0):.2f}")
        self._add_section(elements, "P/B Ratio", f"{metrics.get('pb_ratio', 0):.2f}")
        self._add_section(elements, "Dividend Yield", f"{metrics.get('dividend_yield', 0):.2%}")

        self._add_section(elements, "Profitability")
        self._add_section(elements, "ROE", f"{metrics.get('roe', 0):.2%}")
        self._add_section(elements, "Profit Margin", f"{metrics.get('profit_margin', 0):.2%}")

    def _add_risk_analysis(self, elements, analysis_result):
        """Add risk analysis section"""
        risk_metrics = analysis_result.get('risk_metrics', {})

        self._add_section(elements, "Risk Assessment")
        self._add_section(elements, "Value at Risk (95%)",
                        f"${risk_metrics.get('var', 0):,.2f}")

        self._add_section(elements, "Volatility (20-day)")
        self._add_section(elements, "", f"{risk_metrics.get('volatility', 0):.2%}")

        self._add_section(elements, "Liquidity")
        self._add_section(elements, "", f"{risk_metrics.get('liquidity', 0):.2f}/10")

    def _add_performance_metrics(self, elements, analysis_result):
        """Add performance metrics section"""
        performance = analysis_result.get('performance', {})

        self._add_section(elements, "Backtest Performance")
        self._add_section(elements, "Total Return", f"{performance.get('total_return', 0):.2f}%")
        self._add_section(elements, "Annualized Return", f"{performance.get('annualized_return', 0):.2f}%")
        self._add_section(elements, "Sharpe Ratio", f"{performance.get('sharpe_ratio', 0):.2f}")
        self._add_section(elements, "Max Drawdown", f"{performance.get('max_drawdown', 0):.2f}%")

    def _add_disclaimer(self, elements):
        """Add disclaimer section"""
        disclaimer_text = """
        <i>
        DISCLAIMER: This report is for informational purposes only and does not constitute
        financial advice. The analysis is based on historical data and should not be used as
        a basis for making investment decisions. Past performance does not guarantee future
        results. Investors should conduct their own research and seek professional advice
        before making investment decisions.
        </i>
        """
        elements.append(Paragraph(disclaimer_text, self.body_style))

    def _add_section(self, elements, heading: str, content: str = ""):
        """Add a section with heading"""
        elements.append(Paragraph(heading, self.heading_style))
        if content:
            elements.append(Paragraph(content, self.body_style))

    def generate_charts(self, equity_curve: pd.DataFrame, symbol: str,
                       save_path: Optional[str] = None) -> List[str]:
        """
        Generate charts for the analysis

        Args:
            equity_curve: Equity curve data
            symbol: Ticker symbol
            save_path: Base path for saving charts

        Returns:
            List of chart file paths
        """
        chart_paths = []

        if equity_curve is None or len(equity_curve) == 0:
            return chart_paths

        # Create output directory for charts
        if save_path:
            os.makedirs(save_path, exist_ok=True)

        try:
            # Equity Curve Chart
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.plot(equity_curve['timestamp'], equity_curve['equity'], linewidth=2)
            ax.set_title(f'{symbol} - Equity Curve', fontsize=14, fontweight='bold')
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Equity ($)', fontsize=12)
            ax.grid(True, alpha=0.3)

            if save_path:
                chart_path = f"{save_path}/{symbol}_equity_curve.png"
                plt.savefig(chart_path, dpi=self.dpi, bbox_inches='tight')
                chart_paths.append(chart_path)
                plt.close()

            # Drawdown Chart
            fig, ax = plt.subplots(figsize=(12, 6))
            equity_df = pd.DataFrame(equity_curve)
            equity_df['cummax'] = equity_df['equity'].cummax()
            equity_df['drawdown'] = (equity_df['equity'] - equity_df['cummax']) / equity_df['cummax'] * 100

            ax.fill_between(equity_df['timestamp'], equity_df['drawdown'], 0, alpha=0.5, color='red')
            ax.set_title(f'{symbol} - Drawdown Chart', fontsize=14, fontweight='bold')
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Drawdown (%)', fontsize=12)
            ax.grid(True, alpha=0.3)

            if save_path:
                chart_path = f"{save_path}/{symbol}_drawdown.png"
                plt.savefig(chart_path, dpi=self.dpi, bbox_inches='tight')
                chart_paths.append(chart_path)
                plt.close()

            # Returns Distribution Chart
            fig, ax = plt.subplots(figsize=(12, 6))
            equity_df['returns'] = equity_df['equity'].pct_change().dropna()

            ax.hist(equity_df['returns'], bins=30, alpha=0.7, edgecolor='black')
            ax.axvline(equity_df['returns'].mean(), color='red', linestyle='dashed', linewidth=2,
                      label=f'Mean: {equity_df["returns"].mean():.2%}')
            ax.axvline(equity_df['returns'].std(), color='blue', linestyle='dashed', linewidth=2,
                      label=f'Std: {equity_df["returns"].std():.2%}')

            ax.set_title(f'{symbol} - Returns Distribution', fontsize=14, fontweight='bold')
            ax.set_xlabel('Returns', fontsize=12)
            ax.set_ylabel('Frequency', fontsize=12)
            ax.legend()

            if save_path:
                chart_path = f"{save_path}/{symbol}_returns_dist.png"
                plt.savefig(chart_path, dpi=self.dpi, bbox_inches='tight')
                chart_paths.append(chart_path)
                plt.close()

        except Exception as e:
            print(f"Error generating charts: {e}")

        return chart_paths

    def generate_summary(self, analysis_result: Dict, symbol: str, date: str) -> str:
        """
        Generate text summary

        Args:
            analysis_result: Analysis results
            symbol: Ticker symbol
            date: Analysis date

        Returns:
            Text summary
        """
        recommendation = analysis_result.get('recommendation', 'HOLD')
        confidence = analysis_result.get('confidence', 0.5)
        current_price = analysis_result.get('current_price', 0)

        summary = f"""
Stock Analysis Report: {symbol}
Analysis Date: {date}
================================

RECOMMENDATION: {recommendation} ({confidence:.0%} confidence)
Current Price: ${current_price:,.2f}

Key Highlights:
- Technical indicators suggest {analysis_result.get('technical_sentiment', 'neutral')} bias
- Fundamental metrics indicate {analysis_result.get('fundamental_sentiment', 'neutral')} valuation
- Risk-adjusted return metrics: {analysis_result.get('performance', {}).get('sharpe_ratio', 0):.2f}

Next Steps:
1. Review detailed analysis in PDF report
2. Consider risk tolerance and investment horizon
3. Monitor market conditions and news

DISCLAIMER: This is an automated analysis. Please conduct your own due diligence.
"""

        return summary
