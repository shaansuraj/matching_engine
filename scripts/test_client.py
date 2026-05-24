import requests
import json
import time
from decimal import Decimal
import websocket
import threading


class MatchingEngineClient:
    """Client for interacting with the matching engine."""
    
    def __init__(self, rest_url="http://localhost:8000", ws_url="ws://localhost:8001"):
        self.rest_url = rest_url
        self.ws_url = ws_url
    
    def submit_order(self, symbol, order_type, side, quantity, price=None):
        """Submit an order to the matching engine."""
        url = f"{self.rest_url}/api/v1/orders"
        
        payload = {
            "symbol": symbol,
            "order_type": order_type,
            "side": side,
            "quantity": str(quantity)
        }
        
        if price is not None:
            payload["price"] = str(price)
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error submitting order: {e}")
            return None
    
    def get_order_book(self, symbol, levels=10):
        """Get order book depth."""
        url = f"{self.rest_url}/api/v1/orderbook/{symbol}"
        
        try:
            response = requests.get(url, params={"levels": levels})
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting order book: {e}")
            return None
    
    def get_bbo(self, symbol):
        """Get best bid and offer."""
        url = f"{self.rest_url}/api/v1/bbo/{symbol}"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting BBO: {e}")
            return None
    
    def get_statistics(self, symbol):
        """Get engine statistics."""
        url = f"{self.rest_url}/api/v1/stats/{symbol}"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting statistics: {e}")
            return None
    
    def subscribe_trades(self, symbol, callback):
        """Subscribe to trade stream via WebSocket."""
        ws_endpoint = f"{self.ws_url}/ws/trades/{symbol}"
        
        def on_message(ws, message):
            data = json.loads(message)
            callback(data)
        
        def on_error(ws, error):
            print(f"WebSocket error: {error}")
        
        def on_close(ws, close_status_code, close_msg):
            print("WebSocket connection closed")
        
        def on_open(ws):
            print(f"Connected to trade stream for {symbol}")
        
        ws = websocket.WebSocketApp(
            ws_endpoint,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        # Run in separate thread
        ws_thread = threading.Thread(target=ws.run_forever)
        ws_thread.daemon = True
        ws_thread.start()
        
        return ws


def demo_rest_api():
    """Demonstrate REST API usage."""
    print("\n" + "="*70)
    print("REST API DEMO")
    print("="*70 + "\n")
    
    client = MatchingEngineClient()
    symbol = "BTC-USDT"
    
    # Check health
    print("1. Checking API health...")
    try:
        response = requests.get("http://localhost:8000/health")
        print(f"   ✓ API is healthy: {response.json()}\n")
    except:
        print("   ✗ API is not running. Start it with: python main.py\n")
        return
    
    # Submit sell orders
    print("2. Submitting sell limit orders...")
    for i in range(3):
        price = 50000 + (i * 10)
        result = client.submit_order(symbol, "limit", "sell", 1.0, price)
        if result:
            print(f"   ✓ Sell order: {result['order_id'][:8]}... @ ${price}")
    print()
    
    # Get order book
    print("3. Getting order book...")
    book = client.get_order_book(symbol, levels=5)
    if book:
        print(f"   Best Bid: ${book['best_bid']}")
        print(f"   Best Ask: ${book['best_ask']}")
        print(f"   Asks: {len(book['asks'])} levels")
    print()
    
    # Submit buy order
    print("4. Submitting market buy order...")
    result = client.submit_order(symbol, "market", "buy", 0.5)
    if result:
        print(f"   ✓ Order: {result['order_id'][:8]}...")
        print(f"   Status: {result['status']}")
        print(f"   Filled: {result['filled_quantity']}")
        print(f"   Trades: {len(result['trades'])}")
    print()
    
    # Get statistics
    print("5. Getting statistics...")
    stats = client.get_statistics(symbol)
    if stats:
        print(f"   Total trades: {stats['total_trades']}")
        print(f"   Total volume: ${stats['total_volume']}")
        print(f"   Bid levels: {stats['bid_levels']}")
        print(f"   Ask levels: {stats['ask_levels']}")
    print()


def demo_websocket():
    """Demonstrate WebSocket usage."""
    print("\n" + "="*70)
    print("WEBSOCKET DEMO")
    print("="*70 + "\n")
    
    client = MatchingEngineClient()
    symbol = "BTC-USDT"
    
    print("Subscribing to trade stream...")
    print("(This will display trades in real-time)\n")
    
    def on_trade(data):
        if data.get('type') == 'trade':
            print(f"Trade: {data['quantity']} @ ${data['price']} ({data['aggressor_side']})")
    
    # Subscribe to trades
    ws = client.subscribe_trades(symbol, on_trade)
    
    # Submit some orders to generate trades
    print("Submitting orders to generate trades...\n")
    
    time.sleep(1)
    client.submit_order(symbol, "limit", "sell", 1.0, 50000)
    time.sleep(0.5)
    client.submit_order(symbol, "market", "buy", 1.0)
    
    # Wait for trades
    time.sleep(3)


def interactive_mode():
    """Interactive mode for manual testing."""
    print("\n" + "="*70)
    print("INTERACTIVE MODE")
    print("="*70 + "\n")
    
    client = MatchingEngineClient()
    
    print("Available commands:")
    print("  1. Submit order")
    print("  2. Get order book")
    print("  3. Get BBO")
    print("  4. Get statistics")
    print("  5. Exit")
    print()
    
    while True:
        try:
            choice = input("Enter command (1-5): ").strip()
            
            if choice == '1':
                symbol = input("Symbol (default BTC-USDT): ").strip() or "BTC-USDT"
                order_type = input("Type (market/limit/ioc/fok): ").strip()
                side = input("Side (buy/sell): ").strip()
                quantity = float(input("Quantity: ").strip())
                price = None
                
                if order_type != "market":
                    price = float(input("Price: ").strip())
                
                result = client.submit_order(symbol, order_type, side, quantity, price)
                print(f"\n{json.dumps(result, indent=2)}\n")
            
            elif choice == '2':
                symbol = input("Symbol (default BTC-USDT): ").strip() or "BTC-USDT"
                levels = int(input("Levels (default 10): ").strip() or "10")
                
                result = client.get_order_book(symbol, levels)
                print(f"\n{json.dumps(result, indent=2)}\n")
            
            elif choice == '3':
                symbol = input("Symbol (default BTC-USDT): ").strip() or "BTC-USDT"
                
                result = client.get_bbo(symbol)
                print(f"\n{json.dumps(result, indent=2)}\n")
            
            elif choice == '4':
                symbol = input("Symbol (default BTC-USDT): ").strip() or "BTC-USDT"
                
                result = client.get_statistics(symbol)
                print(f"\n{json.dumps(result, indent=2)}\n")
            
            elif choice == '5':
                print("Goodbye!")
                break
            
            else:
                print("Invalid command\n")
        
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}\n")


def main():
    """Main function."""
    print("\n" + "="*70)
    print("MATCHING ENGINE TEST CLIENT")
    print("="*70)
    
    print("\nSelect mode:")
    print("  1. REST API Demo")
    print("  2. WebSocket Demo")
    print("  3. Interactive Mode")
    
    try:
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            demo_rest_api()
        elif choice == '2':
            demo_websocket()
        elif choice == '3':
            interactive_mode()
        else:
            print("Invalid choice")
    
    except KeyboardInterrupt:
        print("\nGoodbye!")


if __name__ == "__main__":
    main()