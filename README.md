# Matching Engine

In-memory cryptocurrency matching engine with price-time priority, multiple order types, maker-taker fees, persistence snapshots, and REST/WebSocket interfaces.

## Features

- Price-time priority matching (FIFO within each price level)
- Order types: `market`, `limit`, `ioc`, `fok`
- Order lifecycle states: `new`, `partial_fill`, `filled`, `cancelled`, `rejected`
- Maker-taker fee model (maker rebate + taker fee by default)
- L2 depth snapshots and BBO (best bid/offer)
- Periodic and on-demand JSON state persistence
- FastAPI REST interface plus WebSocket endpoints
- Unit test coverage for core matching and order book behavior

## Repository Layout

```text
matching_engine/
|-- api/                  # FastAPI services
|-- config/               # Runtime settings and logging config
|-- data/                 # Runtime snapshots/trades (ignored by git)
|-- logs/                 # Runtime logs (ignored by git)
|-- scripts/              # Demo, benchmark, and client utilities
|-- src/                  # Core matching engine implementation
|-- tests/                # Unit tests
|-- main.py               # Process launcher (REST + WS + autosave)
`-- requirements.txt
```

## Requirements

- Python 3.10+

## Quick Start

```bash
git clone https://github.com/HexmonTechnology/matching_engine.git
cd matching_engine
python -m venv .venv
```

Activate virtual environment:

- Windows PowerShell:
  ```bash
  .\.venv\Scripts\Activate.ps1
  ```
- Linux/macOS:
  ```bash
  source .venv/bin/activate
  ```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start all services:

```bash
python main.py
```

This launches:

- REST API at `http://0.0.0.0:8000`
- WebSocket server at `ws://0.0.0.0:8001`
- Background auto-snapshot worker

## REST API

Interactive docs (Swagger UI): `http://localhost:8000/docs`

Core endpoints:

- `POST /api/v1/orders` - submit an order
- `GET /api/v1/orderbook/{symbol}` - L2 depth snapshot
- `GET /api/v1/bbo/{symbol}` - best bid/ask, spread, mid price
- `GET /api/v1/stats/{symbol}` - engine statistics
- `GET /health` - health check

Example order submission:

```bash
curl -X POST "http://localhost:8000/api/v1/orders" \
  -H "Content-Type: application/json" \
  -d "{\"symbol\":\"BTC-USDT\",\"order_type\":\"limit\",\"side\":\"buy\",\"quantity\":\"1.0\",\"price\":\"50000\"}"
```

## WebSocket Endpoints

- `ws://localhost:8001/ws/market-data/{symbol}`
- `ws://localhost:8001/ws/trades/{symbol}`

`/ws/market-data/{symbol}` currently streams periodic demo depth payloads.

## Running Tests

```bash
pytest
```

## Scripts

- `python scripts/demo.py` - interactive matching behavior walkthrough
- `python scripts/benchmark.py` - throughput and latency benchmark
- `python scripts/test_client.py` - REST/WebSocket client utility

## Configuration

Environment variables (optional):

- `ENGINE_MAX_ORDERS_PER_SEC` (default: `10000`)
- `ENGINE_MAX_BOOK_DEPTH` (default: `1000`)
- `ENGINE_MAKER_FEE` (default: `-0.0001`)
- `ENGINE_TAKER_FEE` (default: `0.0003`)
- `REST_API_HOST` (default: `0.0.0.0`)
- `REST_API_PORT` (default: `8000`)
- `WEBSOCKET_HOST` (default: `0.0.0.0`)
- `WEBSOCKET_PORT` (default: `8001`)
- `LOG_LEVEL` (default: `INFO`)

## Open Source Project Docs

- [Contributing Guide](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [API Notes](docs/API.md)
- [Changelog](CHANGELOG.md)

## License

MIT License. See [LICENSE](LICENSE).
