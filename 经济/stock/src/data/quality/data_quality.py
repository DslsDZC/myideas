"""
Data Synchronization and Quality Assurance Engine
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import json


@dataclass
class DataQualityCheck:
    """Result of a data quality check"""
    check_type: str
    passed: bool
    severity: str
    message: str
    details: Dict

    def to_dict(self):
        return {
            "check_type": self.check_type,
            "passed": self.passed,
            "severity": self.severity,
            "message": self.message,
            "details": self.details
        }


@dataclass
class DataAlignmentResult:
    """Result of data alignment operation"""
    aligned_data: pd.DataFrame
    missing_values: Dict[str, int]
    quality_score: float
    warnings: List[str]

    def to_dict(self):
        return {
            "missing_values": self.missing_values,
            "quality_score": self.quality_score,
            "warnings": self.warnings
        }


class DataTimeSync:
    """Time synchronization and alignment engine"""

    def __init__(self, timezone: str = 'UTC'):
        self.timezone = timezone
        self.time_columns = ['timestamp', 'trade_time', 'update_time', 'report_date']

    def align_data_to_timestamps(self, dataframes: Dict[str, pd.DataFrame],
                               target_timestamps: pd.DatetimeIndex,
                               fill_method: str = 'ffill') -> DataAlignmentResult:
        """
        Align multiple dataframes to common timestamps

        Args:
            dataframes: Dictionary of dataframes to align
            target_timestamps: Target timestamp index
            fill_method: Method for filling missing values

        Returns:
            Aligned dataframes with metadata
        """
        aligned_data = {}
        missing_values = {}
        warnings = []

        for name, df in dataframes.items():
            if len(df) == 0:
                warnings.append(f"No data for {name}")
                continue

            # Ensure timestamp column exists
            if 'timestamp' not in df.columns:
                df['timestamp'] = pd.date_range(
                    start=df.index.min(),
                    periods=len(df),
                    freq='1D'
                )

            # Convert to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            # Sort by timestamp
            df = df.sort_values('timestamp').reset_index(drop=True)

            # Create time series
            df_indexed = df.set_index('timestamp')

            # Reindex to target timestamps
            try:
                aligned = df_indexed.reindex(target_timestamps)

                # Fill missing values
                if fill_method == 'ffill':
                    aligned = aligned.ffill()
                elif fill_method == 'bfill':
                    aligned = aligned.bfill()
                elif fill_method == 'interpolate':
                    aligned = aligned.interpolate(method='time')
                elif fill_method == 'zero':
                    aligned = aligned.fillna(0)

                # Record missing values
                missing = aligned.isna().sum()
                missing_values[name] = int(missing.sum())

                # Quality score based on missingness
                total_cells = aligned.size
                missing_cells = aligned.isna().sum().sum()
                quality_score = 1.0 - (missing_cells / total_cells)

                aligned_data[name] = aligned

            except Exception as e:
                warnings.append(f"Error aligning {name}: {e}")
                quality_score = 0.0

        result = DataAlignmentResult(
            aligned_data=aligned_data,
            missing_values=missing_values,
            quality_score=quality_score if aligned_data else 0.0,
            warnings=warnings
        )

        return result

    def align_with_session_gaps(self, data: pd.DataFrame, session_start: datetime,
                               session_end: datetime, frequency: str = '5min') -> pd.DataFrame:
        """
        Align data accounting for trading session gaps

        Args:
            data: Raw data with timestamps
            session_start: Market session start
            session_end: Market session end
            frequency: Output frequency

        Returns:
            Aligned data with filled session gaps
        """
        data['timestamp'] = pd.to_datetime(data['timestamp'])
        data = data.set_index('timestamp')

        # Create complete time series for session
        complete_index = pd.date_range(
            start=session_start,
            end=session_end,
            freq=frequency
        )

        # Reindex and fill
        aligned = data.reindex(complete_index)

        # Forward fill and interpolate
        aligned = aligned.ffill().interpolate(method='time')

        return aligned

    def detect_time_drift(self, df1: pd.DataFrame, df2: pd.DataFrame,
                         col1: str = 'timestamp', col2: str = 'timestamp') -> Dict:
        """Detect time drift between two datasets"""
        df1 = df1.copy()
        df2 = df2.copy()

        if col1 in df1.columns:
            df1[col1] = pd.to_datetime(df1[col1])

        if col2 in df2.columns:
            df2[col2] = pd.to_datetime(df2[col2])

        # Calculate time differences
        diff_stats = {}

        if len(df1) > 0 and len(df2) > 0:
            # Get common timestamps
            common = pd.merge(
                df1[[col1]],
                df2[[col2]],
                left_on=col1, right_on=col2,
                how='inner'
            )

            if len(common) > 0:
                diff_stats['mean_diff_minutes'] = (common[col1] - common[col2]).mean().total_seconds() / 60
                diff_stats['max_diff_minutes'] = (common[col1] - common[col2]).max().total_seconds() / 60
                diff_stats['min_diff_minutes'] = (common[col1] - common[col2]).min().total_seconds() / 60
                diff_stats['std_diff_minutes'] = (common[col1] - common[col2]).std().total_seconds() / 60
                diff_stats['time_drift_status'] = 'ok' if abs(diff_stats['mean_diff_minutes']) < 1 else 'detected'
            else:
                diff_stats['error'] = 'No common timestamps found'
        else:
            diff_stats['error'] = 'Insufficient data for comparison'

        return diff_stats

    def fill_missing_with_proxy(self, data: pd.DataFrame, missing_col: str,
                               proxy_col: str, method: str = 'linear') -> pd.DataFrame:
        """
        Fill missing values using proxy column

        Args:
            data: Dataframe with missing values
            missing_col: Column to fill
            proxy_col: Column to use as proxy
            method: Filling method

        Returns:
            Dataframe with filled values
        """
        data = data.copy()

        # Create filled version
        filled = data.copy()

        if method == 'linear':
            # Linear interpolation using proxy
            filled[missing_col] = data[missing_col].interpolate(method='linear', limit_direction='both')
            filled[missing_col] = filled[missing_col].fillna(data[proxy_col] * 0.7)  # Weighted proxy

        elif method == 'forward_fill':
            # Forward fill with proxy backup
            filled[missing_col] = data[missing_col].ffill()
            filled[missing_col] = filled[missing_col].fillna(data[proxy_col] * 0.7)

        elif method == 'backward_fill':
            # Backward fill with proxy backup
            filled[missing_col] = data[missing_col].bfill()
            filled[missing_col] = filled[missing_col].fillna(data[proxy_col] * 0.7)

        return filled


class DataQualityAuditor:
    """Comprehensive data quality auditing system"""

    def __init__(self):
        self.quality_checks = []

    def run_comprehensive_audit(self, df: pd.DataFrame, data_source: str) -> List[DataQualityCheck]:
        """Run comprehensive data quality audit"""
        checks = []

        # Basic checks
        checks.extend(self._check_data_completeness(df, data_source))
        checks.extend(self._check_data_consistency(df, data_source))
        checks.extend(self._check_data_range(df, data_source))
        checks.extend(self._check_data_outliers(df, data_source))

        # Financial data specific checks
        if self._has_financial_data(df):
            checks.extend(self._check_financial_ratios(df, data_source))
            checks.extend(self._check_earnings_stability(df, data_source))

        # Tick data specific checks
        if self._has_tick_data(df):
            checks.extend(self._check_tick_consistency(df, data_source))

        self.quality_checks = checks
        return checks

    def _check_data_completeness(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Check data completeness"""
        checks = []

        # Missing values
        missing = df.isna().sum()
        total_cells = df.size
        missing_cells = missing.sum()
        missing_pct = (missing_cells / total_cells) * 100

        passed = missing_pct < 5
        severity = "warning" if missing_pct > 1 else "error" if missing_pct > 5 else "info"

        checks.append(DataQualityCheck(
            check_type="completeness",
            passed=passed,
            severity=severity,
            message=f"Missing values: {missing_pct:.2f}%",
            details={"missing_by_column": dict(missing[missing > 0])}
        ))

        # Date range
        if 'timestamp' in df.columns:
            timestamps = pd.to_datetime(df['timestamp'])
            date_range = (timestamps.max() - timestamps.min()).days
            avg_frequency = len(df) / date_range if date_range > 0 else 0

            passed = avg_frequency > 0.5  # At least daily data
            severity = "error" if avg_frequency < 0.1 else "warning"

            checks.append(DataQualityCheck(
                check_type="date_range",
                passed=passed,
                severity=severity,
                message=f"Data covers {date_range} days with {avg_frequency:.2f} entries/day",
                details={"start": timestamps.min().date(), "end": timestamps.max().date()}
            ))

        return checks

    def _check_data_consistency(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Check data consistency"""
        checks = []

        # Price series consistency
        price_cols = ['close', 'price', 'trade_price']
        price_found = [col for col in df.columns if col in price_cols]

        if price_found:
            price_col = price_found[0]
            prices = df[price_col]

            # Check for negative prices
            if prices.min() < 0:
                checks.append(DataQualityCheck(
                    check_type="negative_price",
                    passed=False,
                    severity="error",
                    message=f"Negative prices detected",
                    details={"min_price": prices.min()}
                ))

            # Check for non-positive prices
            if (prices <= 0).any():
                checks.append(DataQualityCheck(
                    check_type="zero_price",
                    passed=False,
                    severity="error",
                    message=f"Zero or negative prices detected",
                    details={"zero_count": (prices <= 0).sum()}
                ))

        # Volume consistency
        volume_cols = ['volume', 'size', 'traded_volume']
        volume_found = [col for col in df.columns if col in volume_cols]

        if volume_found:
            volume_col = volume_found[0]
            volumes = df[volume_col]

            if volumes.min() < 0:
                checks.append(DataQualityCheck(
                    check_type="negative_volume",
                    passed=False,
                    severity="error",
                    message=f"Negative volumes detected",
                    details={"min_volume": volumes.min()}
                ))

        return checks

    def _check_data_range(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Check data range constraints"""
        checks = []

        # Price range checks
        price_cols = ['close', 'price', 'high', 'low', 'trade_price']
        price_found = [col for col in df.columns if col in price_cols]

        if price_found:
            for price_col in price_found[:2]:  # Check first two price columns
                prices = df[price_col].dropna()

                if len(prices) > 0:
                    min_price = prices.min()
                    max_price = prices.max()

                    # Check if range is reasonable
                    if min_price <= 0 or max_price <= 0:
                        checks.append(DataQualityCheck(
                            check_type="price_range",
                            passed=False,
                            severity="error",
                            message=f"Invalid price range: ${min_price:.2f} to ${max_price:.2f}",
                            details={"min": min_price, "max": max_price}
                        ))

                    # Check for extreme price spikes
                    price_pct_change = prices.pct_change()
                    if (abs(price_pct_change) > 10).any():
                        spike_count = (abs(price_pct_change) > 10).sum()
                        checks.append(DataQualityCheck(
                            check_type="price_spike",
                            passed=False,
                            severity="warning",
                            message=f"{spike_count} extreme price spikes (>10%) detected",
                            details={"spike_count": spike_count}
                        ))

        return checks

    def _check_data_outliers(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Detect and flag outliers"""
        checks = []

        # Outlier detection using IQR
        for col in df.select_dtypes(include=[np.number]).columns:
            if col in ['timestamp', 'symbol']:
                continue

            data = df[col].dropna()

            if len(data) < 10:
                continue

            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1

            lower_bound = Q1 - 3 * IQR
            upper_bound = Q3 + 3 * IQR

            outliers = ((data < lower_bound) | (data > upper_bound)).sum()

            if outliers > 0:
                pct_outliers = (outliers / len(data)) * 100

                severity = "error" if pct_outliers > 5 else "warning"

                checks.append(DataQualityCheck(
                    check_type="outlier_detection",
                    passed=False,
                    severity=severity,
                    message=f"{outliers} outliers detected ({pct_outliers:.2f}%) in column {col}",
                    details={"column": col, "outlier_count": outliers, "boundaries": {
                        "lower": lower_bound, "upper": upper_bound
                    }}
                ))

        return checks

    def _has_financial_data(self, df: pd.DataFrame) -> bool:
        """Check if data contains financial metrics"""
        financial_cols = ['pe', 'pb', 'roe', 'eps', 'revenue', 'earnings']
        return any(col in df.columns for col in financial_cols)

    def _check_financial_ratios(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Check financial ratio consistency"""
        checks = []

        # PE ratio check
        if 'pe' in df.columns:
            pe = df['pe'].dropna()

            if (pe <= 0).any():
                checks.append(DataQualityCheck(
                    check_type="pe_ratio",
                    passed=False,
                    severity="error",
                    message="Invalid PE ratios (non-positive)",
                    details={"invalid_count": (pe <= 0).sum()}
                ))

            # PE outliers
            if len(pe) > 0:
                pe_pct_change = pe.pct_change()
                if (abs(pe_pct_change) > 5).any():
                    checks.append(DataQualityCheck(
                        check_type="pe_volatility",
                        passed=True,  # Still valid but check
                        severity="warning",
                        message="PE ratio shows high volatility",
                        details={"high_volatility_count": (abs(pe_pct_change) > 5).sum()}
                    ))

        return checks

    def _has_tick_data(self, df: pd.DataFrame) -> bool:
        """Check if data contains tick-level information"""
        tick_cols = ['price', 'size', 'trade_price', 'bid', 'ask', 'trade_condition']
        return any(col in df.columns for col in tick_cols)

    def _check_tick_consistency(self, df: pd.DataFrame, source: str) -> List[DataQualityCheck]:
        """Check tick data consistency"""
        checks = []

        # Check bid-ask spread consistency
        if 'bid' in df.columns and 'ask' in df.columns:
            bid_ask = df[['bid', 'ask']].dropna()
            spreads = bid_ask['ask'] - bid_ask['bid']

            if (spreads <= 0).any():
                checks.append(DataQualityCheck(
                    check_type="bid_ask_spread",
                    passed=False,
                    severity="error",
                    message="Invalid bid-ask spreads (non-positive)",
                    details={"invalid_count": (spreads <= 0).sum()}
                ))

        return checks

    def get_quality_score(self) -> float:
        """Calculate overall quality score"""
        if not self.quality_checks:
            return 0.0

        # Higher severity = lower score
        severity_scores = {"info": 1.0, "warning": 0.8, "error": 0.5}
        scores = [severity_scores.get(check.severity, 1.0) for check in self.quality_checks]

        return sum(scores) / len(scores) if scores else 0.0

    def generate_quality_report(self) -> str:
        """Generate human-readable quality report"""
        score = self.get_quality_score()
        passed = sum(1 for check in self.quality_checks if check.passed)
        total = len(self.quality_checks)

        report = f"""
=== Data Quality Audit Report ===
Overall Score: {score:.2f}/{1.0}
Passed Checks: {passed}/{total}
Total Issues: {total - passed}

Detailed Findings:
"""

        for check in self.quality_checks:
            report += f"\n[{check.check_type}] {check.message}\n"
            report += f"  Status: {'PASS' if check.passed else 'FAIL'}\n"
            report += f"  Severity: {check.severity}\n"

        return report


class DataAlignmentEngine:
    """Main engine for handling data alignment and quality"""

    def __init__(self, timezone: str = 'UTC'):
        self.sync = DataTimeSync(timezone)
        self.auditor = DataQualityAuditor()

    def process_aligned_dataset(self, datasets: Dict[str, pd.DataFrame],
                               target_date: datetime = None) -> DataAlignmentResult:
        """Process and align dataset with quality checks"""
        if target_date is None:
            target_date = datetime.now()

        # Set target timestamps
        start_date = target_date - pd.Timedelta(days=7)
        end_date = target_date

        target_timestamps = pd.date_range(start=start_date, end=end_date, freq='1D')

        # Align data
        alignment_result = self.sync.align_data_to_timestamps(
            datasets,
            target_timestamps,
            fill_method='ffill'
        )

        # Run quality audit on each aligned dataset
        for name, aligned_df in alignment_result.aligned_data.items():
            audit = self.auditor.run_comprehensive_audit(aligned_df, name)
            quality_score = self.auditor.get_quality_score()

            print(f"{name} Quality Score: {quality_score:.2f}")
            if quality_score < 0.8:
                print(f"Quality Issues Found: {len(audit)}")

        return alignment_result

    def repair_data_issues(self, df: pd.DataFrame, data_source: str) -> pd.DataFrame:
        """Attempt to repair identified data issues"""
        repaired = df.copy()

        # Run audit to find issues
        issues = self.auditor.run_comprehensive_audit(df, data_source)

        # Apply repairs based on issues
        for check in issues:
            if check.check_type == "completeness" and check.passed:
                # Fill missing values
                repaired = repaired.fillna(method='ffill').fillna(method='bfill')

            elif check.check_type == "price_range":
                # Fix negative prices
                if 'close' in repaired.columns:
                    repaired.loc[repaired['close'] < 0, 'close'] = 0.01

            elif check.check_type == "negative_volume":
                # Fix negative volumes
                if 'volume' in repaired.columns:
                    repaired.loc[repaired['volume'] < 0, 'volume'] = 0

        return repaired
