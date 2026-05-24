# API Reference

Base REST URL: `http://localhost:8000`  
Base WebSocket URL: `ws://localhost:8001`

## REST Endpoints

### Health Check

- **Method:** `GET`
- **Path:** `/health`
- **Response:**

```json
{
  "status": "healthy",
  "engines": 10
}
```

### Submit Order

- **Method:** `POST`
- **Path:** `/api/v1/orders`
- **Body:**

```json
{
  "symbol": "BTC-USDT",
  "order_type": "limit",
  "side": "buy",
  "quantity": "1.0",
  "price": "50000"
}
```

`price` is required for `limit`, `ioc`, and `fok`; omitted for `market`.

- **Success Response:**

```json
{
  "order_id": "c5d6f0cb-c6f8-4ff8-82ad-37f4d39557a4",
  "status": "new",
  "filled_quantity": "0",
  "remaining_quantity": "1.00000000",
  "trades": []
}
```

### Get Order Book

- **Method:** `GET`
- **Path:** `/api/v1/orderbook/{symbol}`
- **Query:** `levels` (default `10`)
- **Response:**

```json
{
  "symbol": "BTC-USDT",
  "best_bid": "49999.00000000",
  "best_ask": "50001.00000000",
  "bids": [["49999.00000000", "2.50000000"]],
  "asks": [["50001.00000000", "1.00000000"]]
}
```

### Get BBO

- **Method:** `GET`
- **Path:** `/api/v1/bbo/{symbol}`
- **Response:**

```json
{
  "symbol": "BTC-USDT",
  "best_bid": "49999.00000000",
  "best_ask": "50001.00000000",
  "spread": "2.00000000",
  "mid_price": "50000.00000000"
}
```

### Get Symbol Stats

- **Method:** `GET`
- **Path:** `/api/v1/stats/{symbol}`
- **Response includes:** total trades, volume, levels, and quantities.

## WebSocket Endpoints

### Market Data Stream

- **Path:** `/ws/market-data/{symbol}`
- **Behavior:** emits periodic demo depth messages once per second.

Example payload:

```json
{
  "type": "orderbook_update",
  "timestamp": "2026-05-24T08:12:19.131Z",
  "symbol": "BTC-USDT",
  "bids": [["50000.00", "1.5"], ["49999.50", "2.3"]],
  "asks": [["50001.00", "1.2"], ["50002.00", "3.1"]]
}
```

### Trades Stream

- **Path:** `/ws/trades/{symbol}`
- **Behavior:** currently accepts and maintains live connections; trade event broadcasting is not yet emitted by default.

## Symbol List

Supported symbols are configured in `config/settings.py`:

- `BTC-USDT`
- `ETH-USDT`
- `BNB-USDT`
- `XRP-USDT`
- `ADA-USDT`
- `SOL-USDT`
- `DOT-USDT`
- `DOGE-USDT`
- `MATIC-USDT`
- `AVAX-USDT`
