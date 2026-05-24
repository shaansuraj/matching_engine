from enum import Enum
from decimal import Decimal, ROUND_DOWN
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
import uuid
import logging

logger = logging.getLogger(__name__)


class OrderType(Enum):
    """Enumeration of supported order types."""
    MARKET = "market"
    LIMIT = "limit"
    IOC = "ioc"    # Immediate or Cancel
    FOK = "fok"    # Fill or Kill
    
    def __str__(self) -> str:
        return self.value
    
    def requires_price(self) -> bool:
        """Check if this order type requires a price parameter."""
        return self in [OrderType.LIMIT, OrderType.IOC, OrderType.FOK]


class OrderSide(Enum):
    """Enumeration of order sides."""
    BUY = "buy"
    SELL = "sell"
    
    def __str__(self) -> str:
        return self.value
    
    def opposite(self) -> 'OrderSide':
        """Get the opposite side."""
        return OrderSide.SELL if self == OrderSide.BUY else OrderSide.BUY


class OrderStatus(Enum):
    """Enumeration of order lifecycle states."""
    NEW = "new"
    PARTIAL_FILL = "partial_fill"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    
    def __str__(self) -> str:
        return self.value
    
    def is_active(self) -> bool:
        """Check if order is still active (can be filled)."""
        return self in [OrderStatus.NEW, OrderStatus.PARTIAL_FILL]
    
    def is_terminal(self) -> bool:
        """Check if order is in terminal state."""
        return self in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]


class Order:
    """
    Complete order implementation with full lifecycle management.
    
    Attributes:
        order_id (str): Unique identifier
        symbol (str): Trading pair symbol
        order_type (OrderType): Type of order
        side (OrderSide): Order side (BUY or SELL)
        quantity (Decimal): Original order quantity
        price (Optional[Decimal]): Limit price
        timestamp (datetime): Order creation timestamp
        status (OrderStatus): Current order status
        filled_quantity (Decimal): Amount already executed
        remaining_quantity (Decimal): Amount remaining
    """
    
    MIN_QUANTITY = Decimal('0.00000001')
    MAX_QUANTITY = Decimal('1000000')
    MIN_PRICE = Decimal('0.01')
    MAX_PRICE = Decimal('10000000')
    PRICE_PRECISION = 8
    QUANTITY_PRECISION = 8
    
    def __init__(
        self,
        symbol: str,
        order_type: OrderType,
        side: OrderSide,
        quantity: Union[Decimal, str, float],
        price: Optional[Union[Decimal, str, float]] = None,
        order_id: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ):
        """Initialize a new order with validation."""
        self.order_id = order_id or str(uuid.uuid4())
        self.timestamp = timestamp or datetime.now(timezone.utc)
        
        self.symbol = self._validate_symbol(symbol)
        self.order_type = self._validate_order_type(order_type)
        self.side = self._validate_side(side)
        self.quantity = self._validate_quantity(quantity)
        self.price = self._validate_price(price, order_type)
        
        self.status = OrderStatus.NEW
        self.filled_quantity = Decimal('0')
        self.remaining_quantity = self.quantity
        
        self.created_at = self.timestamp
        self.updated_at = self.timestamp
        self.fill_history: list = []
        self.rejection_reason: Optional[str] = None
        
        logger.debug(f"Created order: {self}")
    
    def _validate_symbol(self, symbol: Any) -> str:
        """Validate trading pair symbol."""
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError(f"Invalid symbol: {symbol}")
        return symbol.upper().strip()
    
    def _validate_order_type(self, order_type: Any) -> OrderType:
        """Validate order type."""
        if isinstance(order_type, str):
            try:
                return OrderType(order_type.lower())
            except ValueError:
                raise ValueError(f"Invalid order type: {order_type}")
        
        if not isinstance(order_type, OrderType):
            raise ValueError(f"Order type must be OrderType enum")
        
        return order_type
    
    def _validate_side(self, side: Any) -> OrderSide:
        """Validate order side."""
        if isinstance(side, str):
            try:
                return OrderSide(side.lower())
            except ValueError:
                raise ValueError(f"Invalid order side: {side}")
        
        if not isinstance(side, OrderSide):
            raise ValueError(f"Order side must be OrderSide enum")
        
        return side
    
    def _validate_quantity(self, quantity: Union[Decimal, str, float]) -> Decimal:
        """Validate order quantity."""
        try:
            if isinstance(quantity, float):
                quantity = str(quantity)
            
            qty = Decimal(str(quantity))
            qty = qty.quantize(
                Decimal('0.' + '0' * self.QUANTITY_PRECISION),
                rounding=ROUND_DOWN
            )
            
        except (TypeError, ValueError, ArithmeticError) as e:
            raise ValueError(f"Invalid quantity format: {quantity}")
        
        if qty <= 0:
            raise ValueError(f"Quantity must be positive: {qty}")
        
        if qty < self.MIN_QUANTITY:
            raise ValueError(f"Quantity below minimum: {qty}")
        
        if qty > self.MAX_QUANTITY:
            raise ValueError(f"Quantity exceeds maximum: {qty}")
        
        return qty
    
    def _validate_price(
        self,
        price: Optional[Union[Decimal, str, float]],
        order_type: OrderType
    ) -> Optional[Decimal]:
        """Validate order price."""
        if order_type == OrderType.MARKET:
            if price is not None:
                raise ValueError("Market orders cannot specify a price")
            return None
        
        if order_type.requires_price() and price is None:
            raise ValueError(f"{order_type.value} orders require a price")
        
        if price is None:
            return None
        
        try:
            if isinstance(price, float):
                price = str(price)
            
            price_decimal = Decimal(str(price))
            price_decimal = price_decimal.quantize(
                Decimal('0.' + '0' * self.PRICE_PRECISION),
                rounding=ROUND_DOWN
            )
            
        except (TypeError, ValueError, ArithmeticError):
            raise ValueError(f"Invalid price format: {price}")
        
        if price_decimal <= 0:
            raise ValueError(f"Price must be positive: {price_decimal}")
        
        if price_decimal < self.MIN_PRICE:
            raise ValueError(f"Price below minimum: {price_decimal}")
        
        if price_decimal > self.MAX_PRICE:
            raise ValueError(f"Price exceeds maximum: {price_decimal}")
        
        return price_decimal
    
    def fill(self, quantity: Union[Decimal, str, float], fill_price: Optional[Decimal] = None) -> None:
        """Fill (execute) a portion or all of the order."""
        if not self.status.is_active():
            raise ValueError(f"Cannot fill order in status {self.status}")
        
        try:
            if isinstance(quantity, (str, float)):
                quantity = Decimal(str(quantity))
            fill_qty = Decimal(str(quantity))
        except (TypeError, ValueError):
            raise ValueError(f"Invalid fill quantity: {quantity}")
        
        if fill_qty <= 0:
            raise ValueError(f"Fill quantity must be positive: {fill_qty}")
        
        if fill_qty > self.remaining_quantity:
            raise ValueError(
                f"Fill quantity {fill_qty} exceeds remaining {self.remaining_quantity}"
            )
        
        fill_record = {
            "quantity": fill_qty,
            "price": fill_price or self.price,
            "timestamp": datetime.now(timezone.utc)
        }
        self.fill_history.append(fill_record)
        
        self.filled_quantity += fill_qty
        self.remaining_quantity -= fill_qty
        self.updated_at = datetime.now(timezone.utc)
        
        if self.remaining_quantity == 0:
            self.status = OrderStatus.FILLED
            logger.info(f"Order {self.order_id} completely filled")
        elif self.filled_quantity > 0:
            self.status = OrderStatus.PARTIAL_FILL
            logger.debug(f"Order {self.order_id} partially filled: {fill_qty}")
    
    def cancel(self, reason: str = "") -> None:
        """Cancel the order."""
        if self.status.is_terminal():
            if self.status == OrderStatus.CANCELLED:
                logger.warning(f"Order {self.order_id} already cancelled")
                return
            else:
                raise ValueError(f"Cannot cancel order in status {self.status}")
        
        self.status = OrderStatus.CANCELLED
        self.rejection_reason = reason or "User cancellation"
        self.updated_at = datetime.now(timezone.utc)
        
        logger.info(f"Order {self.order_id} cancelled: {self.rejection_reason}")
    
    def reject(self, reason: str = "Validation failed") -> None:
        """Reject the order."""
        if self.status.is_terminal():
            logger.warning(f"Order {self.order_id} already in terminal state")
            return
        
        self.status = OrderStatus.REJECTED
        self.rejection_reason = reason
        self.updated_at = datetime.now(timezone.utc)
        
        logger.warning(f"Order {self.order_id} rejected: {reason}")
    
    def is_filled(self) -> bool:
        """Check if order is completely filled."""
        return self.remaining_quantity == 0 or self.status == OrderStatus.FILLED
    
    def is_active(self) -> bool:
        """Check if order is active."""
        return self.status.is_active() and self.remaining_quantity > 0
    
    def get_fill_percentage(self) -> Decimal:
        """Get fill percentage (0-100)."""
        if self.quantity == 0:
            return Decimal('100')
        return (self.filled_quantity / self.quantity) * Decimal('100')
    
    def get_average_fill_price(self) -> Optional[Decimal]:
        """Calculate average fill price."""
        if not self.fill_history:
            return None
        
        total_value = sum(
            fill["quantity"] * (fill["price"] or Decimal('0'))
            for fill in self.fill_history
        )
        
        return total_value / self.filled_quantity if self.filled_quantity > 0 else None
    
    def is_marketable(
        self,
        best_bid: Optional[Decimal],
        best_ask: Optional[Decimal]
    ) -> bool:
        """Determine if order can immediately match."""
        # Market orders are always marketable
        if self.order_type == OrderType.MARKET:
            return True
        
        if self.price is None:
            return False
        
        # Buy order is marketable if price >= best ask
        if self.side == OrderSide.BUY:
            return best_ask is not None and self.price >= best_ask
        
        # Sell order is marketable if price <= best bid
        else:
            return best_bid is not None and self.price <= best_bid
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert order to dictionary."""
        return {
            "order_id": self.order_id,
            "symbol": self.symbol,
            "order_type": self.order_type.value,
            "side": self.side.value,
            "quantity": str(self.quantity),
            "price": str(self.price) if self.price is not None else None,
            "status": self.status.value,
            "filled_quantity": str(self.filled_quantity),
            "remaining_quantity": str(self.remaining_quantity),
            "timestamp": self.timestamp.isoformat(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "fill_percentage": str(self.get_fill_percentage()),
            "average_fill_price": str(self.get_average_fill_price()) if self.get_average_fill_price() else None,
            "rejection_reason": self.rejection_reason
        }
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Order(id={self.order_id[:8]}..., symbol={self.symbol}, "
            f"type={self.order_type.value}, side={self.side.value}, "
            f"price={self.price}, qty={self.quantity}, "
            f"filled={self.filled_quantity}, status={self.status.value})"
        )
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return (
            f"{self.side.value.upper()} {self.quantity} {self.symbol} "
            f"@ {self.price or 'MARKET'} ({self.status.value})"
        )
    
    def __eq__(self, other) -> bool:
        """Check equality based on order_id."""
        if not isinstance(other, Order):
            return NotImplemented
        return self.order_id == other.order_id
    
    def __hash__(self) -> int:
        """Hash based on order_id."""
        return hash(self.order_id)
    
    def __lt__(self, other) -> bool:
        """Compare orders for time priority."""
        if not isinstance(other, Order):
            return NotImplemented
        return self.timestamp < other.timestamp

    