"""
Data Provider Abstract Base Class
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd


class NewsItem:
    def __init__(self, title: str, url: str, timestamp: datetime, sentiment: float = 0.0, source: str = ""):
        self.title = title
        self.url = url
        self.timestamp = timestamp
        self.sentiment = sentiment
        self.source = source

    def to_dict(self):
        return {
            "title": self.title,
            "url": self.url,
            "timestamp": self.timestamp,
            "sentiment": self.sentiment,
            "source": self.source
        }


class FundamentalData:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.metrics = {}

    def get(self, key: str, default=None):
        return self.metrics.get(key, default)

    def set(self, key: str, value):
        self.metrics[key] = value

    def to_dict(self):
        return self.metrics


class DataProvider(ABC):
    """Abstract base class for data providers"""

    @abstractmethod
    def get_bars(self, symbol: str, start: str, end: str, freq: str = "1d") -> pd.DataFrame:
        """
        Get OHLCV bars for a symbol

        Args:
            symbol: Ticker symbol (e.g., "AAPL")
            start: Start date (format: "YYYY-MM-DD")
            end: End date (format: "YYYY-MM-DD")
            freq: Frequency ("1d", "1h", "15m", etc.)

        Returns:
            DataFrame with columns: open, high, low, close, volume, timestamp
        """
        pass

    @abstractmethod
    def get_realtime(self, symbol: str) -> Dict[str, Any]:
        """
        Get realtime quote for a symbol

        Returns:
            Dict with keys: price, change, change_percent, volume, etc.
        """
        pass

    @abstractmethod
    def get_news(self, symbol: str, limit: int = 10, since: datetime = None) -> List[NewsItem]:
        """
        Get recent news for a symbol

        Args:
            symbol: Ticker symbol
            limit: Number of news items to return
            since: Only return news after this datetime

        Returns:
            List of NewsItem objects
        """
        pass

    @abstractmethod
    def get_fundamentals(self, symbol: str) -> FundamentalData:
        """
        Get fundamental data for a symbol

        Returns:
            FundamentalData object
        """
        pass

    @abstractmethod
    def get_available_symbols(self) -> List[str]:
        """
        Get list of available symbols for this provider

        Returns:
            List of ticker symbols
        """
        pass
