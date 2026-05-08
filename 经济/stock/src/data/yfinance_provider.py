"""
YFinance Data Provider - Mock Implementation
"""
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from typing import List
import random

from ..providers import DataProvider, NewsItem, FundamentalData


class YFinanceProvider(DataProvider):
    """Mock implementation using yfinance (user will implement with real API)"""

    def __init__(self):
        self._mock_data_cache = {}
        self._generate_mock_data()

    def _generate_mock_data(self):
        """Generate mock OHLCV data for testing"""
        symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
        dates = pd.date_range(start="2023-01-01", end="2024-12-31", freq="1d")

        for symbol in symbols:
            base_price = {"AAPL": 150, "MSFT": 300, "GOOGL": 130, "AMZN": 130, "TSLA": 250}[symbol]

            # Generate random walk data
            returns = np.random.normal(0.0005, 0.02, size=len(dates))
            prices = base_price * (1 + returns).cumprod()

            high = prices * (1 + np.random.uniform(0, 0.02, size=len(dates)))
            low = prices * (1 - np.random.uniform(0, 0.02, size=len(dates)))
            close = prices
            volume = np.random.randint(1000000, 10000000, size=len(dates))

            self._mock_data_cache[symbol] = pd.DataFrame({
                "open": open(high, close),
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "timestamp": dates
            })

    def get_bars(self, symbol: str, start: str, end: str, freq: str = "1d") -> pd.DataFrame:
        """Get OHLCV bars (mock implementation)"""
        if symbol not in self._mock_data_cache:
            raise ValueError(f"Symbol {symbol} not available in mock data")

        df = self._mock_data_cache[symbol].copy()

        # Filter by date range
        df = df[(df['timestamp'] >= pd.to_datetime(start)) & (df['timestamp'] <= pd.to_datetime(end))]

        if freq == "1d":
            return df
        else:
            # For other frequencies, return full data as mock
            return df

    def get_realtime(self, symbol: str) -> dict:
        """Get realtime quote (mock implementation)"""
        if symbol not in self._mock_data_cache:
            raise ValueError(f"Symbol {symbol} not available")

        df = self._mock_data_cache[symbol]
        last_row = df.iloc[-1]

        return {
            "price": float(last_row['close']),
            "change": float(last_row['close'] - df.iloc[-2]['close']) if len(df) > 1 else 0.0,
            "change_percent": float((last_row['close'] - df.iloc[-2]['close']) / df.iloc[-2]['close'] * 100) if len(df) > 1 else 0.0,
            "volume": int(last_row['volume']),
            "timestamp": last_row['timestamp'].timestamp()
        }

    def get_news(self, symbol: str, limit: int = 10, since: datetime = None) -> List[NewsItem]:
        """Get recent news (mock implementation)"""
        news_items = [
            NewsItem(
                title=f"Stock {symbol} hits new record high amid strong demand",
                url=f"https://example.com/news/{symbol}-record-high",
                timestamp=datetime.now() - timedelta(hours=i*24),
                sentiment=0.7,
                source="Financial News"
            )
            for i in range(min(limit, 10))
        ]

        if since:
            news_items = [n for n in news_items if n.timestamp >= since]

        return news_items

    def get_fundamentals(self, symbol: str) -> FundamentalData:
        """Get fundamental data (mock implementation)"""
        data = FundamentalData(symbol)

        # Mock fundamental metrics
        metrics = {
            "pe_ratio": 28.5,
            "pb_ratio": 5.2,
            "dividend_yield": 0.5,
            "roe": 0.15,
            "debt_to_equity": 0.4,
            "eps": 6.5,
            "market_cap": float(10**12 * (symbol in ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"])),
            "current_ratio": 1.5,
            "profit_margin": 0.25
        }

        for key, value in metrics.items():
            data.set(key, value)

        return data

    def get_available_symbols(self) -> List[str]:
        """Get available symbols (mock implementation)"""
        return list(self._mock_data_cache.keys())


def open(high, close):
    """Helper function to generate open prices"""
    result = []
    for h, c in zip(high, close):
        open_price = min(h, c) * np.random.uniform(0.98, 1.02)
        result.append(open_price)
    return result
