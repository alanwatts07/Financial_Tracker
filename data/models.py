"""
Data models for the Finviz Tracker database
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class SectorSnapshot:
    """Sector performance snapshot"""
    id: Optional[int]
    name: str
    performance_1d: Optional[float]
    performance_1w: Optional[float]
    performance_1m: Optional[float]
    performance_3m: Optional[float]
    performance_6m: Optional[float]
    performance_1y: Optional[float]
    performance_ytd: Optional[float]
    timestamp: datetime

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'performance_1d': self.performance_1d,
            'performance_1w': self.performance_1w,
            'performance_1m': self.performance_1m,
            'performance_3m': self.performance_3m,
            'performance_6m': self.performance_6m,
            'performance_1y': self.performance_1y,
            'performance_ytd': self.performance_ytd,
            'timestamp': self.timestamp
        }


@dataclass
class StockSnapshot:
    """Stock data snapshot"""
    id: Optional[int]
    ticker: str
    company: str
    sector: str
    industry: str
    country: Optional[str]
    market_cap: Optional[str]
    pe_ratio: Optional[str]
    price: Optional[float]
    change_pct: Optional[float]
    volume: Optional[int]
    mover_type: str  # 'gainers', 'losers', 'active', 'unusual'
    timestamp: datetime

    def to_dict(self):
        return {
            'id': self.id,
            'ticker': self.ticker,
            'company': self.company,
            'sector': self.sector,
            'industry': self.industry,
            'country': self.country,
            'market_cap': self.market_cap,
            'pe_ratio': self.pe_ratio,
            'price': self.price,
            'change_pct': self.change_pct,
            'volume': self.volume,
            'mover_type': self.mover_type,
            'timestamp': self.timestamp
        }


@dataclass
class MarketSummary:
    """Daily market summary"""
    id: Optional[int]
    date: datetime
    sectors_up: int
    sectors_down: int
    strongest_sector: str
    strongest_performance: float
    weakest_sector: str
    weakest_performance: float
    avg_sector_performance: float
    total_gainers: int
    total_losers: int
    total_unusual_volume: int
    total_most_active: int
    timestamp: datetime

    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date,
            'sectors_up': self.sectors_up,
            'sectors_down': self.sectors_down,
            'strongest_sector': self.strongest_sector,
            'strongest_performance': self.strongest_performance,
            'weakest_sector': self.weakest_sector,
            'weakest_performance': self.weakest_performance,
            'avg_sector_performance': self.avg_sector_performance,
            'total_gainers': self.total_gainers,
            'total_losers': self.total_losers,
            'total_unusual_volume': self.total_unusual_volume,
            'total_most_active': self.total_most_active,
            'timestamp': self.timestamp
        }
