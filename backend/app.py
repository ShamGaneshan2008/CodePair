"""
CodeSync — real-time multiplayer coding platform
Backend: Flask + Flask-SocketIO

Routes:
  POST /auth/register
  POST /auth/login
  POST /rooms
  GET  /rooms
  GET  /rooms/<room_id>
  POST /exec

Socket events (client → server):
  join_room, leave_room, code_change,
  cursor_move, chat_message, create_file, switch_file

Socket events (server → client):
  room_state, code_update, cursor_update, chat_message,
  user_joined, user_left, file_created, file_switched, error
"""

import uuid
from flask import Flask, request, jsonify
from flask_socketio import SocketIO, join_room, leave_room, emit
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity,
)

from config import Config
from models import User, CodeRoom, ChatMessage, Session, pick_color
from utils import is_valid_username, is_valid_filename, run_code, err

app = Flask(__name__)
app.config.from_object(Config)

CORS(app, resources={r"/*": {"origins": Config.CORS_ORIGINS}})
bcrypt   = Bcrypt(app)
jwt      = JWTManager(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# In-memory stores — swap for DB later
users:    dict = {}   # username  → User
rooms:    dict = {}   # room_id   → CodeRoom
sessions: dict = {}   # socket_id → Session


# ── Auth ───────────────────────────────────────────────────────────────

@app.route("/auth/register", methods=["POST"])
def register():
    data     = request.json or {}
    username = (data.get("username") or "").strip()
    password =  data.get("password") or ""

    ok_name, msg = is_valid_username(username)
    if not ok_name:
        return jsonify(err(msg)), 400
    if not password or len(password) < 4:
        return jsonify(err("Password must be at least 4 characters.")), 400
    if username in users:
        return jsonify(err("That username is already taken.")), 409

    users[username] = User(
        user_id=str(uuid.uuid4()),
        username=username,
        password_hash=bcrypt.generate_password_hash(password).decode(),
    )
    token = create_access_token(identity=username)
    return jsonify({"token": token, "username": username}), 201


@app.route("/auth/login", methods=["POST"])
def login():
    data     = request.json or {}
    username = (data.get("username") or "").strip()
    password =  data.get("password") or ""

    user = users.get(username)
    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify(err("Wrong username or password.")), 401

    token = create_access_token(identity=username)
    return jsonify({"token": token, "username": username}), 200


# ── Rooms ──────────────────────────────────────────────────────────────

@app.route("/rooms", methods=["POST"])
@jwt_required()
def create_room():
    if len(rooms) >= Config.MAX_ROOMS_TOTAL:
        return jsonify(err("Server is at room capacity right now.")), 503

    username = get_jwt_identity()
    data     = request.json or {}
    name     = (data.get("name") or "Untitled Room").strip()[:60]

    room_id = str(uuid.uuid4())[:8].upper()
    rooms[room_id] = CodeRoom(room_id=room_id, name=name, owner=username)
    return jsonify({"room_id": room_id, "name": name}), 201


@app.route("/rooms", methods=["GET"])
@jwt_required()
def list_rooms():
    username = get_jwt_identity()
    visible  = [
        r.to_summary() for r in rooms.values()
        if r.owner == username or username in r.members
    ]
    return jsonify(visible), 200


@app.route("/rooms/<room_id>", methods=["GET"])
@jwt_required()
def get_room(room_id):
    room = rooms.get(room_id)
    if not room:
        return jsonify(err("Room not found.")), 404
    return jsonify(room.to_detail()), 200


# ── Code execution ─────────────────────────────────────────────────────

@app.route("/exec", methods=["POST"])
@jwt_required()
def execute():
    data   = request.json or {}
    code   = data.get("code", "")
    lang   = data.get("lang", "python").lower()

    result = run_code(
        code, lang,
        timeout=Config.EXEC_TIMEOUT_SECONDS,
        max_output=Config.EXEC_MAX_OUTPUT_BYTES,
    )
    status = 408 if "Timed out" in (result.get("error") or "") else 200
    return jsonify(result), status


# ── Socket.IO events ───────────────────────────────────────────────────

@socketio.on("connect")
def on_connect():
    pass


@socketio.on("join_room")
def on_join(data):
    room_id  = data.get("room_id")
    username = data.get("username")
    sid      = request.sid

    room = rooms.get(room_id)
    if not room:
        emit("error", {"message": "Room not found."})
        return

    sessions[sid] = Session(
        sid=sid, username=username,
        room_id=room_id, color=pick_color(sid)
    )

    if username not in room.members and username != room.owner:
        room.members.append(username)

    join_room(room_id)

    emit("room_state", {
        "files":       room.files,
        "active_file": room.active_file,
        "chat":        [m.to_dict() for m in room.chat[-50:]],
        "members":     _online_members(room_id),
    })

    emit("user_joined", {
        "username": username,
        "color":    sessions[sid].color,
        "members":  _online_members(room_id),
    }, to=room_id, include_self=False)


@socketio.on("leave_room")
def on_leave(data):
    _disconnect(request.sid)


@socketio.on("disconnect")
def on_disconnect():
    _disconnect(request.sid)


@socketio.on("code_change")
def on_code_change(data):
    session = sessions.get(request.sid)
    if not session:
        return
    room = rooms.get(session.room_id)
    if not room:
        return

    filename = data.get("filename")
    content  = data.get("content")
    if filename not in (room.files or {}):
        return

    room.files[filename] = content
    emit("code_update", {
        "filename": filename,
        "content":  content,
        "from":     session.username,
    }, to=session.room_id, include_self=False)


@socketio.on("cursor_move")
def on_cursor(data):
    session = sessions.get(request.sid)
    if not session:
        return
    session.cursor_line = data.get("line")
    session.cursor_col  = data.get("col")
    emit("cursor_update", {
        "username": session.username,
        "color":    session.color,
        "line":     session.cursor_line,
        "col":      session.cursor_col,
        "filename": data.get("filename"),
    }, to=session.room_id, include_self=False)


@socketio.on("chat_message")
def on_chat(data):
    session = sessions.get(request.sid)
    if not session:
        return
    room = rooms.get(session.room_id)
    if not room:
        return

    text = (data.get("text") or "").strip()[:500]
    if not text:
        return

    msg = ChatMessage(
        id=str(uuid.uuid4()),
        username=session.username,
        color=session.color,
        text=text,
    )
    room.add_chat(msg, Config.MAX_CHAT_HISTORY)
    emit("chat_message", msg.to_dict(), to=session.room_id)


@socketio.on("create_file")
def on_create_file(data):
    session = sessions.get(request.sid)
    if not session:
        return
    room = rooms.get(session.room_id)
    if not room:
        return

    filename = (data.get("filename") or "").strip()
    ok_name, msg = is_valid_filename(filename)
    if not ok_name:
        emit("error", {"message": msg})
        return
    if filename in room.files:
        emit("error", {"message": "A file with that name already exists."})
        return
    if len(room.files) >= Config.MAX_FILES_PER_ROOM:
        emit("error", {"message": f"Rooms are capped at {Config.MAX_FILES_PER_ROOM} files."})
        return

    room.files[filename] = ""
    emit("file_created", {"filename": filename}, to=session.room_id)


@socketio.on("switch_file")
def on_switch_file(data):
    session = sessions.get(request.sid)
    if not session:
        return
    room = rooms.get(session.room_id)
    if not room:
        return

    filename = data.get("filename")
    if filename not in room.files:
        return

    room.active_file = filename
    emit("file_switched", {
        "filename": filename,
        "content":  room.files[filename],
        "by":       session.username,
    }, to=session.room_id)


# ── Helpers ────────────────────────────────────────────────────────────

def _online_members(room_id: str) -> list:
    return [
        s.to_presence()
        for s in sessions.values()
        if s.room_id == room_id
    ]


def _disconnect(sid: str):
    session = sessions.pop(sid, None)
    if not session:
        return
    leave_room(session.room_id)
    emit("user_left", {
        "username": session.username,
        "members":  _online_members(session.room_id),
    }, to=session.room_id)


if __name__ == "__main__":
    print(f"\n  CodeSync running → http://localhost:{Config.PORT}\n")
    socketio.run(app, host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)