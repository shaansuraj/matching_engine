"""
Matching Engine - Core Trading Logic with REG NMS Compliance

- Price-time priority matching algorithm
- Prevention of internal trade-throughs  
- Support for all order types (Market, Limit, IOC, FOK)
- Real-time BBO calculation and dissemination
- Trade execution with maker-taker identification
"""

from decimal import Decimal
from typing import List, Optional, Dict, Any
import logging

from .order import Order, OrderType, OrderSide, OrderStatus
from .order_book import OrderBook
from .trade import Trade
from .fee_model import FeeModel

logger = logging.getLogger(__name__)


class MatchingEngine:
    """
    Core matching engine implementing REG NMS-inspired price-time priority.
    
    Responsibilities:
    1. Process incoming orders according to type-specific rules
    2. Match orders against book using price-time priority
    3. Generate trade executions with proper maker-taker identification
    4. Maintain order book state and real-time BBO
    5. Ensure no internal trade-throughs occur
    
    REG NMS Compliance:
        - Price Priority: Better prices always execute first
        - Time Priority: Earlier orders execute first at same price (FIFO)
        - Order Protection: No trade-throughs, always best execution
        - BBO Dissemination: Real-time best bid/offer calculation
    """
    
    def __init__(self, symbol: str, fee_model: Optional[FeeModel] = None):
        """Initialize matching engine for a trading pair."""
        self.symbol = symbol
        self.order_book = OrderBook(symbol)
        self.fee_model = fee_model or FeeModel()
        self.trades: List[Trade] = []
        
        # Statistics
        self.total_volume = Decimal('0')
        self.total_trades = 0
        self.sequence_number = 0
        
        logger.info(f"Matching engine initialized for {symbol}")
    
    def submit_order(self, order: Order) -> List[Trade]:
        """
        Submit order to matching engine.
        
        Main entry point for order processing. Routes to appropriate
        handler based on order type and executes matching logic.
        """
        logger.info(f"Processing order: {order}")
        
        if order.symbol != self.symbol:
            order.reject(f"Wrong symbol: expected {self.symbol}, got {order.symbol}")
            return []
        
        try:
            if order.order_type == OrderType.MARKET:
                return self._process_market_order(order)
            elif order.order_type == OrderType.LIMIT:
                return self._process_limit_order(order)
            elif order.order_type == OrderType.IOC:
                return self._process_ioc_order(order)
            elif order.order_type == OrderType.FOK:
                return self._process_fok_order(order)
            else:
                order.reject(f"Unsupported order type: {order.order_type}")
                return []
        except Exception as e:
            logger.error(f"Error processing order {order.order_id}: {str(e)}")
            order.reject(f"Processing error: {str(e)}")
            return []
    
    def _process_market_order(self, order: Order) -> List[Trade]:
        """Process market order - executes at best available prices."""
        if order.side == OrderSide.BUY and not self.order_book.asks:
            order.cancel()
            return []
        elif order.side == OrderSide.SELL and not self.order_book.bids:
            order.cancel()
            return []
        
        trades = self._match_order_against_book(order)
        
        if not order.is_filled():
            order.cancel()
        
        return trades
    
    def _process_limit_order(self, order: Order) -> List[Trade]:
        """Process limit order - executes if marketable, otherwise rests."""
        trades = []
        
        best_bid, best_ask = self.order_book.get_bbo()
        
        if order.is_marketable(best_bid, best_ask):
            trades = self._match_order_against_book(order)
        
        if not order.is_filled() and order.is_active():
            self.order_book.add_order(order)
        
        return trades
    
    def _process_ioc_order(self, order: Order) -> List[Trade]:
        """Process IOC order - fill immediately, cancel remainder."""
        trades = self._match_order_against_book(order)
        
        if not order.is_filled():
            order.cancel()
        
        return trades
    
    def _process_fok_order(self, order: Order) -> List[Trade]:
        """Process FOK order - fill completely or cancel entire order."""
        available_quantity = self._get_available_liquidity(order)
        
        if available_quantity < order.quantity:
            order.cancel()
            return []
        
        trades = self._match_order_against_book(order)
        
        if not order.is_filled():
            order.cancel()
        
        return trades
    
    def _match_order_against_book(self, incoming_order: Order) -> List[Trade]:
        """
        Core matching algorithm implementing price-time priority.
        
        Prevents trade-throughs by executing at maker's price and
        respects time priority within each price level.
        """
        trades = []
        
        price_levels = self.order_book.asks if incoming_order.side == OrderSide.BUY else self.order_book.bids
        prices_to_remove = []
        
        for price, level in price_levels.items():
            if incoming_order.price is not None:
                if incoming_order.side == OrderSide.BUY and price > incoming_order.price:
                    break
                if incoming_order.side == OrderSide.SELL and price < incoming_order.price:
                    break
            
            orders_to_remove = []
            
            for resting_order in list(level.orders):
                if incoming_order.is_filled():
                    break
                
                match_qty = min(
                    incoming_order.remaining_quantity,
                    resting_order.remaining_quantity
                )
                
                # Create trade at maker's price (price-time priority)
                trade = Trade(
                    symbol=self.symbol,
                    price=resting_order.price,
                    quantity=match_qty,
                    maker_order_id=resting_order.order_id,
                    taker_order_id=incoming_order.order_id,
                    aggressor_side=incoming_order.side.value,
                    sequence_number=self._get_next_sequence()
                )
                
                # Calculate fees
                fees = self.fee_model.calculate_fees(trade.price, trade.quantity)
                trade.set_fees(fees['maker_fee'], fees['taker_fee'])
                
                # Update orders
                old_resting_qty = resting_order.remaining_quantity
                resting_order.fill(match_qty, trade.price)
                incoming_order.fill(match_qty, trade.price)
                
                # Update price level
                level.update_order_quantity(resting_order, old_resting_qty)
                
                if resting_order.is_filled():
                    orders_to_remove.append(resting_order)
                
                trades.append(trade)
                self.trades.append(trade)
                self.total_volume += trade.get_trade_value()
                self.total_trades += 1
                
                logger.info(f"Trade executed: {trade}")
            
            # Clean up filled orders
            for order in orders_to_remove:
                level.remove_order(order)
                if order.order_id in self.order_book.orders:
                    del self.order_book.orders[order.order_id]
            
            if level.is_empty():
                prices_to_remove.append(price)
            
            if incoming_order.is_filled():
                break
        
        # Remove empty price levels
        for price in prices_to_remove:
            del price_levels[price]
        
        return trades
    
    def _get_available_liquidity(self, order: Order) -> Decimal:
        """Calculate available liquidity for FOK validation."""
        total_qty = Decimal('0')
        price_levels = self.order_book.asks if order.side == OrderSide.BUY else self.order_book.bids
        
        for price, level in price_levels.items():
            if order.price is not None:
                if order.side == OrderSide.BUY and price > order.price:
                    break
                if order.side == OrderSide.SELL and price < order.price:
                    break
            
            total_qty += level.total_quantity
            if total_qty >= order.quantity:
                break
        
        return total_qty
    
    def _get_next_sequence(self) -> int:
        """Get next sequence number for trade ordering."""
        self.sequence_number += 1
        return self.sequence_number
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel order by ID."""
        order = self.order_book.get_order_by_id(order_id)
        
        if order is None:
            return False
        
        self.order_book.remove_order(order)
        order.cancel()
        return True
    
    def get_bbo(self):
        """Get Best Bid and Offer."""
        return self.order_book.get_bbo()
    
    def get_order_book_snapshot(self, levels: int = 10) -> dict:
        """Get order book depth snapshot."""
        return self.order_book.get_order_book_depth(levels)
    
    def get_statistics(self) -> dict:
        """Get comprehensive engine statistics."""
        best_bid, best_ask = self.get_bbo()
        
        return {
            "symbol": self.symbol,
            "total_trades": self.total_trades,
            "total_volume": str(self.total_volume),
            "best_bid": str(best_bid) if best_bid else None,
            "best_ask": str(best_ask) if best_ask else None,
            "spread": str(self.order_book.get_spread()) if self.order_book.get_spread() else None,
            "bid_levels": len(self.order_book.bids),
            "ask_levels": len(self.order_book.asks),
            "total_bid_qty": str(self.order_book.get_total_bid_quantity()),
            "total_ask_qty": str(self.order_book.get_total_ask_quantity()),
            "total_orders": len(self.order_book.orders)
        }
