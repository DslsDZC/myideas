"""
Alternative Data Sources - Satellite, credit, logistics, etc.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class AlternativeDataPoint:
    """Single alternative data point"""
    timestamp: datetime
    symbol: str
    data_type: str
    value: float
    source: str
    quality_score: float

    def to_dict(self):
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "data_type": self.data_type,
            "value": self.value,
            "source": self.source,
            "quality_score": self.quality_score
        }


class SatelliteDataProvider:
    """Satellite imagery data provider"""
    def __init__(self):
        self.data_map = {
            "AAPL": {"oil_tanks": 0.7, "warehouse_capacity": 0.65},
            "MSFT": {"server_count": 0.75, "parking_volume": 0.6},
            "GOOGL": {"data_center_count": 0.8, "storage_floors": 0.7}
        }

    def get_oil_inventory(self, symbol: str) -> float:
        """Get oil inventory data (proxy for energy stocks)"""
        if symbol in self.data_map:
            return self.data_map[symbol].get('oil_tanks', 0.5)
        return 0.5

    def get_warehouse_utilization(self, symbol: str) -> float:
        """Get warehouse utilization data"""
        if symbol in self.data_map:
            return self.data_map[symbol].get('warehouse_capacity', 0.5)
        return 0.5

    def get_agricultural_yield(self, symbol: str, region: str = None) -> float:
        """Get agricultural yield estimates"""
        # Mock implementation
        return np.random.uniform(0.7, 1.3)

    def get_container_throughput(self, symbol: str, port: str = None) -> float:
        """Get container throughput data"""
        return np.random.uniform(0.5, 1.5)


class CreditCardDataProvider:
    """Consumer spending panel data provider"""
    def __init__(self):
        self.spending_patterns = {
            "AAPL": {"consumer": 0.8, "retail": 0.75},
            "MSFT": {"enterprise": 0.7, "government": 0.65},
            "GOOGL": {"digital_services": 0.85, "advertising": 0.8}
        }

    def get_consumer_spending(self, symbol: str, category: str = "all") -> float:
        """Get consumer spending data"""
        if symbol in self.spending_patterns:
            return self.spending_patterns[symbol].get(category, 0.5)
        return 0.5

    def get_retail_spending(self, symbol: str, region: str = None) -> float:
        """Get retail spending data"""
        return np.random.uniform(0.7, 1.3)

    def get_economic_indicator(self, indicator: str = "spending") -> float:
        """Get broader economic indicators"""
        indicators = {
            "spending": 0.8,
            "inflation": 0.5,
            "employment": 0.7
        }
        return indicators.get(indicator, 0.5)


class LogisticsDataProvider:
    """Supply chain and logistics data provider"""
    def __init__(self):
        self.shipping_data = {
            "AAPL": {"global_routes": 0.75, "domestic_routes": 0.8},
            "MSFT": {"cloud_routes": 0.7, "data_routes": 0.75},
            "GOOGL": {"search_routes": 0.8, "map_routes": 0.7}
        }

    def get_ais_signal(self, region: str = "global") -> float:
        """Get AIS shipping data"""
        return np.random.uniform(0.6, 1.4)

    def get_truck_gps_velocity(self, symbol: str) -> float:
        """Get truck GPS velocity data"""
        if symbol in self.shipping_data:
            return self.shipping_data[symbol].get('global_routes', 0.7)
        return 0.7

    def get_container_storage(self, port: str = None) -> float:
        """Get container storage levels"""
        return np.random.uniform(0.5, 1.5)

    def get_last_mile_velocity(self) -> float:
        """Get last-mile delivery velocity"""
        return np.random.uniform(0.7, 1.3)


class AppActivityDataProvider:
    """App activity and download data provider"""
    def __init__(self):
        self.app_data = {
            "AAPL": {"ios_store": 0.8, "app_usage": 0.75},
            "MSFT": {"office_usage": 0.7, "azure_usage": 0.8},
            "GOOGL": {"android_store": 0.85, "search_usage": 0.8}
        }

    def get_app_downloads(self, symbol: str, platform: str = None) -> float:
        """Get app download volume data"""
        if symbol in self.app_data:
            return self.app_data[symbol].get(platform, 0.5)
        return 0.5

    def get_active_users(self, symbol: str) -> float:
        """Get active user metrics"""
        if symbol in self.app_data:
            return self.app_data[symbol].get('app_usage', 0.5)
        return 0.5

    def get_user_retention(self, symbol: str) -> float:
        """Get user retention rates"""
        return np.random.uniform(0.6, 0.9)


class JobMarketDataProvider:
    """Job posting and hiring data provider"""
    def __init__(self):
        self.hiring_data = {
            "AAPL": {"tech_roles": 0.75, "sales_roles": 0.7},
            "MSFT": {"dev_roles": 0.8, "management_roles": 0.65},
            "GOOGL": {"research_roles": 0.85, "engineer_roles": 0.8}
        }

    def get_job_postings(self, symbol: str, role_category: str = None) -> float:
        """Get job posting volume data"""
        if symbol in self.hiring_data:
            return self.hiring_data[symbol].get(role_category, 0.5)
        return 0.5

    def get_employee_applications(self, symbol: str) -> float:
        """Get employee applications count"""
        if symbol in self.hiring_data:
            return self.hiring_data[symbol].get('tech_roles', 0.5)
        return 0.5

    def get_salary_trends(self, symbol: str, role: str = None) -> float:
        """Get salary trend data"""
        return np.random.uniform(0.7, 1.3)

    def get_recruiting_efficiency(self, symbol: str) -> float:
        """Get recruiting efficiency metrics"""
        return np.random.uniform(0.6, 0.95)


class AlternativeDataPipeline:
    """Pipeline for processing alternative data into alpha signals"""
    def __init__(self):
        self.satellite = SatelliteDataProvider()
        self.credit = CreditCardDataProvider()
        self.logistics = LogisticsDataProvider()
        self.apps = AppActivityDataProvider()
        self.jobs = JobMarketDataProvider()

    def generate_alt_data_signal(self, symbol: str, timestamp: datetime) -> Dict:
        """Generate comprehensive alternative data signal"""
        data_points = []

        # Satellite data
        oil_inv = self.satellite.get_oil_inventory(symbol)
        warehouse = self.satellite.get_warehouse_utilization(symbol)
        data_points.append(("satellite_oil", oil_inv, "SAT_OIL"))

        # Credit data
        consumer_spending = self.credit.get_consumer_spending(symbol)
        retail_spending = self.credit.get_retail_spending(symbol)
        data_points.append(("credit_consumer", consumer_spending, "CRED_CONS"))

        # Logistics data
        ais_signal = self.logistics.get_ais_signal()
        container_storage = self.logistics.get_container_storage()
        data_points.append(("logistics_ais", ais_signal, "LOG_AIS"))

        # App data
        app_downloads = self.apps.get_app_downloads(symbol)
        active_users = self.apps.get_active_users(symbol)
        data_points.append(("app_downloads", app_downloads, "APP_DL"))

        # Job market data
        job_postings = self.jobs.get_job_postings(symbol)
        applications = self.jobs.get_employee_applications(symbol)
        data_points.append(("job_postings", job_postings, "JOB_POS"))

        # Calculate composite signal
        signal_score = sum(dp[1] for dp in data_points) / len(data_points)

        # Determine signal direction
        signal = "bullish" if signal_score > 1.0 else "bearish" if signal_score < 1.0 else "neutral"

        return {
            "symbol": symbol,
            "timestamp": timestamp,
            "signal": signal,
            "signal_score": signal_score,
            "components": data_points,
            "quality": min(1.0, max(0.0, signal_score))
        }

    def get_time_series_alt_data(self, symbol: str, days: int = 30) -> pd.DataFrame:
        """Get time series of alternative data"""
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        data = []

        for date in dates:
            signal = self.generate_alt_data_signal(symbol, date)
            data.append({
                "timestamp": date,
                "signal_score": signal['signal_score'],
                "signal_direction": signal['signal'],
                "components": str(signal['components'])
            })

        return pd.DataFrame(data)

    def calculate_alpha_from_alt_data(self, alt_data: pd.DataFrame) -> Dict:
        """Calculate alpha signal from alternative data"""
        if len(alt_data) == 0:
            return {}

        # Calculate moving average
        alt_data['ma7'] = alt_data['signal_score'].rolling(7).mean()
        alt_data['ma30'] = alt_data['signal_score'].rolling(30).mean()

        # Calculate momentum
        alt_data['momentum'] = alt_data['signal_score'].pct_change(7)

        # Determine crossover signals
        alt_data['signal'] = 0
        alt_data.loc[alt_data['ma7'] > alt_data['ma30'], 'signal'] = 1
        alt_data.loc[alt_data['ma7'] < alt_data['ma30'], 'signal'] = -1

        # Calculate signal strength
        alt_data['strength'] = (alt_data['ma7'] - alt_data['ma30']) / alt_data['ma30']

        return {
            "latest_signal": alt_data['signal'].iloc[-1],
            "latest_strength": alt_data['strength'].iloc[-1],
            "avg_signal_score": alt_data['signal_score'].mean(),
            "signal_frequency": (alt_data['signal'] != 0).sum() / len(alt_data)
        }


class AlternativeDataAggregator:
    """Aggregates alternative data from multiple sources"""
    def __init__(self):
        self.sources = [
            ("satellite", SatelliteDataProvider()),
            ("credit", CreditCardDataProvider()),
            ("logistics", LogisticsDataProvider()),
            ("apps", AppActivityDataProvider()),
            ("jobs", JobMarketDataProvider())
        ]

    def get_alt_data_for_symbol(self, symbol: str, data_types: List[str] = None) -> Dict:
        """Get all relevant alternative data for a symbol"""
        if data_types is None:
            data_types = [source for source, _ in self.sources]

        result = {"symbol": symbol, "timestamp": datetime.now(), "data": {}}

        for data_type, provider in self.sources:
            if data_type in data_types:
                try:
                    if data_type == "satellite":
                        result['data']['satellite'] = {
                            'oil_inventory': provider.get_oil_inventory(symbol),
                            'warehouse_utilization': provider.get_warehouse_utilization(symbol)
                        }
                    elif data_type == "credit":
                        result['data']['credit'] = {
                            'consumer_spending': provider.get_consumer_spending(symbol),
                            'retail_spending': provider.get_retail_spending(symbol)
                        }
                    elif data_type == "logistics":
                        result['data']['logistics'] = {
                            'ais_signal': provider.get_ais_signal(),
                            'container_storage': provider.get_container_storage()
                        }
                    elif data_type == "apps":
                        result['data']['apps'] = {
                            'app_downloads': provider.get_app_downloads(symbol),
                            'active_users': provider.get_active_users(symbol)
                        }
                    elif data_type == "jobs":
                        result['data']['jobs'] = {
                            'job_postings': provider.get_job_postings(symbol),
                            'employee_applications': provider.get_employee_applications(symbol)
                        }
                except Exception as e:
                    print(f"Error getting {data_type} data: {e}")

        return result

    def calculate_alt_data_risk_factor(self, alt_data: Dict, symbol: str) -> float:
        """Calculate alternative data risk factor"""
        data = alt_data.get('data', {})

        # Calculate data quality score
        quality_scores = []
        for key, values in data.items():
            if isinstance(values, dict):
                for value in values.values():
                    quality_scores.append(max(0, min(1, value)))

        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.5

        # Calculate data richness factor
        data_richness = len(data) / len(self.sources)

        # Risk factor based on data quality
        risk_factor = 1.0 - avg_quality * data_richness

        return risk_factor

    def get_alt_data_summary(self, symbol: str) -> pd.DataFrame:
        """Get summary of all alternative data for a symbol"""
        summary = []

        for source_name, provider in self.sources:
            try:
                if source_name == "satellite":
                    oil = provider.get_oil_inventory(symbol)
                    warehouse = provider.get_warehouse_utilization(symbol)
                    summary.append({
                        'source': 'satellite',
                        'metric': 'oil_inventory',
                        'value': oil,
                        'score': min(1.0, max(0.0, oil))
                    })
                    summary.append({
                        'source': 'satellite',
                        'metric': 'warehouse_utilization',
                        'value': warehouse,
                        'score': min(1.0, max(0.0, warehouse))
                    })
                elif source_name == "credit":
                    consumer = provider.get_consumer_spending(symbol)
                    retail = provider.get_retail_spending(symbol)
                    summary.append({
                        'source': 'credit',
                        'metric': 'consumer_spending',
                        'value': consumer,
                        'score': min(1.0, max(0.0, consumer))
                    })
                    summary.append({
                        'source': 'credit',
                        'metric': 'retail_spending',
                        'value': retail,
                        'score': min(1.0, max(0.0, retail))
                    })
                elif source_name == "logistics":
                    ais = provider.get_ais_signal()
                    container = provider.get_container_storage()
                    summary.append({
                        'source': 'logistics',
                        'metric': 'ais_signal',
                        'value': ais,
                        'score': min(1.0, max(0.0, ais))
                    })
                    summary.append({
                        'source': 'logistics',
                        'metric': 'container_storage',
                        'value': container,
                        'score': min(1.0, max(0.0, container))
                    })
                elif source_name == "apps":
                    downloads = provider.get_app_downloads(symbol)
                    users = provider.get_active_users(symbol)
                    summary.append({
                        'source': 'apps',
                        'metric': 'app_downloads',
                        'value': downloads,
                        'score': min(1.0, max(0.0, downloads))
                    })
                    summary.append({
                        'source': 'apps',
                        'metric': 'active_users',
                        'value': users,
                        'score': min(1.0, max(0.0, users))
                    })
                elif source_name == "jobs":
                    jobs = provider.get_job_postings(symbol)
                    applications = provider.get_employee_applications(symbol)
                    summary.append({
                        'source': 'jobs',
                        'metric': 'job_postings',
                        'value': jobs,
                        'score': min(1.0, max(0.0, jobs))
                    })
                    summary.append({
                        'source': 'jobs',
                        'metric': 'employee_applications',
                        'value': applications,
                        'score': min(1.0, max(0.0, applications))
                    })
            except Exception as e:
                print(f"Error processing {source_name}: {e}")

        return pd.DataFrame(summary)
