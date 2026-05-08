"""
Real-time Tick Data Provider - High frequency transaction data
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
import random


@dataclass
class TickData:
    """Individual tick data point"""
    timestamp: datetime
    symbol: str
    price: float
    size: int
    bid: Optional[float] = None
    ask: Optional[float] = None
    bid_size: Optional[int] = None
    ask_size: Optional[int] = None
    trade_condition: str = "NORMAL"
    exchange: str = "NASDAQ"

    def to_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "price": self.price,
            "size": self.size,
            "bid": self.bid,
            "ask": self.ask,
            "bid_size": self.bid_size,
            "ask_size": self.ask_size,
            "trade_condition": self.trade_condition,
            "exchange": self.exchange
        }


class TickDataProvider:
    """Mock implementation for real-time tick data"""

    def __init__(self, datahub):
        self.datahub = datahub
        self._tick_cache = {}
        self._callbacks = []
        self._subscribed_symbols = set()

    def subscribe(self, symbols: List[str], callback: Callable):
        """Subscribe to tick updates"""
        self._subscribed_symbols.update(symbols)
        self._callbacks.append(callback)
        print(f"Subscribed to tick data for: {symbols}")

    def unsubscribe(self, callback: Callable):
        """Unsubscribe from tick updates"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def generate_ticks(self, symbols: List[str], start_time: datetime = None,
                      duration: timedelta = timedelta(seconds=5)):
        """Generate mock tick data"""
        if start_time is None:
            start_time = datetime.now()

        end_time = start_time + duration

        ticks = []
        symbols_list = symbols if symbols else self._subscribed_symbols

        for symbol in symbols_list:
            if symbol not in self._tick_cache:
                # Initialize price from historical data
                try:
                    bars = self.datahub.get_bars(symbol,
                                                (start_time - timedelta(days=1)).strftime('%Y-%m-%d'),
                                                start_time.strftime('%Y-%m-%d'))
                    if len(bars) > 0:
                        self._tick_cache[symbol] = {
                            "price": bars['close'].iloc[-1],
                            "volume": bars['volume'].iloc[-1]
                        }
                except:
                    self._tick_cache[symbol] = {
                        "price": 100.0,
                        "volume": 1000
                    }

            base_price = self._tick_cache[symbol]["price"]
            base_volume = self._tick_cache[symbol]["volume"]

            # Generate tick data
            num_ticks = random.randint(50, 200)
            current_time = start_time

            for _ in range(num_ticks):
                # Random walk price
                change = np.random.normal(0, base_price * 0.0001)
                price = max(base_price + change, 0.01)

                # Random size
                size = random.randint(1, 1000)

                # Update base price and volume
                base_price = price
                base_volume += size

                tick = TickData(
                    timestamp=current_time,
                    symbol=symbol,
                    price=price,
                    size=size,
                    bid=price * (1 + random.uniform(-0.0001, 0.0001)),
                    ask=price * (1 + random.uniform(0.0001, 0.0003)),
                    bid_size=random.randint(100, 5000),
                    ask_size=random.randint(100, 5000)
                )

                ticks.append(tick)
                current_time += timedelta(milliseconds=random.randint(1, 100))

            # Update cache
            self._tick_cache[symbol] = {
                "price": base_price,
                "volume": base_volume
            }

        return ticks

    def get_tick_stream(self, symbols: List[str],
                       interval: timedelta = timedelta(seconds=1)) -> pd.DataFrame:
        """Get tick stream as DataFrame"""
        ticks = self.generate_ticks(symbols)

        tick_df = pd.DataFrame([tick.to_dict() for tick in ticks])

        if len(tick_df) > 0:
            tick_df['timestamp'] = pd.to_datetime(tick_df['timestamp'])
            tick_df.set_index('timestamp', inplace=True)

        return tick_df

    def get_order_flow(self, symbol: str, start_time: datetime,
                      end_time: datetime) -> pd.DataFrame:
        """Get order flow data (bid/ask changes)"""
        ticks = self.generate_ticks([symbol], start_time, end_time - start_time)

        order_flow = []

        for tick in ticks:
            if tick.bid and tick.ask:
                order_flow.append({
                    'timestamp': tick.timestamp,
                    'symbol': symbol,
                    'bid_price': tick.bid,
                    'ask_price': tick.ask,
                    'spread': tick.ask - tick.bid,
                    'spread_pct': (tick.ask - tick.bid) / tick.bid
                })

        return pd.DataFrame(order_flow)

    def get_aggregated_ticks(self, symbol: str, window_seconds: int = 5) -> pd.DataFrame:
        """Get tick data aggregated to time windows"""
        start_time = datetime.now() - timedelta(seconds=window_seconds * 2)
        end_time = datetime.now()

        ticks = self.generate_ticks([symbol], start_time, end_time - start_time)

        if len(ticks) == 0:
            return pd.DataFrame()

        tick_df = pd.DataFrame([tick.to_dict() for tick in ticks])
        tick_df['timestamp'] = pd.to_datetime(tick_df['timestamp'])

        # Group by time window
        tick_df['window'] = tick_df['timestamp'].dt.floor(f'{window_seconds}s')

        # Calculate OHLCV for tick data
        grouped = tick_df.groupby('window').agg({
            'price': ['first', 'max', 'min', 'last'],
            'size': 'sum'
        })

        grouped.columns = ['open', 'high', 'low', 'close', 'volume']
        grouped = grouped.reset_index()
        grouped['timestamp'] = grouped['window']

        return grouped

    def emit_tick(self, tick: TickData):
        """Emit a single tick to subscribers"""
        for callback in self._callbacks:
            try:
                callback(tick)
            except Exception as e:
                print(f"Error in tick callback: {e}")

    def calculate_tick_metrics(self, tick_df: pd.DataFrame) -> Dict:
        """Calculate tick-based metrics"""
        if len(tick_df) == 0:
            return {}

        metrics = {
            'avg_price': tick_df['price'].mean(),
            'price_std': tick_df['price'].std(),
            'volume_per_tick': tick_df['size'].mean(),
            'max_price_change': (tick_df['price'].max() - tick_df['price'].min()) / tick_df['price'].min(),
            'trades_per_second': len(tick_df) / (tick_df['timestamp'].max() - tick_df['timestamp'].min()).total_seconds()
        }

        return metrics

    def detect_microstructure_patterns(self, tick_df: pd.DataFrame) -> Dict:
        """Detect microstructure trading patterns"""
        if len(tick_df) < 100:
            return {}

        patterns = {}

        # Price impact analysis
        price_changes = tick_df['price'].diff().abs()
        volume_impact = price_changes / tick_df['size']

        patterns['avg_volume_impact'] = volume_impact.mean()
        patterns['max_volume_impact'] = volume_impact.max()

        # Order flow imbalance
        if 'bid' in tick_df.columns and 'ask' in tick_df.columns:
            bid_changes = tick_df['bid'].diff()
            ask_changes = tick_df['ask'].diff()

            bid_imbalance = (bid_changes > 0).astype(int)
            ask_imbalance = (ask_changes > 0).astype(int)

            patterns['bid_imbalance'] = bid_imbalance.mean()
            patterns['ask_imbalance'] = ask_imbalance.mean()

        # Tick dispersion
        patterns['price_volatility'] = tick_df['price'].std() / tick_df['price'].mean()

        return patterns


class TickStreamer:
    """High-performance tick streaming interface"""

    def __init__(self, datahub, buffer_size: int = 10000):
        self.datahub = datahub
        self.buffer_size = buffer_size
        self.tick_buffer = []
        self._running = False

    def start_streaming(self, symbols: List[str], interval: float = 1.0):
        """Start continuous tick streaming"""
        self._running = True
        self.tick_buffer = []
        print(f"Starting tick streaming for {symbols} (interval: {interval}s)")

        # Mock streaming - in production, integrate with real WebSocket
        import time

        try:
            while self._running:
                # Generate and buffer ticks
                provider = TickDataProvider(self.datahub)
                ticks = provider.generate_ticks(symbols)

                for tick in ticks:
                    self.tick_buffer.append(tick)

                    # Trim buffer
                    if len(self.tick_buffer) > self.buffer_size:
                        self.tick_buffer = self.tick_buffer[-self.buffer_size:]

                    # Process as batch
                    if len(self.tick_buffer) >= 100:
                        self.process_buffer(self.tick_buffer)
                        self.tick_buffer = []

                time.sleep(interval)
        except KeyboardInterrupt:
            self.stop_streaming()

    def stop_streaming(self):
        """Stop tick streaming"""
        self._running = False
        print("Stopped tick streaming")

    def process_buffer(self, tick_buffer: List[TickData]):
        """Process buffered ticks"""
        # In production, this would:
        # 1. Update market data
        # 2. Trigger factor calculations
        # 3. Generate signals
        # 4. Update risk metrics
        pass

    def get_buffer_snapshot(self) -> pd.DataFrame:
        """Get current buffer snapshot"""
        if not self.tick_buffer:
            return pd.DataFrame()

        tick_df = pd.DataFrame([tick.to_dict() for tick in self.tick_buffer])
        tick_df['timestamp'] = pd.to_datetime(tick_df['timestamp'])

        return tick_df

    def calculate_realtime_tick_indicators(self, tick_df: pd.DataFrame) -> Dict:
        """Calculate tick-based real-time indicators"""
        metrics = {}

        # Price momentum
        if len(tick_df) > 0:
            metrics['price_change_1s'] = (tick_df['price'].iloc[-1] - tick_df['price'].iloc[0]) / tick_df['price'].iloc[0]
            metrics['volume_spike'] = tick_df['size'].mean() > tick_df['size'].quantile(0.95)

        # Bid-ask spread
        if 'bid' in tick_df.columns and 'ask' in tick_df.columns:
            metrics['current_spread'] = tick_df['ask'].iloc[-1] - tick_df['bid'].iloc[-1]
            metrics['spread_pct'] = metrics['current_spread'] / tick_df['ask'].iloc[-1]

        return metrics
