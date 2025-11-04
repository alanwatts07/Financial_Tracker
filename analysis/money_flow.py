"""
Money Flow Analysis Engine
Analyzes sector rotations, money flows, and market patterns
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import sys
sys.path.append('..')
from data.database import FinvizDatabase
from config import UNUSUAL_VOLUME_THRESHOLD, SECTOR_MOVE_ALERT_THRESHOLD, MOMENTUM_PERIODS

logger = logging.getLogger(__name__)


class MoneyFlowAnalyzer:
    """Analyzes money flow patterns in market data"""

    def __init__(self, db: FinvizDatabase = None):
        """
        Initialize analyzer

        Args:
            db: FinvizDatabase instance (creates new one if None)
        """
        self.db = db or FinvizDatabase()
        self._owns_db = db is None

    def analyze_sector_rotation(self, days: int = 5) -> Dict:
        """
        Analyze sector rotation patterns

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with rotation analysis
        """
        try:
            logger.info(f"Analyzing sector rotation over {days} days")

            # Get latest sector data
            latest = self.db.get_latest_sector_data()

            if latest.empty:
                logger.warning("No sector data available")
                return {}

            # Identify hot and cold sectors
            hot_sectors = latest[latest['performance_1d'] > SECTOR_MOVE_ALERT_THRESHOLD]
            cold_sectors = latest[latest['performance_1d'] < -SECTOR_MOVE_ALERT_THRESHOLD]

            # Calculate momentum for each sector
            sector_momentum = {}
            for _, sector in latest.iterrows():
                sector_name = sector['name']
                history = self.db.get_sector_history(sector_name, days)

                if not history.empty and 'performance_1d' in history.columns:
                    # Calculate momentum as consecutive positive/negative days
                    daily_changes = history['performance_1d'].values
                    momentum = self._calculate_momentum(daily_changes)
                    sector_momentum[sector_name] = momentum

            # Determine rotation pattern
            rotation_pattern = self._identify_rotation_pattern(latest)

            analysis = {
                'timestamp': datetime.now(),
                'analysis_period_days': days,
                'hot_sectors': hot_sectors[['name', 'performance_1d']].to_dict('records') if not hot_sectors.empty else [],
                'cold_sectors': cold_sectors[['name', 'performance_1d']].to_dict('records') if not cold_sectors.empty else [],
                'sector_momentum': sector_momentum,
                'rotation_pattern': rotation_pattern,
                'market_breadth': {
                    'sectors_advancing': len(latest[latest['performance_1d'] > 0]),
                    'sectors_declining': len(latest[latest['performance_1d'] < 0]),
                    'advance_decline_ratio': len(latest[latest['performance_1d'] > 0]) / len(latest) if len(latest) > 0 else 0
                }
            }

            return analysis

        except Exception as e:
            logger.error(f"Error analyzing sector rotation: {e}")
            return {}

    def _calculate_momentum(self, values: np.ndarray) -> Dict:
        """Calculate momentum metrics"""
        try:
            momentum = {
                'trend': 'neutral',
                'strength': 0,
                'consecutive_days': 0
            }

            if len(values) == 0:
                return momentum

            # Calculate trend
            avg_change = np.mean(values)
            if avg_change > 0.5:
                momentum['trend'] = 'bullish'
            elif avg_change < -0.5:
                momentum['trend'] = 'bearish'

            # Calculate strength (0-100)
            momentum['strength'] = min(abs(avg_change) * 20, 100)

            # Calculate consecutive days
            consecutive = 0
            last_sign = np.sign(values[-1]) if len(values) > 0 else 0

            for val in reversed(values):
                if np.sign(val) == last_sign:
                    consecutive += 1
                else:
                    break

            momentum['consecutive_days'] = consecutive

            return momentum

        except Exception as e:
            logger.error(f"Error calculating momentum: {e}")
            return {'trend': 'neutral', 'strength': 0, 'consecutive_days': 0}

    def _identify_rotation_pattern(self, sector_data: pd.DataFrame) -> str:
        """
        Identify market rotation pattern

        Returns:
            String describing the rotation pattern
        """
        try:
            if sector_data.empty or 'performance_1d' not in sector_data.columns:
                return 'unknown'

            # Count sectors by performance
            strong_positive = len(sector_data[sector_data['performance_1d'] > 1.0])
            weak_positive = len(sector_data[(sector_data['performance_1d'] > 0) & (sector_data['performance_1d'] <= 1.0)])
            weak_negative = len(sector_data[(sector_data['performance_1d'] < 0) & (sector_data['performance_1d'] >= -1.0)])
            strong_negative = len(sector_data[sector_data['performance_1d'] < -1.0])

            total = len(sector_data)

            # Determine pattern
            if strong_positive > total * 0.6:
                return 'risk_on'  # Strong broad rally
            elif strong_negative > total * 0.6:
                return 'risk_off'  # Broad selloff
            elif strong_positive > total * 0.3 and strong_negative < total * 0.2:
                return 'selective_strength'  # Some sectors leading
            elif weak_positive > total * 0.5:
                return 'cautious_bullish'  # Modest gains
            elif weak_negative > total * 0.5:
                return 'cautious_bearish'  # Modest losses
            else:
                return 'mixed'  # No clear pattern

        except Exception as e:
            logger.error(f"Error identifying rotation pattern: {e}")
            return 'unknown'

    def detect_money_flow(self) -> Dict:
        """
        Detect where money is flowing based on volume and price action

        Returns:
            Dictionary with money flow analysis
        """
        try:
            logger.info("Detecting money flow patterns")

            # Get unusual volume stocks
            unusual_vol = self.db.get_latest_movers('unusual')

            if unusual_vol.empty:
                logger.warning("No unusual volume data available")
                return {}

            # Group by sector
            sector_flow = unusual_vol.groupby('sector').agg({
                'ticker': 'count',
                'volume': 'sum',
                'change_pct': 'mean'
            }).reset_index()

            sector_flow.columns = ['sector', 'stock_count', 'total_volume', 'avg_change']
            sector_flow = sector_flow.sort_values('total_volume', ascending=False)

            # Identify inflows and outflows
            inflows = sector_flow[sector_flow['avg_change'] > 0]
            outflows = sector_flow[sector_flow['avg_change'] < 0]

            # Get gainers and losers for additional context
            gainers = self.db.get_latest_movers('gainers', limit=50)
            losers = self.db.get_latest_movers('losers', limit=50)

            # Analyze by sector
            gainer_sectors = gainers.groupby('sector').size().to_dict() if not gainers.empty else {}
            loser_sectors = losers.groupby('sector').size().to_dict() if not losers.empty else {}

            analysis = {
                'timestamp': datetime.now(),
                'money_flowing_into': inflows[['sector', 'stock_count', 'total_volume', 'avg_change']].to_dict('records'),
                'money_flowing_out': outflows[['sector', 'stock_count', 'total_volume', 'avg_change']].to_dict('records'),
                'strongest_inflow_sector': inflows.iloc[0]['sector'] if not inflows.empty else None,
                'strongest_outflow_sector': outflows.iloc[0]['sector'] if not outflows.empty else None,
                'sectors_with_most_gainers': dict(sorted(gainer_sectors.items(), key=lambda x: x[1], reverse=True)[:5]),
                'sectors_with_most_losers': dict(sorted(loser_sectors.items(), key=lambda x: x[1], reverse=True)[:5]),
                'total_unusual_volume_stocks': len(unusual_vol)
            }

            return analysis

        except Exception as e:
            logger.error(f"Error detecting money flow: {e}")
            return {}

    def identify_unusual_activity(self) -> List[Dict]:
        """
        Identify unusual market activity worth attention

        Returns:
            List of alerts/notifications
        """
        try:
            logger.info("Identifying unusual activity")
            alerts = []

            # Check for unusual sector moves
            latest_sectors = self.db.get_latest_sector_data()

            if not latest_sectors.empty:
                for _, sector in latest_sectors.iterrows():
                    perf = sector.get('performance_1d', 0)
                    if abs(perf) > SECTOR_MOVE_ALERT_THRESHOLD:
                        alerts.append({
                            'type': 'sector_alert',
                            'severity': 'high' if abs(perf) > 3.0 else 'medium',
                            'sector': sector['name'],
                            'performance': perf,
                            'message': f"{sector['name']} moved {perf:+.2f}% today"
                        })

            # Check for concentrated unusual volume in a sector
            unusual_by_sector = self.db.get_unusual_volume_by_sector()

            if not unusual_by_sector.empty:
                for _, row in unusual_by_sector.iterrows():
                    if row['stock_count'] >= 5:  # 5+ stocks with unusual volume
                        alerts.append({
                            'type': 'volume_alert',
                            'severity': 'medium',
                            'sector': row['sector'],
                            'stock_count': row['stock_count'],
                            'message': f"Unusual volume detected in {row['stock_count']} {row['sector']} stocks"
                        })

            # Sort alerts by severity
            severity_order = {'high': 0, 'medium': 1, 'low': 2}
            alerts.sort(key=lambda x: severity_order.get(x.get('severity', 'low'), 3))

            return alerts

        except Exception as e:
            logger.error(f"Error identifying unusual activity: {e}")
            return []

    def generate_market_report(self) -> Dict:
        """
        Generate comprehensive market analysis report

        Returns:
            Dictionary with complete market analysis
        """
        try:
            logger.info("Generating market report")

            report = {
                'timestamp': datetime.now(),
                'sector_rotation': self.analyze_sector_rotation(),
                'money_flow': self.detect_money_flow(),
                'unusual_activity': self.identify_unusual_activity(),
                'market_summary': self._get_market_summary()
            }

            return report

        except Exception as e:
            logger.error(f"Error generating market report: {e}")
            return {}

    def _get_market_summary(self) -> Dict:
        """Get summary statistics for the market"""
        try:
            latest_sectors = self.db.get_latest_sector_data()

            if latest_sectors.empty:
                return {}

            summary = {
                'total_sectors_tracked': len(latest_sectors),
                'sectors_up': len(latest_sectors[latest_sectors['performance_1d'] > 0]),
                'sectors_down': len(latest_sectors[latest_sectors['performance_1d'] < 0]),
                'strongest_sector': None,
                'weakest_sector': None,
                'avg_sector_performance': latest_sectors['performance_1d'].mean()
            }

            if 'name' in latest_sectors.columns:
                max_idx = latest_sectors['performance_1d'].idxmax()
                min_idx = latest_sectors['performance_1d'].idxmin()

                summary['strongest_sector'] = {
                    'name': latest_sectors.loc[max_idx, 'name'],
                    'performance': latest_sectors.loc[max_idx, 'performance_1d']
                }
                summary['weakest_sector'] = {
                    'name': latest_sectors.loc[min_idx, 'name'],
                    'performance': latest_sectors.loc[min_idx, 'performance_1d']
                }

            return summary

        except Exception as e:
            logger.error(f"Error getting market summary: {e}")
            return {}

    def close(self):
        """Close database connection if we own it"""
        if self._owns_db and self.db:
            self.db.close()


def main():
    """Test money flow analyzer"""
    analyzer = MoneyFlowAnalyzer()

    print("\n" + "="*60)
    print("MONEY FLOW ANALYSIS TEST")
    print("="*60 + "\n")

    # Generate full market report
    report = analyzer.generate_market_report()

    print("\nMARKET SUMMARY:")
    print("-" * 60)
    for key, value in report.get('market_summary', {}).items():
        print(f"{key}: {value}")

    print("\n\nSECTOR ROTATION:")
    print("-" * 60)
    rotation = report.get('sector_rotation', {})
    print(f"Pattern: {rotation.get('rotation_pattern', 'unknown')}")
    print(f"\nHot Sectors: {len(rotation.get('hot_sectors', []))}")
    for sector in rotation.get('hot_sectors', [])[:5]:
        print(f"  - {sector}")

    print("\n\nMONEY FLOW:")
    print("-" * 60)
    flow = report.get('money_flow', {})
    print(f"Strongest Inflow: {flow.get('strongest_inflow_sector', 'N/A')}")
    print(f"Strongest Outflow: {flow.get('strongest_outflow_sector', 'N/A')}")

    print("\n\nALERTS:")
    print("-" * 60)
    for alert in report.get('unusual_activity', [])[:10]:
        print(f"[{alert.get('severity', 'unknown').upper()}] {alert.get('message', 'N/A')}")

    analyzer.close()


if __name__ == '__main__':
    main()
