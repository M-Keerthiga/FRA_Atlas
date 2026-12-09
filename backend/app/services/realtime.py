from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


@dataclass
class ConnectedClient:
    websocket: WebSocket
    user_id: int
    role: str
    portal_type: str
    assigned_block_ids: set[int]


class RealtimeEventHub:
    """Thread-safe WebSocket event broadcaster supporting sync FastAPI route handlers."""

    def __init__(self) -> None:
        self._clients: list[ConnectedClient] = []
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(
        self,
        websocket: WebSocket,
        *,
        user_id: int,
        role: str,
        portal_type: str,
        assigned_block_ids: list[int],
    ) -> ConnectedClient:
        await websocket.accept()
        self._loop = asyncio.get_running_loop()
        client = ConnectedClient(
            websocket=websocket,
            user_id=user_id,
            role=role,
            portal_type=portal_type,
            assigned_block_ids=set(assigned_block_ids),
        )
        self._clients.append(client)
        return client

    def disconnect(self, client: ConnectedClient) -> None:
        if client in self._clients:
            self._clients.remove(client)

    def _should_receive(self, client: ConnectedClient, event: dict[str, Any]) -> bool:
        if client.role in {"super_admin", "system_admin", "state_admin", "state_officer"}:
            return True
        target_user_id = event.get("target_user_id")
        if target_user_id is not None and int(target_user_id) == client.user_id:
            return True
        if client.role == "block_officer":
            blk_id = event.get("block_id")
            if blk_id is not None and int(blk_id) in client.assigned_block_ids:
                return True
            if event.get("event") == "officer_assigned" and target_user_id == client.user_id:
                return True
            return False
        if client.role == "district_officer":
            return True
        return False

    async def broadcast_async(self, event: dict[str, Any]) -> None:
        payload = json.dumps({
            **event,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        stale: list[ConnectedClient] = []
        for client in list(self._clients):
            if not self._should_receive(client, event):
                continue
            try:
                await client.websocket.send_text(payload)
            except Exception:
                stale.append(client)
        for c in stale:
            self.disconnect(c)

    def publish_from_sync(self, event: dict[str, Any]) -> None:
        """Fire-and-forget broadcast from synchronous FastAPI endpoints."""
        if not self._loop or not self._clients:
            return
        try:
            asyncio.run_coroutine_threadsafe(self.broadcast_async(event), self._loop)
        except Exception:
            pass


realtime_hub = RealtimeEventHub()
