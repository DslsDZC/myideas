"""
Finnhub Data Provider - Mock Implementation
"""
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from typing import List

from ..providers import DataProvider, NewsItem, FundamentalData


class FinnhubProvider(DataProvider):
    """Mock implementation using Finnhub (user will implement with real API)"""

    def __init__(self):
        self._mock_data_cache = {}
        self._generate_mock_data()

    def _generate_mock_data(self):
        """Generate mock OHLCV data for testing"""
        symbols = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA"]
        dates = pd.date_range(start="2023-01-01", end="2024-12-31", freq="1d")

        for symbol in symbols:
            base_price = {"AAPL": 150, "MSFT": 300, "GOOGL": 130, "TSLA": 250, "NVDA": 800}[symbol]

            # Generate random walk data
            returns = np.random.normal(0.001, 0.03, size=len(dates))
            prices = base_price * (1 + returns).cumprod()

            high = prices * (1 + np.random.uniform(0, 0.03, size=len(dates)))
            low = prices * (1 - np.random.uniform(0, 0.03, size=len(dates)))
            close = prices
            volume = np.random.randint(1000000, 50000000, size=len(dates))

            self._mock_data_cache[symbol] = pd.DataFrame({
                "open": [min(h, c) for h, c in zip(high, close)],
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
        df = df[(df['timestamp'] >= pd.to_datetime(start)) & (df['timestamp'] <= pd.to_datetime(end))]

        if freq == "1d":
            return df
        else:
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
                title=f"Market analysis: {symbol} shows strong momentum with institutional interest",
                url=f"https://finnhub.io/news/{symbol}-momentum",
                timestamp=datetime.now() - timedelta(hours=i*8),
                sentiment=0.5 + (i % 3) * 0.3,  # Vary sentiment
                source="Finnhub News"
            )
            for i in range(min(limit, 10))
        ]

        if since:
            news_items = [n for n in news_items if n.timestamp >= since]

        return news_items

    def get_fundamentals(self, symbol: str) -> FundamentalData:
        """Get fundamental data (mock implementation)"""
        data = FundamentalData(symbol)

        metrics = {
            "pe_ratio": 35.2,
            "pb_ratio": 8.5,
            "dividend_yield": 0.0,
            "roe": 0.18,
            "debt_to_equity": 0.35,
            "eps": 12.5,
            "market_cap": float(10**13),
            "current_ratio": 1.8,
            "profit_margin": 0.28
        }

        for key, value in metrics.items():
            data.set(key, value)

        return data

    def get_available_symbols(self) -> List[str]:
        """Get available symbols (mock implementation)"""
        return list(self._mock_data_cache.keys())
