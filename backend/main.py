import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from database import init_db, save_message, get_messages

CHANNELS = ["Halo", "DotA"]


class ConnectionManager:
    def __init__(self):
        self.active: dict[str, list[tuple[WebSocket, str]]] = {ch: [] for ch in CHANNELS}

    async def connect(self, channel: str, ws: WebSocket, username: str):
        await ws.accept()
        self.active[channel].append((ws, username))

    def disconnect(self, channel: str, ws: WebSocket):
        self.active[channel] = [(w, u) for w, u in self.active[channel] if w is not ws]

    def get_users(self, channel: str) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for _, u in self.active[channel]:
            if u not in seen:
                seen.add(u)
                result.append(u)
        return result

    async def broadcast(self, channel: str, data: dict):
        for ws, _ in self.active[channel]:
            await ws.send_text(json.dumps(data))

    async def broadcast_users(self, channel: str):
        await self.broadcast(channel, {"type": "users", "users": self.get_users(channel)})


manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/channels")
async def list_channels():
    return CHANNELS


@app.get("/api/messages/{channel}")
async def messages(channel: str):
    return await get_messages(channel)


@app.websocket("/ws/{channel}")
async def websocket_endpoint(ws: WebSocket, channel: str, username: str = "Anonymous"):
    if channel not in CHANNELS:
        await ws.close(code=4000, reason="Invalid channel")
        return
    await manager.connect(channel, ws, username)
    await manager.broadcast_users(channel)
    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            msg = await save_message(channel, data["username"], data["content"])
            msg["type"] = "message"
            await manager.broadcast(channel, msg)
    except WebSocketDisconnect:
        manager.disconnect(channel, ws)
        await manager.broadcast_users(channel)
