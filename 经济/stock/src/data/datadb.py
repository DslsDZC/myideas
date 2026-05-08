"""
DataHub - Central Data Management System
"""
from datetime import datetime
from typing import List, Dict, Any, Callable
import pandas as pd
from pathlib import Path

from .providers import DataProvider, NewsItem, FundamentalData
from .yfinance_provider import YFinanceProvider
from .akshare_provider import AKShareProvider
from .finnhub_provider import FinnhubProvider


class DataHub:
    """Central data management system for collecting and caching market data"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.providers = {}
        self._cache = {}
        self._register_providers()

    def _register_providers(self):
        """Register available data providers"""
        for provider_config in self.config.get('providers', []):
            provider_name = provider_config['name']

            if not provider_config.get('enabled', False):
                continue

            if provider_name == 'yfinance':
                self.providers[provider_name] = YFinanceProvider()
            elif provider_name == 'akshare':
                self.providers[provider_name] = AKShareProvider()
            elif provider_name == 'finnhub':
                self.providers[provider_name] = FinnhubProvider()
            else:
                raise ValueError(f"Unknown provider: {provider_name}")

    def get_bars(self, symbol: str, start: str, end: str, freq: str = "1d") -> pd.DataFrame:
        """
        Get OHLCV bars for a symbol from available providers

        Args:
            symbol: Ticker symbol
            start: Start date (YYYY-MM-DD)
            end: End date (YYYY-MM-DD)
            freq: Frequency ("1d", "1h", etc.)

        Returns:
            DataFrame with OHLCV data
        """
        for provider in self.providers.values():
            try:
                bars = provider.get_bars(symbol, start, end, freq)
                if len(bars) > 0:
                    return bars
            except Exception as e:
                continue

        raise ValueError(f"No data available for symbol {symbol} from any provider")

    def get_realtime(self, symbol: str) -> Dict[str, Any]:
        """Get realtime quote"""
        for provider in self.providers.values():
            try:
                return provider.get_realtime(symbol)
            except Exception:
                continue

        raise ValueError(f"No realtime data available for {symbol}")

    def get_news(self, symbol: str, limit: int = 10, since: datetime = None) -> List[NewsItem]:
        """Get recent news for a symbol"""
        all_news = []

        for provider in self.providers.values():
            try:
                news = provider.get_news(symbol, limit, since)
                all_news.extend(news)
            except Exception as e:
                continue

        # Sort by timestamp and limit
        all_news.sort(key=lambda x: x.timestamp, reverse=True)
        return all_news[:limit]

    def get_fundamentals(self, symbol: str) -> FundamentalData:
        """Get fundamental data for a symbol"""
        for provider in self.providers.values():
            try:
                return provider.get_fundamentals(symbol)
            except Exception:
                continue

        raise ValueError(f"No fundamental data available for {symbol}")

    def get_available_symbols(self) -> List[str]:
        """Get list of available symbols"""
        all_symbols = set()

        for provider in self.providers.values():
            try:
                all_symbols.update(provider.get_available_symbols())
            except Exception:
                continue

        return sorted(list(all_symbols))

    def subscribe_realtime(self, symbols: List[str], callback: Callable):
        """
        Subscribe to realtime updates for symbols

        Args:
            symbols: List of ticker symbols
            callback: Function to call with update data
        """
        # Mock implementation - in production, integrate with WebSocket APIs
        print(f"Subscribing to realtime updates for: {symbols}")

    def get_multiple_bars(self, symbols: List[str], start: str, end: str,
                         freq: str = "1d") -> Dict[str, pd.DataFrame]:
        """
        Get OHLCV bars for multiple symbols

        Args:
            symbols: List of ticker symbols
            start: Start date
            end: End date
            freq: Frequency

        Returns:
            Dictionary mapping symbols to DataFrames
        """
        result = {}

        for symbol in symbols:
            try:
                result[symbol] = self.get_bars(symbol, start, end, freq)
            except Exception as e:
                print(f"Warning: Could not load data for {symbol}: {e}")
                result[symbol] = pd.DataFrame()

        return result

    def get_universe(self, symbols: List[str], start: str, end: str,
                    freq: str = "1d") -> pd.DataFrame:
        """
        Get bars for all symbols in universe for a date range

        Returns DataFrame with columns: symbol, open, high, low, close, volume, timestamp
        """
        all_data = []

        for symbol in symbols:
            try:
                bars = self.get_bars(symbol, start, end, freq)
                bars['symbol'] = symbol
                all_data.append(bars)
            except Exception as e:
                print(f"Warning: Could not load data for {symbol}: {e}")
                continue

        if not all_data:
            return pd.DataFrame()

        return pd.concat(all_data, ignore_index=True)

    def get_market_data(self, symbol: str, data_type: str, **params):
        """
        Generic method to get different types of market data

        Args:
            symbol: Ticker symbol
            data_type: Type of data ("bars", "realtime", "news", "fundamentals")
            **params: Additional parameters for specific data types

        Returns:
            Data based on type
        """
        if data_type == "bars":
            return self.get_bars(symbol, **params)
        elif data_type == "realtime":
            return self.get_realtime(symbol)
        elif data_type == "news":
            limit = params.get('limit', 10)
            since = params.get('since', None)
            return self.get_news(symbol, limit, since)
        elif data_type == "fundamentals":
            return self.get_fundamentals(symbol)
        else:
            raise ValueError(f"Unknown data type: {data_type}")
