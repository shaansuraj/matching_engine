from decimal import Decimal, ROUND_DOWN
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
import uuid
import logging

logger = logging.getLogger(__name__)


class Trade:
    """
    Trade execution representation.
    
    Attributes:
        trade_id (str): Unique trade identifier
        symbol (str): Trading pair symbol
        price (Decimal): Execution price
        quantity (Decimal): Executed quantity
        maker_order_id (str): Maker order ID
        taker_order_id (str): Taker order ID
        aggressor_side (str): Side of taker order
        timestamp (datetime): Trade timestamp
    """
    
    def __init__(
        self,
        symbol: str,
        price: Union[Decimal, str, float],
        quantity: Union[Decimal, str, float],
        maker_order_id: str,
        taker_order_id: str,
        aggressor_side: str,
        trade_id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        sequence_number: Optional[int] = None
    ):
        """Initialize trade execution record."""
        self.trade_id = trade_id or str(uuid.uuid4())
        
        self.symbol = self._validate_symbol(symbol)
        self.price = self._validate_decimal(price, "price")
        self.quantity = self._validate_decimal(quantity, "quantity")
        self.maker_order_id = self._validate_order_id(maker_order_id, "maker")
        self.taker_order_id = self._validate_order_id(taker_order_id, "taker")
        self.aggressor_side = self._validate_aggressor_side(aggressor_side)
        
        self.timestamp = timestamp or datetime.now(timezone.utc)
        self.sequence_number = sequence_number
        
        self.trade_value = self.price * self.quantity
        
        self.created_at = self.timestamp
        self.fees_calculated = False
        self.maker_fee: Optional[Decimal] = None
        self.taker_fee: Optional[Decimal] = None
        
        logger.info(
            f"Trade executed: {self.trade_id[:8]}... {self.symbol} "
            f"{self.quantity}@{self.price} (aggressor: {self.aggressor_side})"
        )
    
    def _validate_symbol(self, symbol: Any) -> str:
        """Validate trading pair symbol."""
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError(f"Invalid symbol: {symbol}")
        return symbol.upper().strip()
    
    def _validate_decimal(self, value: Union[Decimal, str, float], field_name: str) -> Decimal:
        """Validate and convert to Decimal."""
        try:
            if isinstance(value, float):
                value = str(value)
            decimal_val = Decimal(str(value))
            
            if decimal_val <= 0:
                raise ValueError(f"{field_name} must be positive")
            
            return decimal_val.quantize(
                Decimal('0.00000001'),
                rounding=ROUND_DOWN
            )
        except (TypeError, ValueError, ArithmeticError) as e:
            raise ValueError(f"Invalid {field_name}: {value}")
    
    def _validate_order_id(self, order_id: Any, role: str) -> str:
        """Validate order ID."""
        if not isinstance(order_id, str) or not order_id.strip():
            raise ValueError(f"Invalid {role} order ID: {order_id}")
        return order_id.strip()
    
    def _validate_aggressor_side(self, side: Any) -> str:
        """Validate aggressor side."""
        if not isinstance(side, str):
            raise ValueError(f"Aggressor side must be string")
        
        side = side.lower().strip()
        if side not in ["buy", "sell"]:
            raise ValueError(f"Aggressor side must be 'buy' or 'sell'")
        
        return side
    
    def get_trade_value(self) -> Decimal:
        """Calculate total trade value."""
        return self.trade_value
    
    def set_fees(self, maker_fee: Decimal, taker_fee: Decimal) -> None:
        """Set fee amounts for this trade."""
        self.maker_fee = Decimal(str(maker_fee))
        self.taker_fee = Decimal(str(taker_fee))
        self.fees_calculated = True
        
        logger.debug(
            f"Fees set for trade {self.trade_id[:8]}...: "
            f"maker={self.maker_fee}, taker={self.taker_fee}"
        )
    
    def get_maker_net_value(self) -> Decimal:
        """Calculate net value for maker after fees."""
        if not self.fees_calculated or self.maker_fee is None:
            return self.trade_value
        
        return self.trade_value - self.maker_fee
    
    def get_taker_net_value(self) -> Decimal:
        """Calculate net value for taker after fees."""
        if not self.fees_calculated or self.taker_fee is None:
            return self.trade_value
        
        return self.trade_value - self.taker_fee
    
    def is_buy_aggressor(self) -> bool:
        """Check if aggressor was buying."""
        return self.aggressor_side == "buy"
    
    def is_sell_aggressor(self) -> bool:
        """Check if aggressor was selling."""
        return self.aggressor_side == "sell"
    
    def get_maker_side(self) -> str:
        """Get the side of the maker order."""
        return "sell" if self.is_buy_aggressor() else "buy"
    
    def get_taker_side(self) -> str:
        """Get the side of the taker order."""
        return self.aggressor_side
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert trade to dictionary."""
        result = {
            "trade_id": self.trade_id,
            "symbol": self.symbol,
            "price": str(self.price),
            "quantity": str(self.quantity),
            "maker_order_id": self.maker_order_id,
            "taker_order_id": self.taker_order_id,
            "aggressor_side": self.aggressor_side,
            "timestamp": self.timestamp.isoformat().replace('+00:00', 'Z'),
            "trade_value": str(self.trade_value),
            "maker_side": self.get_maker_side(),
            "taker_side": self.get_taker_side()
        }
        
        if self.sequence_number is not None:
            result["sequence_number"] = self.sequence_number
        
        return result
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Trade(id={self.trade_id[:8]}..., symbol={self.symbol}, "
            f"price={self.price}, qty={self.quantity}, "
            f"aggressor={self.aggressor_side}, value={self.trade_value})"
        )
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return (
            f"{self.symbol}: {self.quantity} @ ${self.price} "
            f"(${self.trade_value}, {self.aggressor_side} aggressor)"
        )
    
    def __eq__(self, other) -> bool:
        """Check equality based on trade_id."""
        if not isinstance(other, Trade):
            return NotImplemented
        return self.trade_id == other.trade_id
    
    def __hash__(self) -> int:
        """Hash based on trade_id."""
        return hash(self.trade_id)
    
    def __lt__(self, other) -> bool:
        """Compare trades by timestamp."""
        if not isinstance(other, Trade):
            return NotImplemented
        if self.sequence_number is not None and other.sequence_number is not None:
            return self.sequence_number < other.sequence_number
        return self.timestamp < other.timestamp