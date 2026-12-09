from __future__ import annotations

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from jose import JWTError

from app.core.security import decode_token, get_portal_type, get_user_assigned_block_ids
from app.db import SessionLocal
from app.models import User
from app.services.realtime import realtime_hub

router = APIRouter(tags=["realtime"])


@router.websocket("/api/ws/events")
async def websocket_events(websocket: WebSocket, token: str = Query(default="")) -> None:
    if not token:
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    client = None
    try:
        try:
            payload = decode_token(token)
            username = payload.get("sub")
        except JWTError:
            await websocket.close(code=4401)
            return

        user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
        if not user:
            await websocket.close(code=4401)
            return

        block_ids = get_user_assigned_block_ids(db, user)
        portal_type = get_portal_type(user.role)
        db.close()

        client = await realtime_hub.connect(
            websocket,
            user_id=user.id,
            role=user.role,
            portal_type=portal_type,
            assigned_block_ids=block_ids,
        )
        await websocket.send_json({"event": "connected", "portal_type": portal_type, "user_id": user.id})
        while True:
            # Keep connection open & reply to client pings
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text('{"event":"pong"}')
    except WebSocketDisconnect:
        pass
    finally:
        try:
            db.close()
        except Exception:
            pass
        if client is not None:
            realtime_hub.disconnect(client)
