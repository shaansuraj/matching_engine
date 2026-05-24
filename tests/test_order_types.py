import pytest
from decimal import Decimal

from src.matching_engine import MatchingEngine
from src.order import Order, OrderType, OrderSide, OrderStatus


class TestMarketOrders:
    """Test market order behavior."""
    
    def test_market_order_execution(self):
        """Test basic market order execution."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('1.0'))
        trades = engine.submit_order(buy)
        
        assert len(trades) == 1
        assert buy.is_filled()
    
    def test_market_order_no_price(self):
        """Test that market orders don't have price."""
        order = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                     Decimal('1.0'))
        
        assert order.price is None


class TestLimitOrders:
    """Test limit order behavior."""
    
    def test_limit_order_rests_on_book(self):
        """Test that non-marketable limit orders rest on book."""
        engine = MatchingEngine("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        trades = engine.submit_order(order)
        
        assert len(trades) == 0
        assert order.order_id in engine.order_book.orders
    
    def test_limit_order_immediate_execution(self):
        """Test marketable limit order executes immediately."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50100'))
        trades = engine.submit_order(buy)
        
        assert len(trades) == 1
        assert buy.is_filled()


class TestIOCOrders:
    """Test IOC (Immediate or Cancel) order behavior."""
    
    def test_ioc_full_fill(self):
        """Test IOC order that fills completely."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('2.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        ioc = Order("BTC-USDT", OrderType.IOC, OrderSide.BUY,
                   Decimal('2.0'), Decimal('50000'))
        trades = engine.submit_order(ioc)
        
        assert len(trades) == 1
        assert ioc.is_filled()
    
    def test_ioc_partial_fill_cancels(self):
        """Test IOC order cancels unfilled portion."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        ioc = Order("BTC-USDT", OrderType.IOC, OrderSide.BUY,
                   Decimal('2.0'), Decimal('50000'))
        trades = engine.submit_order(ioc)
        
        assert len(trades) == 1
        assert ioc.filled_quantity == Decimal('1.0')
        assert ioc.status == OrderStatus.CANCELLED
    
    def test_ioc_never_rests(self):
        """Test that IOC orders never rest on book."""
        engine = MatchingEngine("BTC-USDT")
        
        ioc = Order("BTC-USDT", OrderType.IOC, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        engine.submit_order(ioc)
        
        assert ioc.order_id not in engine.order_book.orders


class TestFOKOrders:
    """Test FOK (Fill or Kill) order behavior."""
    
    def test_fok_complete_fill(self):
        """Test FOK order that fills completely."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('5.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        fok = Order("BTC-USDT", OrderType.FOK, OrderSide.BUY,
                   Decimal('5.0'), Decimal('50000'))
        trades = engine.submit_order(fok)
        
        assert len(trades) == 1
        assert fok.is_filled()
    
    def test_fok_kills_on_insufficient(self):
        """Test FOK order kills when insufficient liquidity."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('3.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        fok = Order("BTC-USDT", OrderType.FOK, OrderSide.BUY,
                   Decimal('5.0'), Decimal('50000'))
        trades = engine.submit_order(fok)
        
        assert len(trades) == 0
        assert fok.status == OrderStatus.CANCELLED
        assert fok.filled_quantity == Decimal('0')
    
    def test_fok_never_partial(self):
        """Test that FOK orders never partially fill."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('2.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        fok = Order("BTC-USDT", OrderType.FOK, OrderSide.BUY,
                   Decimal('3.0'), Decimal('50000'))
        trades = engine.submit_order(fok)
        
        # Should not partially fill
        assert fok.filled_quantity == Decimal('0')
        assert sell.remaining_quantity == Decimal('2.0')