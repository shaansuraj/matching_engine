from sortedcontainers import SortedDict
from collections import deque
from decimal import Decimal
from typing import Optional, List, Tuple, Dict, Any
import logging

from .order import Order, OrderSide

logger = logging.getLogger(__name__)


class PriceLevel:
    """
    Represents all orders at a single price level in the order book.
    
    Maintains strict FIFO (First In, First Out) ordering for time priority.
    """
    
    def __init__(self, price: Decimal):
        """Initialize a price level."""
        self.price = price
        self.orders: deque = deque()
        self.total_quantity = Decimal('0')
        self.order_count = 0
    
    def add_order(self, order: Order) -> None:
        """Add an order to the end of the FIFO queue."""
        if order.price != self.price:
            raise ValueError(
                f"Order price {order.price} doesn't match level price {self.price}"
            )
        
        self.orders.append(order)
        self.total_quantity += order.remaining_quantity
        self.order_count += 1
        
        logger.debug(f"Added order {order.order_id[:8]}... to price level {self.price}")
    
    def remove_order(self, order: Order) -> bool:
        """Remove an order from this price level."""
        try:
            self.orders.remove(order)
            self.total_quantity -= order.remaining_quantity
            self.order_count -= 1
            logger.debug(f"Removed order {order.order_id[:8]}... from price level {self.price}")
            return True
        except ValueError:
            logger.warning(f"Order {order.order_id[:8]}... not found at price level {self.price}")
            return False
    
    def update_order_quantity(self, order: Order, old_quantity: Decimal) -> None:
        """Update total quantity when an order is partially filled."""
        quantity_change = order.remaining_quantity - old_quantity
        self.total_quantity += quantity_change
        logger.debug(f"Updated quantity for order {order.order_id[:8]}... at price {self.price}")
    
    def is_empty(self) -> bool:
        """Check if this price level has any orders."""
        return len(self.orders) == 0
    
    def get_first_order(self) -> Optional[Order]:
        """Get the first order in the FIFO queue without removing it."""
        return self.orders[0] if self.orders else None
    
    def pop_first_order(self) -> Optional[Order]:
        """Remove and return the first order in the queue."""
        if not self.orders:
            return None
        
        order = self.orders.popleft()
        self.total_quantity -= order.remaining_quantity
        self.order_count -= 1
        return order
    
    def get_all_orders(self) -> List[Order]:
        """Get all orders at this level in priority order."""
        return list(self.orders)
    
    def __len__(self) -> int:
        """Number of orders at this level."""
        return len(self.orders)
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"PriceLevel(price={self.price}, orders={self.order_count}, "
            f"total_qty={self.total_quantity})"
        )


class OrderBook:
    """
    High-performance limit order book with price-time priority.
    
    Implements a complete order book for a single trading pair with:
    - Strict price-time priority matching
    - Efficient O(log n) order insertion and price level management
    - O(1) best bid/offer access for real-time market data
    """
    
    def __init__(self, symbol: str):
        """Initialize order book for a trading pair."""
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")
        
        self.symbol = symbol.upper().strip()
        
        # Bids: sorted descending (highest price first)
        self.bids: SortedDict = SortedDict(lambda x: -x)
        
        # Asks: sorted ascending (lowest price first)
        self.asks: SortedDict = SortedDict()
        
        # Order lookup table for O(1) access by order_id
        self.orders: Dict[str, Order] = {}
        
        # Statistics tracking
        self.total_orders_added = 0
        self.total_orders_removed = 0
        
        logger.info(f"Order book initialized for {self.symbol}")
    
    def add_order(self, order: Order) -> None:
        """Add a resting order to the book."""
        # Validation
        if order.symbol != self.symbol:
            raise ValueError(f"Order symbol {order.symbol} doesn't match book {self.symbol}")
        
        if order.price is None:
            raise ValueError("Cannot add market order to book")
        
        if order.remaining_quantity <= 0:
            raise ValueError(f"Order has no remaining quantity: {order.remaining_quantity}")
        
        if not order.is_active():
            raise ValueError(f"Order is not active: {order.status}")
        
        # Determine which side of the book
        price_levels = self.bids if order.side == OrderSide.BUY else self.asks
        
        # Create price level if it doesn't exist
        if order.price not in price_levels:
            price_levels[order.price] = PriceLevel(order.price)
            logger.debug(f"Created new price level {order.price} on {order.side.value} side")
        
        # Add order to price level
        price_levels[order.price].add_order(order)
        
        # Add to lookup table
        self.orders[order.order_id] = order
        self.total_orders_added += 1
        
        logger.debug(f"Added order {order.order_id[:8]}... to {self.symbol} book")
    
    def remove_order(self, order: Order) -> bool:
        """Remove an order from the book."""
        # Check if order exists in our lookup table
        if order.order_id not in self.orders:
            logger.warning(f"Order {order.order_id[:8]}... not found in {self.symbol} book")
            return False
        
        # Determine which side
        price_levels = self.bids if order.side == OrderSide.BUY else self.asks
        
        # Remove from price level
        if order.price in price_levels:
            level = price_levels[order.price]
            success = level.remove_order(order)
            
            if not success:
                del self.orders[order.order_id]
                return False
            
            # Remove empty price level
            if level.is_empty():
                del price_levels[order.price]
                logger.debug(f"Removed empty price level {order.price} from {self.symbol}")
        
        # Remove from lookup table
        del self.orders[order.order_id]
        self.total_orders_removed += 1
        
        logger.debug(f"Removed order {order.order_id[:8]}... from {self.symbol} book")
        return True
    
    def update_order_after_fill(self, order: Order, old_remaining: Decimal) -> None:
        """Update order book after an order is partially filled."""
        if order.order_id not in self.orders:
            return
        
        price_levels = self.bids if order.side == OrderSide.BUY else self.asks
        
        if order.price in price_levels:
            level = price_levels[order.price]
            level.update_order_quantity(order, old_remaining)
            
            # If order is completely filled, remove it
            if order.is_filled():
                self.remove_order(order)
    
    def get_best_bid(self) -> Optional[Decimal]:
        """Get the best (highest) bid price."""
        if not self.bids:
            return None
        return self.bids.keys()[0]
    
    def get_best_ask(self) -> Optional[Decimal]:
        """Get the best (lowest) ask price."""
        if not self.asks:
            return None
        return self.asks.keys()[0]
    
    def get_bbo(self) -> Tuple[Optional[Decimal], Optional[Decimal]]:
        """Get Best Bid and Offer (BBO)."""
        return (self.get_best_bid(), self.get_best_ask())
    
    def get_spread(self) -> Optional[Decimal]:
        """Calculate the bid-ask spread."""
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        
        if best_bid is not None and best_ask is not None:
            return best_ask - best_bid
        return None
    
    def get_mid_price(self) -> Optional[Decimal]:
        """Calculate the mid-market price."""
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        
        if best_bid is not None and best_ask is not None:
            return (best_bid + best_ask) / Decimal('2')
        return None
    
    def get_order_book_depth(self, levels: int = 10) -> Dict[str, List[List[str]]]:
        """Get L2 (Level 2) order book depth data."""
        levels = min(levels, 100)
        
        bids_data = []
        asks_data = []
        
        # Get top bid levels
        for i, (price, level) in enumerate(self.bids.items()):
            if i >= levels:
                break
            bids_data.append([str(price), str(level.total_quantity)])
        
        # Get top ask levels
        for i, (price, level) in enumerate(self.asks.items()):
            if i >= levels:
                break
            asks_data.append([str(price), str(level.total_quantity)])
        
        return {
            "bids": bids_data,
            "asks": asks_data
        }
    
    def get_order_by_id(self, order_id: str) -> Optional[Order]:
        """Retrieve an order by its ID."""
        return self.orders.get(order_id)
    
    def get_orders_at_price(self, price: Decimal, side: OrderSide) -> List[Order]:
        """Get all orders at a specific price level."""
        price_levels = self.bids if side == OrderSide.BUY else self.asks
        
        if price not in price_levels:
            return []
        
        return price_levels[price].get_all_orders()
    
    def get_total_bid_quantity(self) -> Decimal:
        """Calculate total quantity on the bid side."""
        return sum(level.total_quantity for level in self.bids.values())
    
    def get_total_ask_quantity(self) -> Decimal:
        """Calculate total quantity on the ask side."""
        return sum(level.total_quantity for level in self.asks.values())
    
    def get_price_levels_count(self) -> Tuple[int, int]:
        """Get number of price levels on each side."""
        return (len(self.bids), len(self.asks))
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive order book statistics."""
        best_bid, best_ask = self.get_bbo()
        spread = self.get_spread()
        mid_price = self.get_mid_price()
        bid_levels, ask_levels = self.get_price_levels_count()
        
        return {
            "symbol": self.symbol,
            "best_bid": str(best_bid) if best_bid else None,
            "best_ask": str(best_ask) if best_ask else None,
            "spread": str(spread) if spread else None,
            "mid_price": str(mid_price) if mid_price else None,
            "bid_levels": bid_levels,
            "ask_levels": ask_levels,
            "total_bid_qty": str(self.get_total_bid_quantity()),
            "total_ask_qty": str(self.get_total_ask_quantity()),
            "total_orders": len(self.orders),
            "orders_added": self.total_orders_added,
            "orders_removed": self.total_orders_removed
        }
    
    def __len__(self) -> int:
        """Total number of orders in the book."""
        return len(self.orders)
    
    def __contains__(self, order_id: str) -> bool:
        """Check if order ID exists in book."""
        return order_id in self.orders
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        best_bid, best_ask = self.get_bbo()
        spread = self.get_spread()
        return (
            f"OrderBook(symbol={self.symbol}, "
            f"best_bid={best_bid}, best_ask={best_ask}, "
            f"spread={spread}, orders={len(self.orders)})"
        )

    def is_crossed(self) -> bool:
        """Check if the order book is crossed (bid >= ask)."""
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        
        if best_bid is None or best_ask is None:
            return False
        
        return best_bid >= best_ask