import time
import sys
from decimal import Decimal
from pathlib import Path
import statistics

sys.path.append(str(Path(__file__).parent.parent))

from src.matching_engine import MatchingEngine
from src.order import Order, OrderType, OrderSide
from src.fee_model import FeeModel


def benchmark_throughput(num_orders=10000):
    """Benchmark order processing throughput."""
    print(f"\n{'='*70}")
    print(f"THROUGHPUT BENCHMARK - {num_orders} orders")
    print(f"{'='*70}\n")
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    latencies = []
    
    start_time = time.time()
    
    for i in range(num_orders):
        side = OrderSide.BUY if i % 2 == 0 else OrderSide.SELL
        price = Decimal('50000') + Decimal(i % 100)
        
        order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=side,
            quantity=Decimal('0.01'),
            price=price
        )
        
        order_start = time.perf_counter()
        engine.submit_order(order)
        order_end = time.perf_counter()
        
        latencies.append((order_end - order_start) * 1000)
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    throughput = num_orders / elapsed
    avg_latency = statistics.mean(latencies)
    median_latency = statistics.median(latencies)
    p95_latency = statistics.quantiles(latencies, n=20)[18]
    p99_latency = statistics.quantiles(latencies, n=100)[98]
    
    print(f"Results:")
    print(f"  Total time: {elapsed:.2f} seconds")
    print(f"  Throughput: {throughput:.0f} orders/second")
    print(f"  Average latency: {avg_latency:.3f} ms")
    print(f"  Median latency: {median_latency:.3f} ms")
    print(f"  P95 latency: {p95_latency:.3f} ms")
    print(f"  P99 latency: {p99_latency:.3f} ms")
    
    stats = engine.get_statistics()
    print(f"\nEngine Statistics:")
    print(f"  Total trades: {stats['total_trades']}")
    print(f"  Book depth: {stats['bid_levels']} bids, {stats['ask_levels']} asks")


def benchmark_matching(num_trades=1000):
    """Benchmark matching engine performance."""
    print(f"\n{'='*70}")
    print(f"MATCHING BENCHMARK - {num_trades} trades")
    print(f"{'='*70}\n")
    
    engine = MatchingEngine("BTC-USDT", FeeModel())
    
    # Add resting orders
    for i in range(num_trades):
        sell_order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.LIMIT,
            side=OrderSide.SELL,
            quantity=Decimal('1.0'),
            price=Decimal('50000') + Decimal(i)
        )
        engine.submit_order(sell_order)
    
    # Execute matching orders
    start_time = time.time()
    
    for i in range(num_trades):
        buy_order = Order(
            symbol="BTC-USDT",
            order_type=OrderType.MARKET,
            side=OrderSide.BUY,
            quantity=Decimal('1.0')
        )
        engine.submit_order(buy_order)
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    trades_per_second = num_trades / elapsed
    
    print(f"Results:")
    print(f"  Total time: {elapsed:.2f} seconds")
    print(f"  Trades per second: {trades_per_second:.0f}")
    print(f"  Average time per trade: {(elapsed/num_trades)*1000:.3f} ms")


def main():
    """Run all benchmarks."""
    print("\n" + "="*70)
    print("CRYPTOCURRENCY MATCHING ENGINE - PERFORMANCE BENCHMARKS")
    print("="*70)
    
    benchmark_throughput(10000)
    benchmark_matching(1000)
    
    print("\n" + "="*70)
    print("BENCHMARKS COMPLETE")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()