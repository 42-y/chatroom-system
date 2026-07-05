from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from fastapi import WebSocket

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

logger = logging.getLogger("chatroom.ws")


class ConnectionManager:
    """Manages WebSocket connections, broadcasting, and private messaging."""

    def __init__(self) -> None:
        # user_id → (WebSocket, nickname)
        self._connections: dict[int, tuple[WebSocket, str]] = {}

    @property
    def online_users(self) -> list[int]:
        return list(self._connections.keys())

    @property
    def online_users_with_nicknames(self) -> list[dict]:
        return [{"id": uid, "nickname": nick} for uid, (_, nick) in self._connections.items()]

    async def connect(self, user_id: int, nickname: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections[user_id] = (ws, nickname)
        logger.info("User %s (%s) connected  |  online: %s", user_id, nickname, len(self._connections))
        await self._broadcast_user_list()

    async def disconnect(self, user_id: int) -> None:
        self._connections.pop(user_id, None)
        logger.info("User %s disconnected  |  online: %s", user_id, len(self._connections))
        await self._broadcast_user_list()

    async def broadcast(self, data: dict) -> None:
        """Send a message to every connected client."""
        packet = json.dumps({"type": "public", "data": data})
        dead: list[int] = []
        for uid, (ws, _) in self._connections.items():
            try:
                await ws.send_text(packet)
            except Exception:
                dead.append(uid)
        for uid in dead:
            await self.disconnect(uid)

    async def send_private(self, *, receiver_id: int, data: dict) -> bool:
        """Send a message to a specific user. Returns True if delivered."""
        entry = self._connections.get(receiver_id)
        if entry is None:
            return False
        ws = entry[0]
        try:
            await ws.send_text(json.dumps({"type": "private", "data": data}))
            return True
        except Exception:
            await self.disconnect(receiver_id)
            return False

    async def send_group(self, group_id: int, data: dict, member_ids: list[int]) -> None:
        """Broadcast a message to all online members of a group."""
        packet = json.dumps({"type": "group", "data": data})
        dead: list[int] = []
        for uid in member_ids:
            entry = self._connections.get(uid)
            if entry is None:
                continue
            ws = entry[0]
            try:
                await ws.send_text(packet)
            except Exception:
                dead.append(uid)
        for uid in dead:
            await self.disconnect(uid)

    async def send_system(self, user_id: int, data: dict) -> None:
        """Send a system message to a single user."""
        entry = self._connections.get(user_id)
        if entry is None:
            return
        ws = entry[0]
        try:
            await ws.send_text(json.dumps({"type": "system", "data": data}))
        except Exception:
            await self.disconnect(user_id)

    # ── helpers ──────────────────────────────────────────────────────────

    async def _broadcast_user_list(self) -> None:
        users = self.online_users_with_nicknames
        packet = json.dumps({"type": "online_users", "data": {"users": users}})
        dead: list[int] = []
        for uid, (ws, _) in self._connections.items():
            try:
                await ws.send_text(packet)
            except Exception:
                dead.append(uid)
        for uid in dead:
            await self.disconnect(uid)
