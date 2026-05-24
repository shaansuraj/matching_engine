"""
Market Data Generation - BBO Updates and Depth Streaming
"""

from decimal import Decimal
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class BBOUpdate:
    """Best Bid/Offer update message."""
    symbol: str
    best_bid: Optional[Decimal]
    best_ask: Optional[Decimal]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "bbo",
            "symbol": self.symbol,
            "best_bid": str(self.best_bid) if self.best_bid else None,
            "best_ask": str(self.best_ask) if self.best_ask else None,
            "spread": str(self.best_ask - self.best_bid) if self.best_bid and self.best_ask else None,
            "timestamp": self.timestamp.isoformat() + "Z"
        }


@dataclass  
class DepthUpdate:
    """Order book depth update message."""
    symbol: str
    bids: List[List[str]]
    asks: List[List[str]]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "orderbook_update", 
            "symbol": self.symbol,
            "bids": self.bids,
            "asks": self.asks,
            "timestamp": self.timestamp.isoformat() + "Z"
        }


class MarketDataGenerator:
    """Generates market data updates from order book changes."""
    
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.last_bbo = (None, None)
        
    def generate_bbo_update(self, best_bid: Optional[Decimal], best_ask: Optional[Decimal]) -> Optional[BBOUpdate]:
        """Generate BBO update if prices changed."""
        if (best_bid, best_ask) != self.last_bbo:
            self.last_bbo = (best_bid, best_ask)
            return BBOUpdate(
                symbol=self.symbol,
                best_bid=best_bid,
                best_ask=best_ask,
                timestamp=datetime.now(timezone.utc)
            )
        return None
    
    def generate_depth_update(self, depth_data: Dict[str, List[List[str]]]) -> DepthUpdate:
        """Generate L2 depth update."""
        return DepthUpdate(
            symbol=self.symbol,
            bids=depth_data["bids"],
            asks=depth_data["asks"], 
            timestamp=datetime.now(timezone.utc)
        )
