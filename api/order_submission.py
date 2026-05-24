"""
REST API for Order Management
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator, Field
from decimal import Decimal
from typing import Optional, List, Dict
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.matching_engine import MatchingEngine
from src.order import Order, OrderType, OrderSide
from src.fee_model import FeeModel
from config.settings import Settings

app = FastAPI(
    title="Crypto Matching Engine API",
    description="REG NMS-inspired matching engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=Settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
engines: Dict[str, MatchingEngine] = {}
for symbol in Settings.SUPPORTED_SYMBOLS:
    engines[symbol] = MatchingEngine(symbol, FeeModel(
        maker_fee=Settings.MAKER_FEE,
        taker_fee=Settings.TAKER_FEE
    ))


class OrderRequest(BaseModel):
    symbol: str
    order_type: str
    side: str  
    quantity: str
    price: Optional[str] = None
    
    @validator('symbol')
    def validate_symbol(cls, v):
        if v not in Settings.SUPPORTED_SYMBOLS:
            raise ValueError(f'Unsupported symbol: {v}')
        return v
    
    @validator('order_type')
    def validate_order_type(cls, v):
        if v not in ['market', 'limit', 'ioc', 'fok']:
            raise ValueError('Invalid order type')
        return v


@app.post("/api/v1/orders")
async def submit_order(order_req: OrderRequest):
    """Submit a new order to the matching engine."""
    try:
        engine = engines[order_req.symbol]
        
        order = Order(
            symbol=order_req.symbol,
            order_type=OrderType(order_req.order_type),
            side=OrderSide(order_req.side),
            quantity=Decimal(order_req.quantity),
            price=Decimal(order_req.price) if order_req.price else None
        )
        
        trades = engine.submit_order(order)
        
        # SAVE STATE IMMEDIATELY IN THIS PROCESS
        from src.persistence import PersistenceManager
        pm = PersistenceManager()
        pm.save_engine_state(engine)
        
        return {
            "order_id": order.order_id,
            "status": order.status.value,
            "filled_quantity": str(order.filled_quantity),
            "remaining_quantity": str(order.remaining_quantity),
            "trades": [trade.to_dict() for trade in trades]
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/orderbook/{symbol}")
async def get_order_book(symbol: str, levels: int = 10):
    if symbol not in engines:
        raise HTTPException(status_code=404, detail="Symbol not found")
    
    engine = engines[symbol]
    best_bid, best_ask = engine.get_bbo()
    depth = engine.get_order_book_snapshot(levels)
    
    return {
        "symbol": symbol,
        "best_bid": str(best_bid) if best_bid else None,
        "best_ask": str(best_ask) if best_ask else None,
        "bids": depth["bids"],
        "asks": depth["asks"]
    }


@app.get("/api/v1/stats/{symbol}")
async def get_statistics(symbol: str):
    """Get engine statistics for a symbol."""
    if symbol not in engines:
        raise HTTPException(status_code=404, detail="Symbol not found")
    
    engine = engines[symbol]
    stats = engine.get_statistics()
    
    return stats


@app.get("/api/v1/bbo/{symbol}")
async def get_bbo(symbol: str):
    """Get Best Bid and Offer for a symbol."""
    if symbol not in engines:
        raise HTTPException(status_code=404, detail="Symbol not found")
    
    engine = engines[symbol]
    best_bid, best_ask = engine.get_bbo()
    
    return {
        "symbol": symbol,
        "best_bid": str(best_bid) if best_bid else None,
        "best_ask": str(best_ask) if best_ask else None,
        "spread": str(engine.order_book.get_spread()) if engine.order_book.get_spread() else None,
        "mid_price": str(engine.order_book.get_mid_price()) if engine.order_book.get_mid_price() else None
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "engines": len(engines)}
