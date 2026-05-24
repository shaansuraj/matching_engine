import pytest
from decimal import Decimal
from datetime import datetime

from src.order import Order, OrderType, OrderSide, OrderStatus


class TestOrderCreation:
    """Test order creation and validation."""
    
    def test_market_order_creation(self):
        """Test creating a market order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.MARKET,
            side=OrderSide.BUY,
            quantity=Decimal('1.0')
        )
        
        assert order.order_type == OrderType.MARKET
        assert order.side == OrderSide.BUY
        assert order.quantity == Decimal('1.0')
        assert order.price is None
        assert order.status == OrderStatus.NEW
        assert isinstance(order.timestamp, datetime)
    
    def test_limit_order_creation(self):
        """Test creating a limit order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('2.5'),
            price=Decimal('50000.00')
        )
        
        assert order.order_type == OrderType.LIMIT
        assert order.price == Decimal('50000.00')
        assert order.quantity == Decimal('2.5')
    
    def test_limit_order_requires_price(self):
        """Test that limit orders require a price."""
        with pytest.raises(ValueError, match="require a price"):
            Order(
                symbol="BTC-USDT",
                order_type=OrderType.LIMIT,
                side=OrderSide.BUY,
                quantity=Decimal('1.0')
            )
    
    def test_negative_quantity_rejected(self):
        """Test that negative quantities are rejected."""
        with pytest.raises(ValueError, match="must be positive"):
            Order(
                symbol="BTC-USDT",
                order_type=OrderType.MARKET,
                side=OrderSide.BUY,
                quantity=Decimal('-1.0')
            )
    
    def test_zero_quantity_rejected(self):
        """Test that zero quantities are rejected."""
        with pytest.raises(ValueError, match="must be positive"):
            Order(
                symbol="BTC-USDT",
                order_type=OrderType.MARKET,
                side=OrderSide.BUY,
                quantity=Decimal('0')
            )


class TestOrderFilling:
    """Test order filling operations."""
    
    def test_partial_fill(self):
        """Test partially filling an order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('10.0'),
            price=Decimal('50000')
        )
        
        order.fill(Decimal('4.0'))
        
        assert order.filled_quantity == Decimal('4.0')
        assert order.remaining_quantity == Decimal('6.0')
        assert order.status == OrderStatus.PARTIAL_FILL
        assert not order.is_filled()
    
    def test_complete_fill(self):
        """Test completely filling an order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('5.0'),
            price=Decimal('50000')
        )
        
        order.fill(Decimal('5.0'))
        
        assert order.filled_quantity == Decimal('5.0')
        assert order.remaining_quantity == Decimal('0')
        assert order.status == OrderStatus.FILLED
        assert order.is_filled()
    
    def test_multiple_partial_fills(self):
        """Test multiple partial fills."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('10.0'),
            price=Decimal('50000')
        )
        
        order.fill(Decimal('3.0'))
        order.fill(Decimal('2.0'))
        order.fill(Decimal('5.0'))
        
        assert order.filled_quantity == Decimal('10.0')
        assert order.is_filled()
    
    def test_overfill_rejected(self):
        """Test that overfilling is rejected."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('5.0'),
            price=Decimal('50000')
        )
        
        with pytest.raises(ValueError, match="exceeds remaining"):
            order.fill(Decimal('6.0'))


class TestOrderCancellation:
    """Test order cancellation."""
    
    def test_cancel_order(self):
        """Test cancelling an order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('1.0'),
            price=Decimal('50000')
        )
        
        order.cancel()
        
        assert order.status == OrderStatus.CANCELLED
        assert not order.is_active()
    
    def test_cancel_partially_filled_order(self):
        """Test cancelling a partially filled order."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('10.0'),
            price=Decimal('50000')
        )
        
        order.fill(Decimal('3.0'))
        order.cancel()
        
        assert order.filled_quantity == Decimal('3.0')
        assert order.status == OrderStatus.CANCELLED


class TestOrderMarketability:
    """Test marketability checks."""
    
    def test_market_order_always_marketable(self):
        """Test that market orders are always marketable."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.MARKET,
            side=OrderSide.BUY,
            quantity=Decimal('1.0')
        )
        
        assert order.is_marketable(Decimal('49000'), Decimal('50000'))
        assert order.is_marketable(None, None)
    
    def test_buy_limit_marketability(self):
        """Test buy limit order marketability."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('1.0'),
            price=Decimal('50100')
        )
        
        assert order.is_marketable(Decimal('49000'), Decimal('50000'))
        assert order.is_marketable(Decimal('49000'), Decimal('50100'))
        assert not order.is_marketable(Decimal('49000'), Decimal('50200'))
    
    def test_sell_limit_marketability(self):
        """Test sell limit order marketability."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('1.0'),
            price=Decimal('50000')
        )
        
        assert order.is_marketable(Decimal('50000'), Decimal('51000'))
        assert order.is_marketable(Decimal('50100'), Decimal('51000'))
        assert not order.is_marketable(Decimal('49900'), Decimal('51000'))


class TestOrderSerialization:
    """Test order serialization."""
    
    def test_to_dict(self):
        """Test converting order to dictionary."""
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('1.5'),
            price=Decimal('50000.00')
        )
        
        order_dict = order.to_dict()
        
        assert order_dict["symbol"] == "BTC-USDT"
        assert order_dict["order_type"] == "limit"
        assert order_dict["side"] == "buy"
        assert Decimal(order_dict["quantity"]) == Decimal('1.5')
        assert Decimal(order_dict["price"]) == Decimal('50000.00')
        assert "order_id" in order_dict
        assert "timestamp" in order_dict