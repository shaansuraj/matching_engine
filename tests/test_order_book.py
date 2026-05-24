import pytest
from decimal import Decimal

from src.order_book import OrderBook, PriceLevel
from src.order import Order, OrderType, OrderSide


class TestPriceLevel:
    """Test PriceLevel class."""
    
    def test_price_level_creation(self):
        """Test creating a price level."""
        level = PriceLevel(Decimal('50000'))
        
        assert level.price == Decimal('50000')
        assert level.order_count == 0
        assert level.total_quantity == Decimal('0')
        assert level.is_empty()
    
    def test_add_order_to_level(self):
        """Test adding orders to price level."""
        level = PriceLevel(Decimal('50000'))
        
        order1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50000'))
        order2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('2.0'), Decimal('50000'))
        
        level.add_order(order1)
        level.add_order(order2)
        
        assert level.order_count == 2
        assert level.total_quantity == Decimal('3.0')
        assert not level.is_empty()
    
    def test_fifo_ordering(self):
        """Test that orders maintain FIFO order."""
        level = PriceLevel(Decimal('50000'))
        
        order1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50000'))
        order2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('2.0'), Decimal('50000'))
        
        level.add_order(order1)
        level.add_order(order2)
        
        first = level.get_first_order()
        assert first.order_id == order1.order_id
    
    def test_remove_order_from_level(self):
        """Test removing orders from price level."""
        level = PriceLevel(Decimal('50000'))
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        level.add_order(order)
        assert level.order_count == 1
        
        level.remove_order(order)
        assert level.is_empty()
        assert level.total_quantity == Decimal('0')


class TestOrderBook:
    """Test OrderBook class."""
    
    def test_order_book_creation(self):
        """Test creating an order book."""
        book = OrderBook("BTC-USDT")
        
        assert book.symbol == "BTC-USDT"
        assert len(book.bids) == 0
        assert len(book.asks) == 0
        assert len(book.orders) == 0
    
    def test_add_buy_order(self):
        """Test adding a buy order to the book."""
        book = OrderBook("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        book.add_order(order)
        
        assert len(book.orders) == 1
        assert len(book.bids) == 1
        assert order.order_id in book.orders
    
    def test_add_sell_order(self):
        """Test adding a sell order to the book."""
        book = OrderBook("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                     Decimal('1.0'), Decimal('50100'))
        
        book.add_order(order)
        
        assert len(book.orders) == 1
        assert len(book.asks) == 1
    
    def test_remove_order(self):
        """Test removing an order from the book."""
        book = OrderBook("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        book.add_order(order)
        assert len(book.orders) == 1
        
        book.remove_order(order)
        assert len(book.orders) == 0
        assert len(book.bids) == 0
    
    def test_get_best_bid(self):
        """Test getting the best bid price."""
        book = OrderBook("BTC-USDT")
        
        order1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50000'))
        order2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50100'))
        
        book.add_order(order1)
        book.add_order(order2)
        
        # Best bid should be highest price
        assert book.get_best_bid() == Decimal('50100')
    
    def test_get_best_ask(self):
        """Test getting the best ask price."""
        book = OrderBook("BTC-USDT")
        
        order1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                      Decimal('1.0'), Decimal('50200'))
        order2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                      Decimal('1.0'), Decimal('50100'))
        
        book.add_order(order1)
        book.add_order(order2)
        
        # Best ask should be lowest price
        assert book.get_best_ask() == Decimal('50100')
    
    def test_get_bbo(self):
        """Test getting best bid and offer."""
        book = OrderBook("BTC-USDT")
        
        buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50100'))
        
        book.add_order(buy)
        book.add_order(sell)
        
        best_bid, best_ask = book.get_bbo()
        
        assert best_bid == Decimal('50000')
        assert best_ask == Decimal('50100')
    
    def test_get_spread(self):
        """Test calculating spread."""
        book = OrderBook("BTC-USDT")
        
        buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50100'))
        
        book.add_order(buy)
        book.add_order(sell)
        
        assert book.get_spread() == Decimal('100')
    
    def test_get_mid_price(self):
        """Test calculating mid price."""
        book = OrderBook("BTC-USDT")
        
        buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50100'))
        
        book.add_order(buy)
        book.add_order(sell)
        
        assert book.get_mid_price() == Decimal('50050')
    
    def test_order_book_depth(self):
        """Test getting order book depth."""
        book = OrderBook("BTC-USDT")
        
        # Add multiple price levels
        for i in range(5):
            buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                       Decimal('1.0'), Decimal('50000') - Decimal(i * 10))
            sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                        Decimal('1.0'), Decimal('50100') + Decimal(i * 10))
            book.add_order(buy)
            book.add_order(sell)
        
        depth = book.get_order_book_depth(3)
        
        assert len(depth['bids']) == 3
        assert len(depth['asks']) == 3
    
    def test_price_time_priority_bids(self):
        """Test that bids maintain price-time priority."""
        book = OrderBook("BTC-USDT")
        
        # Add orders at same price
        order1 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50000'))
        order2 = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                      Decimal('1.0'), Decimal('50000'))
        
        book.add_order(order1)
        book.add_order(order2)
        
        # First order should be first in queue
        level = book.bids[Decimal('50000')]
        first = level.get_first_order()
        
        assert first.order_id == order1.order_id
    
    def test_multiple_price_levels(self):
        """Test handling multiple price levels."""
        book = OrderBook("BTC-USDT")
        
        prices = [50000, 49990, 49980, 50010, 50020]
        
        for price in prices:
            if price < 50000:
                side = OrderSide.BUY
            else:
                side = OrderSide.SELL
                
            order = Order("BTC-USDT", OrderType.LIMIT, side,
                         Decimal('1.0'), Decimal(str(price)))
            book.add_order(order)
        
        assert len(book.bids) == 2  # 49990, 49980
        assert len(book.asks) == 3  # 50000, 50010, 50020
    
    def test_empty_price_level_cleanup(self):
        """Test that empty price levels are removed."""
        book = OrderBook("BTC-USDT")
        
        order = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                     Decimal('1.0'), Decimal('50000'))
        
        book.add_order(order)
        assert Decimal('50000') in book.bids
        
        book.remove_order(order)
        assert Decimal('50000') not in book.bids
    
    def test_get_total_quantities(self):
        """Test calculating total bid/ask quantities."""
        book = OrderBook("BTC-USDT")
        
        for i in range(3):
            buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                       Decimal('1.0'), Decimal('50000'))
            sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                        Decimal('2.0'), Decimal('50100'))
            book.add_order(buy)
            book.add_order(sell)
        
        assert book.get_total_bid_quantity() == Decimal('3.0')
        assert book.get_total_ask_quantity() == Decimal('6.0')
    
    def test_is_crossed(self):
        """Test detecting crossed book."""
        book = OrderBook("BTC-USDT")
        
        # Normal book
        buy = Order("BTC-USDT", OrderType.LIMIT, OrderSide.BUY,
                   Decimal('1.0'), Decimal('50000'))
        sell = Order("BTC-USDT", OrderType.LIMIT, OrderSide.SELL,
                    Decimal('1.0'), Decimal('50100'))
        
        book.add_order(buy)
        book.add_order(sell)
        
        assert not book.is_crossed()