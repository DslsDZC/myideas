"""
Level 2 Market Data Provider - Order book depth data
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from dataclasses import dataclass
import random


@dataclass
class Level2Snapshot:
    """Level 2 market data snapshot"""
    timestamp: datetime
    symbol: str
    bid_price: float
    ask_price: float
    bid_size: float
    ask_size: float
    spread: float
    spread_pct: float
    mid_price: float
    number_of_bids: int
    number_of_asks: int

    def to_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "bid_price": self.bid_price,
            "ask_price": self.ask_price,
            "bid_size": self.bid_size,
            "ask_size": self.ask_size,
            "spread": self.spread,
            "spread_pct": self.spread_pct,
            "mid_price": self.mid_price,
            "number_of_bids": self.number_of_bids,
            "number_of_asks": self.number_of_asks
        }


@dataclass
class OrderBook:
    """Complete order book structure"""
    timestamp: datetime
    symbol: str
    best_bid: Dict
    best_ask: Dict
    top_level_bids: List[Dict]
    top_level_asks: List[Dict]
    book_depth: int

    def get_total_bid_volume(self) -> float:
        """Get total volume in bid orders"""
        return sum(level['size'] for level in self.top_level_bids)

    def get_total_ask_volume(self) -> float:
        """Get total volume in ask orders"""
        return sum(level['size'] for level in self.top_level_asks)

    def get_imbalance(self) -> float:
        """Get order book imbalance (1 = all bids, -1 = all asks)"""
        total_bid = self.get_total_bid_volume()
        total_ask = self.get_total_ask_volume()
        total = total_bid + total_ask

        if total == 0:
            return 0.0

        return (total_bid - total_ask) / total


class Level2DataProvider:
    """Mock Level 2 market data provider"""

    def __init__(self, datahub):
        self.datahub = datahub
        self._order_book_cache = {}
        self._callbacks = []

    def get_level2_snapshot(self, symbol: str, timestamp: datetime = None) -> Level2Snapshot:
        """Get Level 2 snapshot for a symbol"""
        if timestamp is None:
            timestamp = datetime.now()

        # Get current price from datahub
        try:
            bars = self.datahub.get_bars(symbol, (timestamp - timedelta(days=1)).strftime('%Y-%m-%d'),
                                        timestamp.strftime('%Y-%m-%d'))
            if len(bars) > 0:
                current_price = bars['close'].iloc[-1]
            else:
                current_price = self._get_cached_price(symbol, timestamp)

        except:
            current_price = self._get_cached_price(symbol, timestamp)

        # Generate bid-ask levels
        bid_price = current_price * (1 + random.uniform(-0.0005, 0.0005))
        ask_price = current_price * (1 + random.uniform(0.0005, 0.0015))

        bid_size = random.uniform(1000, 100000)
        ask_size = random.uniform(1000, 100000)

        spread = ask_price - bid_price
        spread_pct = spread / bid_price
        mid_price = (bid_price + ask_price) / 2

        snapshot = Level2Snapshot(
            timestamp=timestamp,
            symbol=symbol,
            bid_price=bid_price,
            ask_price=ask_price,
            bid_size=bid_size,
            ask_size=ask_size,
            spread=spread,
            spread_pct=spread_pct,
            mid_price=mid_price,
            number_of_bids=random.randint(5, 50),
            number_of_asks=random.randint(5, 50)
        )

        return snapshot

    def get_order_book(self, symbol: str, depth: int = 10) -> OrderBook:
        """Get complete order book with depth levels"""
        timestamp = datetime.now()

        # Get snapshot
        snapshot = self.get_level2_snapshot(symbol, timestamp)

        # Generate top level bids
        top_level_bids = []
        current_bid = snapshot.bid_price

        for i in range(depth):
            current_bid = max(current_bid - random.uniform(0.001, 0.005), snapshot.bid_price * 0.99)
            size = random.uniform(100, 10000) * (depth - i)
            top_level_bids.append({
                "price": current_bid,
                "size": size,
                "total": size * (depth - i)
            })

        # Generate top level asks
        top_level_asks = []
        current_ask = snapshot.ask_price

        for i in range(depth):
            current_ask = current_ask + random.uniform(0.001, 0.005)
            size = random.uniform(100, 10000) * (i + 1)
            top_level_asks.append({
                "price": current_ask,
                "size": size,
                "total": size * (i + 1)
            })

        book = OrderBook(
            timestamp=timestamp,
            symbol=symbol,
            best_bid={"price": snapshot.bid_price, "size": snapshot.bid_size},
            best_ask={"price": snapshot.ask_price, "size": snapshot.ask_size},
            top_level_bids=top_level_bids,
            top_level_asks=top_level_asks,
            book_depth=depth
        )

        return book

    def get_level2_stream(self, symbol: str, interval: float = 1.0) -> pd.DataFrame:
        """Get Level 2 data stream as DataFrame"""
        snapshots = []

        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=1)

        current_time = start_time

        while current_time <= end_time:
            snapshot = self.get_level2_snapshot(symbol, current_time)
            snapshots.append(snapshot.to_dict())
            current_time += timedelta(seconds=interval)

        return pd.DataFrame(snapshots)

    def get_order_imbalance_metrics(self, book: OrderBook) -> Dict:
        """Get order book imbalance metrics"""
        imbalance = book.get_imbalance()

        return {
            'imbalance': imbalance,
            'imbalance_direction': 'BID' if imbalance > 0 else 'ASK',
            'imbalance_strength': abs(imbalance),
            'total_bid_volume': book.get_total_bid_volume(),
            'total_ask_volume': book.get_total_ask_volume(),
            'volume_ratio': book.get_total_bid_volume() / book.get_total_ask_volume() if book.get_total_ask_volume() > 0 else 0
        }

    def detect_large_order_flow(self, book: OrderBook, threshold: float = 0.8) -> Dict:
        """Detect large order flows"""
        metrics = self.get_order_imbalance_metrics(book)

        large_order_detected = False
        reason = ""

        if metrics['imbalance'] > threshold:
            large_order_detected = True
            reason = f"Bid dominance: {metrics['imbalance']:.2f}"

        elif metrics['imbalance'] < -threshold:
            large_order_detected = True
            reason = f"Ask dominance: {abs(metrics['imbalance']):.2f}"

        elif metrics['volume_ratio'] > 2.0:
            large_order_detected = True
            reason = f"High bid volume ratio: {metrics['volume_ratio']:.2f}"

        elif metrics['volume_ratio'] < 0.5:
            large_order_detected = True
            reason = f"Low bid volume ratio: {metrics['volume_ratio']:.2f}"

        return {
            'large_order_detected': large_order_detected,
            'reason': reason,
            **metrics
        }

    def calculate_price_impact(self, book: OrderBook, volume: float) -> float:
        """
        Calculate expected price impact of placing a volume order

        Args:
            book: Current order book
            volume: Order volume to place

        Returns:
            Expected price impact (absolute price change)
        """
        imbalance = book.get_imbalance()

        # Base impact from imbalance
        base_impact = abs(imbalance) * volume

        # Scale by order book depth
        total_ask_volume = book.get_total_ask_volume()
        impact = base_impact * (1 / (1 + total_ask_volume / volume))

        return min(impact, volume * 0.1)  # Cap at 10% of volume

    def get_market_microstructure_metrics(self, symbol: str, duration: timedelta = timedelta(minutes=5)) -> Dict:
        """Get comprehensive market microstructure metrics"""
        stream = self.get_level2_stream(symbol, interval=0.5)
        stream['timestamp'] = pd.to_datetime(stream['timestamp'])

        metrics = {
            'symbol': symbol,
            'time_range': duration.total_seconds(),
            'snapshots': len(stream),
            'avg_spread': stream['spread'].mean(),
            'avg_spread_pct': stream['spread_pct'].mean(),
            'avg_mid_price': stream['mid_price'].mean(),
            'avg_bid_size': stream['bid_size'].mean(),
            'avg_ask_size': stream['ask_size'].mean(),
            'volatility': stream['mid_price'].pct_change().std()
        }

        # Order book depth changes
        metrics['avg_depth'] = (stream['number_of_bids'] + stream['number_of_asks']) / 2
        metrics['bid_ask_ratio'] = stream['bid_size'].mean() / stream['ask_size'].mean()

        # Time to fill (mock calculation)
        metrics['avg_time_to_fill'] = stream['spread'].mean() / metrics['volatility']

        return metrics


class Level2Streamer:
    """High-performance Level 2 streaming interface"""

    def __init__(self, datahub):
        self.datahub = datahub
        self._snapshots = []
        self._running = False

    def start_streaming(self, symbols: List[str], interval: float = 0.5):
        """Start continuous Level 2 streaming"""
        self._running = True
        self._snapshots = []
        print(f"Starting Level 2 streaming for {symbols} (interval: {interval}s)")

        # Mock streaming
        import time

        try:
            while self._running:
                provider = Level2DataProvider(self.datahub)
                snapshot = provider.get_level2_snapshot(symbols[0] if symbols else "AAPL")

                self._snapshots.append(snapshot)

                # Process as batch
                if len(self._snapshots) >= 100:
                    self.process_batch()
                    self._snapshots = []

                time.sleep(interval)
        except KeyboardInterrupt:
            self.stop_streaming()

    def stop_streaming(self):
        """Stop Level 2 streaming"""
        self._running = False
        self.process_batch()  # Process remaining
        print("Stopped Level 2 streaming")

    def process_batch(self):
        """Process batch of snapshots"""
        # In production, this would:
        # 1. Update market data structures
        # 2. Calculate real-time factors
        # 3. Generate signals
        # 4. Update risk metrics
        pass

    def get_latest_snapshot(self) -> Level2Snapshot:
        """Get latest Level 2 snapshot"""
        if self._snapshots:
            return self._snapshots[-1]
        return None

    def get_order_book_history(self, symbol: str, limit: int = 100) -> pd.DataFrame:
        """Get order book history"""
        stream = self.get_level2_stream(symbol, interval=0.1)

        # Calculate order imbalance for each snapshot
        stream['imbalance'] = stream['mid_price'].diff().abs() / stream['mid_price'] * 100
        stream['bid_ask_ratio'] = stream['bid_size'] / stream['ask_size']
        stream['spread_pct'] = stream['spread_pct'] * 100

        return stream.tail(limit)

    def detect_sudden_volatility_spikes(self, symbol: str, threshold: float = 0.5) -> Dict:
        """Detect sudden volatility spikes"""
        stream = self.get_level2_stream(symbol, interval=0.1)

        current_vol = stream['mid_price'].pct_change().std()
        avg_vol = stream['mid_price'].pct_change().std()
        spikes = stream['spread_pct'] > threshold

        return {
            'current_volatility': current_vol,
            'average_volatility': avg_vol,
            'spike_count': spikes.sum(),
            'spike_threshold': threshold,
            'is_spike': current_vol > threshold
        }

    def calculate_efficiency_ratio(self, symbol: str, window: int = 30) -> float:
        """Calculate order book efficiency ratio"""
        stream = self.get_level2_stream(symbol, interval=0.1)

        if len(stream) < window:
            return 0.0

        recent = stream.tail(window)

        # Calculate price efficiency
        price_changes = recent['mid_price'].diff().abs()
        effective_volume = recent['spread'].sum()

        efficiency = effective_volume / price_changes.sum() if price_changes.sum() > 0 else 0

        return efficiency

    def get_liquidity_metrics(self, symbol: str) -> Dict:
        """Get comprehensive liquidity metrics"""
        metrics = {}

        stream = self.get_level2_stream(symbol, interval=0.1)
        metrics['liquidity_ratio'] = stream['bid_size'].mean() / stream['ask_size'].mean()
        metrics['price_impact_score'] = stream['spread_pct'].mean()
        metrics['average_depth'] = stream['number_of_bids'].mean()
        metrics['quote_density'] = stream['spread'].std()

        return metrics
