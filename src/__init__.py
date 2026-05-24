__version__ = "1.0.0"
__author__ = "Suraj Sahu"
__license__ = "MIT"

# Core imports
from .order import Order, OrderType, OrderSide, OrderStatus
from .trade import Trade
from .order_book import OrderBook, PriceLevel
from .matching_engine import MatchingEngine
from .fee_model import FeeModel
from .market_data import MarketDataGenerator, BBOUpdate, DepthUpdate

__all__ = [
    "Order",
    "OrderType",
    "OrderSide",
    "OrderStatus",
    "Trade",
    "OrderBook",
    "PriceLevel",
    "MatchingEngine",
    "FeeModel",
    "MarketDataGenerator",
    "BBOUpdate",
    "DepthUpdate",
    "__version__",
    "__author__",
    "__license__"
]