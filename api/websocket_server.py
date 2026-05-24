"""
WebSocket Server for Real-time Market Data
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, List
import asyncio
import json
from datetime import datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

app = FastAPI(title="Matching Engine WebSocket Server")


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Dict[str, List[WebSocket]]] = {
            "market_data": {},
            "trades": {},
            "bbo": {}
        }
    
    async def connect(self, websocket: WebSocket, channel: str, symbol: str):
        await websocket.accept()
        
        if symbol not in self.active_connections[channel]:
            self.active_connections[channel][symbol] = []
        
        self.active_connections[channel][symbol].append(websocket)
    
    def disconnect(self, websocket: WebSocket, channel: str, symbol: str):
        if symbol in self.active_connections[channel]:
            if websocket in self.active_connections[channel][symbol]:
                self.active_connections[channel][symbol].remove(websocket)
    
    async def broadcast(self, message: dict, channel: str, symbol: str):
        if symbol not in self.active_connections[channel]:
            return
        
        dead_connections = []
        for connection in self.active_connections[channel][symbol]:
            try:
                await connection.send_json(message)
            except Exception:
                dead_connections.append(connection)
        
        for connection in dead_connections:
            self.disconnect(connection, channel, symbol)


manager = ConnectionManager()


@app.websocket("/ws/market-data/{symbol}")
async def market_data_websocket(websocket: WebSocket, symbol: str):
    await manager.connect(websocket, "market_data", symbol)
    
    try:
        while True:
            await asyncio.sleep(1)
            # Demo update
            update = {
                "type": "orderbook_update",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "symbol": symbol,
                "bids": [["50000.00", "1.5"], ["49999.50", "2.3"]],
                "asks": [["50001.00", "1.2"], ["50002.00", "3.1"]]
            }
            await websocket.send_json(update)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, "market_data", symbol)


@app.websocket("/ws/trades/{symbol}")  
async def trade_websocket(websocket: WebSocket, symbol: str):
    await manager.connect(websocket, "trades", symbol)
    
    try:
        while True:
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        manager.disconnect(websocket, "trades", symbol)
