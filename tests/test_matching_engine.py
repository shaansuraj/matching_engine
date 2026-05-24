import pytest
from decimal import Decimal

from src.matching_engine import MatchingEngine
from src.order import Order, OrderType, OrderSide, OrderStatus
from src.fee_model import FeeModel


class TestMatchingEngine:
    """Test MatchingEngine class."""
    
    def test_engine_creation(self):
        """Test creating a matching engine."""
        engine = MatchingEngine("BTC-USDT")
        
        assert engine.symbol == "BTC-USDT"
        assert engine.total_trades == 0
        assert engine.total_volume == Decimal('0')
    
    def test_submit_limit_order_non_marketable(self):
        """Test submitting non-marketable limit order."""
        engine = MatchingEngine("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        trades = engine.submit_order(order)
        
        assert len(trades) == 0
        assert order.status == OrderStatus.NEW
        assert order.order_id in engine.order_book.orders
    
    def test_submit_market_order_with_liquidity(self):
        """Test submitting market order with available liquidity."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add sell liquidity
        sell_order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                          Decimal('2.0'), Decimal('50000'))
        engine.submit_order(sell_order)
        
        # Submit market buy
        buy_order = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                         Decimal('1.0'))
        
        trades = engine.submit_order(buy_order)
        
        assert len(trades) == 1
        assert buy_order.is_filled()
        assert trades[0].quantity == Decimal('1.0')
        assert trades[0].price == Decimal('50000')
    
    def test_submit_market_order_without_liquidity(self):
        """Test submitting market order with no liquidity."""
        engine = MatchingEngine("BTC-USDT")
        
        buy_order = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                         Decimal('1.0'))
        
        trades = engine.submit_order(buy_order)
        
        assert len(trades) == 0
        assert buy_order.status == OrderStatus.CANCELLED
    
    def test_price_time_priority(self):
        """Test that price-time priority is enforced."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add two sell orders at same price
        sell1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50000'))
        sell2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50000'))
        
        engine.submit_order(sell1)
        engine.submit_order(sell2)
        
        # Submit buy order
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('1.0'))
        
        trades = engine.submit_order(buy)
        
        # Should match with first sell order (time priority)
        assert trades[0].maker_order_id == sell1.order_id
    
    def test_partial_fill(self):
        """Test partial order filling."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add sell order
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('5.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        # Buy less than available
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('2.0'))
        
        trades = engine.submit_order(buy)
        
        assert len(trades) == 1
        assert buy.is_filled()
        assert sell.filled_quantity == Decimal('2.0')
        assert sell.remaining_quantity == Decimal('3.0')
        assert sell.status == OrderStatus.PARTIAL_FILL
    
    def test_multiple_price_levels(self):
        """Test matching across multiple price levels."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add sell orders at different prices
        sell1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50000'))
        sell2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50010'))
        
        engine.submit_order(sell1)
        engine.submit_order(sell2)
        
        # Buy more than available at best price
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('2.0'))
        
        trades = engine.submit_order(buy)
        
        assert len(trades) == 2
        assert trades[0].price == Decimal('50000')
        assert trades[1].price == Decimal('50010')
    
    def test_no_trade_through(self):
        """Test that no trade-throughs occur."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add sell orders
        sell1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50000'))
        sell2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50010'))
        
        engine.submit_order(sell1)
        engine.submit_order(sell2)
        
        # Buy order should match at best price first
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('2.0'))
        
        trades = engine.submit_order(buy)
        
        # First trade should be at better price
        assert trades[0].price == Decimal('50000')
        assert trades[1].price == Decimal('50010')
    
    def test_cancel_order(self):
        """Test cancelling an order."""
        engine = MatchingEngine("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        engine.submit_order(order)
        assert order.order_id in engine.order_book.orders
        
        success = engine.cancel_order(order.order_id)
        
        assert success
        assert order.order_id not in engine.order_book.orders
        assert order.status == OrderStatus.CANCELLED
    
    def test_ioc_order_partial_fill(self):
        """Test IOC order with partial fill."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add limited liquidity
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('0.5'), Decimal('50000'))
        engine.submit_order(sell)
        
        # IOC for more than available
        ioc = Order("BTC-USDT", OrderType.IOC, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        
        trades = engine.submit_order(ioc)
        
        assert len(trades) == 1
        assert ioc.filled_quantity == Decimal('0.5')
        assert ioc.status == OrderStatus.CANCELLED
    
    def test_fok_order_success(self):
        """Test FOK order with sufficient liquidity."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add enough liquidity
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('2.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        # FOK for available amount
        fok = Order("BTC-USDT", OrderType.FOK, OrderSide.BUY,
                   Decimal('2.0'), Decimal('50000'))
        
        trades = engine.submit_order(fok)
        
        assert len(trades) == 1
        assert fok.is_filled()
    
    def test_fok_order_failure(self):
        """Test FOK order with insufficient liquidity."""
        engine = MatchingEngine("BTC-USDT")
        
        # Add limited liquidity
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        # FOK for more than available
        fok = Order("BTC-USDT", OrderType.FOK, OrderSide.BUY,
                   Decimal('2.0'), Decimal('50000'))
        
        trades = engine.submit_order(fok)
        
        assert len(trades) == 0
        assert fok.status == OrderStatus.CANCELLED
        assert fok.filled_quantity == Decimal('0')
    
    def test_get_statistics(self):
        """Test getting engine statistics."""
        engine = MatchingEngine("BTC-USDT")
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('1.0'))
        engine.submit_order(buy)
        
        stats = engine.get_statistics()
        
        assert stats['total_trades'] == 1
        assert stats['symbol'] == "BTC-USDT"
    
    def test_fee_calculation(self):
        """Test that fees are calculated for trades."""
        fee_model = FeeModel(
            maker_fee=Decimal('-0.0001'),
            taker_fee=Decimal('0.0003')
        )
        engine = MatchingEngine("BTC-USDT", fee_model)
        
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50000'))
        engine.submit_order(sell)
        
        buy = Order("BTC-USDT", OrderType.MARKET, OrderSide.BUY,
                   Decimal('1.0'))
        trades = engine.submit_order(buy)
        
        assert trades[0].fees_calculated
        assert trades[0].maker_fee is not None
        assert trades[0].taker_fee is not None