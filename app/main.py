from __future__ import annotations
import os
from datetime import datetime, timezone

import json
import logging
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.auth import (
    create_access_token,
    hash_password,
    verify_password,
    get_current_user,
    get_current_user_ws,
)
from app.database import (
    get_db,
    init_db,
    create_user,
    get_user_by_id,
    get_user_by_email,
    get_user_by_nickname,
    get_all_users,
    save_message,
    get_message_by_id,
    get_recent_public_messages,
    get_user_recent_private_messages,
    search_messages,
    get_unread_private_messages,
    create_group,
    add_group_member,
    get_group_by_id,
    get_user_groups,
    get_group_members,
    is_group_member,
    get_recent_group_messages,
)
from app.models import (
    UserRegister, UserLogin, UserPublic, TokenResponse, MessageOut,
    GroupCreate, GroupOut, GroupMemberOut,
)
from app.websocket_manager import ConnectionManager
from app.security import SecurityHeadersMiddleware, sanitize_html
from app.rate_limiter import RESTRateLimiter, WSRateLimiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("chatroom")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = FastAPI(title="基于WebSocket+JWT的实时聊天室系统设计与安全增强实现", version="1.0.0")

origins_str = os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins_str.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


ws_manager = ConnectionManager()
rest_limiter = RESTRateLimiter(max_requests=20, window_seconds=60)
ws_limiter = WSRateLimiter(max_messages=20, window_seconds=1.0)

# track when each user last went offline (for offline message detection)
last_offline: dict[int, str] = {}


# ─── Lifecycle ───────────────────────────────────────────────────────────────

@app.on_event("startup")
async def on_startup() -> None:
    await init_db()
    logger.info("Database initialised")


# ─── REST endpoints ──────────────────────────────────────────────────────────

@app.post("/api/register", response_model=TokenResponse, status_code=201)
async def register(body: UserRegister, _: None = Depends(rest_limiter)) -> dict:
    db = await get_db()
    try:
        existing = await get_user_by_email(db, body.email)
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")
        existing = await get_user_by_nickname(db, body.nickname)
        if existing:
            raise HTTPException(status_code=409, detail="Nickname already taken")

        pwd_hash = hash_password(body.password)
        user_id = await create_user(db, body.nickname, body.email, pwd_hash)
        token = create_access_token(user_id)
        return {"access_token": token, "token_type": "bearer"}
    finally:
        await db.close()


@app.post("/api/login", response_model=TokenResponse)
async def login(body: UserLogin, _: None = Depends(rest_limiter)) -> dict:
    db = await get_db()
    try:
        user = await get_user_by_email(db, body.email)
        if not user or not verify_password(body.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token = create_access_token(user["id"])
        return {"access_token": token, "token_type": "bearer"}
    finally:
        await db.close()


@app.get("/api/users/me", response_model=UserPublic)
async def get_me(user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        user = await get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return UserPublic.model_validate(user)
    finally:
        await db.close()


@app.get("/api/users/online")
async def online_users() -> dict:
    return {"users": ws_manager.online_users_with_nicknames}


@app.get("/api/users/all", response_model=list[UserPublic])
async def all_users(user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        users = await get_all_users(db)
        return [UserPublic.model_validate(u) for u in users]
    finally:
        await db.close()


# ─── Group REST endpoints ────────────────────────────────────────────────────

@app.post("/api/groups", response_model=GroupOut, status_code=201)
async def create_group_endpoint(body: GroupCreate, user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        gid = await create_group(db, body.name, user_id)
        await add_group_member(db, gid, user_id)
        group = await get_group_by_id(db, gid)
        assert group is not None
        return GroupOut.model_validate(group)
    finally:
        await db.close()


@app.get("/api/groups", response_model=list[GroupOut])
async def list_user_groups(user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        groups = await get_user_groups(db, user_id)
        return [GroupOut.model_validate(g) for g in groups]
    finally:
        await db.close()


@app.post("/api/groups/{group_id}/join")
async def join_group(group_id: int, user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        group = await get_group_by_id(db, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        await add_group_member(db, group_id, user_id)
        return {"ok": True}
    finally:
        await db.close()


@app.get("/api/groups/{group_id}/members", response_model=list[GroupMemberOut])
async def list_group_members(group_id: int, user_id: int = Depends(get_current_user)):
    db = await get_db()
    try:
        group = await get_group_by_id(db, group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        members = await get_group_members(db, group_id)
        return [GroupMemberOut(**m) for m in members]
    finally:
        await db.close()


@app.get("/api/groups/{group_id}/messages", response_model=list[MessageOut])
async def group_messages_history(
    group_id: int,
    limit: int = Query(50, ge=1, le=200),
    user_id: int = Depends(get_current_user),
):
    db = await get_db()
    try:
        msgs = await get_recent_group_messages(db, group_id, limit=limit)
        return [MessageOut(**m) for m in msgs]
    finally:
        await db.close()


@app.get("/api/messages/history", response_model=list[MessageOut])
async def message_history(limit: int = Query(50, ge=1, le=200), user_id: int = Depends(get_current_user), _: None = Depends(rest_limiter)):
    db = await get_db()
    try:
        msgs = await get_recent_public_messages(db, limit=limit)
        return [MessageOut(**m) for m in msgs]
    finally:
        await db.close()


@app.get("/api/messages/search", response_model=list[MessageOut])
async def message_search(
    sender_id: int | None = None,
    keyword: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    user_id: int = Depends(get_current_user),
    _: None = Depends(rest_limiter),
):
    db = await get_db()
    try:
        # Append time suffix so date-only inputs cover the full day
        if start_time and len(start_time) == 10:
            start_time += " 00:00:00"
        if end_time and len(end_time) == 10:
            end_time += " 23:59:59"
        msgs = await search_messages(db, user_id=user_id, sender_id=sender_id, keyword=keyword, start_time=start_time, end_time=end_time)
        return [MessageOut(**m) for m in msgs]
    finally:
        await db.close()


# ─── WebSocket ───────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str = Query(...)):
    try:
        user_id = get_current_user_ws(token)
    except HTTPException:
        await ws.close(code=4001)
        return

    db = await get_db()
    try:
        user = await get_user_by_id(db, user_id)
        if not user:
            await ws.close(code=4001)
            return
        nickname = user["nickname"]
    finally:
        await db.close()

    await ws_manager.connect(user_id, nickname, ws)

    # ── send recent history ──
    db = await get_db()
    try:
        public_history = await get_recent_public_messages(db, limit=50)
        private_history = await get_user_recent_private_messages(db, user_id, limit=20)
        since = last_offline.get(user_id)
        unread = await get_unread_private_messages(db, user_id, since=since)
    finally:
        await db.close()
    # merge public + user's own private messages, sorted by time
    all_history = sorted(
        public_history + private_history,
        key=lambda m: m["created_at"] or "",
    )[-50:]
    await ws_manager.send_system(user_id, {"messages": [MessageOut(**m).model_dump(mode="json") for m in all_history]})
    if unread:
        await ws_manager.send_system(user_id, {"type": "unread", "messages": [MessageOut(**m).model_dump(mode="json") for m in unread]})

    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            content: str = data.get("content", "").strip()
            if not content:
                continue

            # ── rate-limit WebSocket messages per user ──
            if not ws_limiter.check(user_id):
                await ws_manager.send_system(user_id, {"message": "Message rate exceeded. Please slow down."})
                continue

            # ── sanitize message content (strip HTML tags) ──
            content = sanitize_html(content)

            receiver_id: int | None = data.get("receiver_id")
            group_id: int | None = data.get("group_id")

            # ── parse @nickname notation for private messages (only when not in group) ──
            if not receiver_id and not group_id and content.startswith("@"):
                parts = content[1:].split(" ", 1)
                target_nick = parts[0]
                db = await get_db()
                try:
                    target = await get_user_by_nickname(db, target_nick)
                finally:
                    await db.close()
                if target:
                    receiver_id = target["id"]
                    content = parts[1] if len(parts) > 1 else ""
                # if target not found, broadcast as public

            msg_data = {
                "sender_id": user_id,
                "sender_nickname": nickname,
                "content": content,
                "receiver_id": receiver_id,
                "group_id": group_id,
            }

            # verify group membership before saving
            if group_id:
                db_check = await get_db()
                try:
                    if not await is_group_member(db_check, group_id, user_id):
                        await ws_manager.send_system(user_id, {"message": "You are not a member of this group"})
                        continue
                finally:
                    await db_check.close()

            db = await get_db()
            try:
                msg_id = await save_message(db, sender_id=user_id, content=content, receiver_id=receiver_id, group_id=group_id)
                saved = await get_message_by_id(db, msg_id)
                if saved:
                    msg_data["id"] = saved["id"]
                    msg_data["created_at"] = saved["created_at"]
            finally:
                await db.close()

            if group_id:
                db2 = await get_db()
                try:
                    members = await get_group_members(db2, group_id)
                    member_ids = [m["id"] for m in members]
                finally:
                    await db2.close()
                await ws_manager.send_group(group_id, msg_data, member_ids)
            elif receiver_id:
                delivered = await ws_manager.send_private(receiver_id=receiver_id, data=msg_data)
                # also send a copy back to the sender
                await ws_manager.send_private(receiver_id=user_id, data=msg_data)
                if not delivered:
                    await ws_manager.send_system(user_id, {"type": "offline", "message": f"User {receiver_id} is offline, message saved"})
            else:
                await ws_manager.broadcast(msg_data)

    except (WebSocketDisconnect, Exception):
        pass
    finally:
        last_offline[user_id] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        await ws_manager.disconnect(user_id)
