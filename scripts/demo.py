import sys
from decimal import Decimal
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.matching_engine import MatchingEngine
from src.order import Order, OrderType, OrderSide
from src.fee_model import FeeModel


def print_separator():
    print("\n" + "="*70 + "\n")


def print_order_book(engine):
    """Print current order book state."""
    print("Current Order Book:")
    print("-" * 70)
    
    depth = engine.get_order_book_snapshot(5)
    
    print("\nAsks (Sell Orders):")
    for price, qty in reversed(depth['asks']):
        print(f"  {qty:>10} @ ${price}")
    
    best_bid, best_ask = engine.get_bbo()
    spread = engine.order_book.get_spread()
    
    print(f"\n  === SPREAD: ${spread} ===")
    print(f"  Best Bid: ${best_bid} | Best Ask: ${best_ask}\n")
    
    print("Bids (Buy Orders):")
    for price, qty in depth['bids']:
        print(f"  {qty:>10} @ ${price}")
    
    print("\n" + "-"*70)


def demo_limit_orders():
    """Demonstrate limit order functionality."""
    print_separator()
    print("DEMO 1: Limit Orders")
    print_separator()
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    
    print("Adding sell limit orders...")
    for i in range(5):
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('1.0'),
            price=Decimal('50000') + Decimal(i * 10)
        )
        engine.submit_order(order)
        print(f"  ✓ Sell 1.0 @ ${order.price}")
    
    print("\nAdding buy limit orders...")
    for i in range(5):
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.BUY,
            quantity=Decimal('0.5'),
            price=Decimal('49990') - Decimal(i * 10)
        )
        engine.submit_order(order)
        print(f"  ✓ Buy 0.5 @ ${order.price}")
    
    print_order_book(engine)


def demo_market_orders():
    """Demonstrate market order functionality."""
    print_separator()
    print("DEMO 2: Market Orders")
    print_separator()
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    
    print("Adding sell liquidity...")
    for i in range(3):
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('2.0'),
            price=Decimal('50000') + Decimal(i * 5)
        )
        engine.submit_order(order)
    
    print_order_book(engine)
    
    print("\nExecuting market buy order for 4.0 BTC...")
    market_order = Order(
        symbol="BTC-USDT",
        order_type=OrderType.MARKET,
        side=OrderSide.BUY,
        quantity=Decimal('4.0')
    )
    
    trades = engine.submit_order(market_order)
    
    print(f"\n✓ Order filled: {market_order.filled_quantity} BTC")
    print(f"  Generated {len(trades)} trade(s):")
    for trade in trades:
        print(f"    - {trade.quantity} @ ${trade.price}")
    
    print_order_book(engine)


def demo_price_time_priority():
    """Demonstrate price-time priority."""
    print_separator()
    print("DEMO 3: Price-Time Priority")
    print_separator()
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    
    print("Adding orders at same price (time priority matters)...")
    
    orders = []
    for i in range(3):
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('1.0'),
            price=Decimal('50000')
        )
        engine.submit_order(order)
        orders.append(order)
        print(f"  Order {i+1}: {order.order_id[:8]}... @ $50,000")
    
    print("\nExecuting buy order...")
    buy_order = Order(
        symbol="BTC-USDT",
        order_type=OrderType.MARKET,
        side=OrderSide.BUY,
        quantity=Decimal('1.0')
    )
    
    trades = engine.submit_order(buy_order)
    
    print(f"\n✓ Matched with order: {trades[0].maker_order_id[:8]}...")
    print("  (First order had time priority)")


def demo_fok_order():
    """Demonstrate Fill-or-Kill orders."""
    print_separator()
    print("DEMO 4: Fill-or-Kill (FOK) Orders")
    print_separator()
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    
    print("Adding 2.0 BTC liquidity at $50,000...")
    order = Order(
        symbol="BTC-USDT",
        order_type=OrderType.LIMIT,
        side=OrderSide.SELL,
        quantity=Decimal('2.0'),
        price=Decimal('50000')
    )
    engine.submit_order(order)
    
    print("\nTrying FOK order for 3.0 BTC...")
    fok_order = Order(
        symbol="BTC-USDT",
        order_type=OrderType.FOK,
        side=OrderSide.BUY,
        quantity=Decimal('3.0'),
        price=Decimal('50000')
    )
    
    trades = engine.submit_order(fok_order)
    
    print(f"✗ Order killed (only 2.0 BTC available, needed 3.0)")
    print(f"  Status: {fok_order.status.value}")
    
    print("\nTrying FOK order for 2.0 BTC...")
    fok_order2 = Order(
        symbol="BTC-USDT",
        order_type=OrderType.FOK,
        side=OrderSide.BUY,
        quantity=Decimal('2.0'),
        price=Decimal('50000')
    )
    
    trades = engine.submit_order(fok_order2)
    
    print(f"✓ Order filled completely")
    print(f"  Status: {fok_order2.status.value}")
    print(f"  Filled: {fok_order2.filled_quantity} BTC")


def main():
    """Run all demos."""
    print("\n" + "="*70)
    print("CRYPTOCURRENCY MATCHING ENGINE - INTERACTIVE DEMO")
    print("="*70)
    
    demo_limit_orders()
    input("\nPress Enter to continue to next demo...")
    
    demo_market_orders()
    input("\nPress Enter to continue to next demo...")
    
    demo_price_time_priority()
    input("\nPress Enter to continue to next demo...")
    
    demo_fok_order()
    
    print_separator()
    print("DEMO COMPLETE")
    print_separator()


if __name__ == "__main__":
    main()