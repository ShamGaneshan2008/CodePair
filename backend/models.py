"""
In-memory models for CodeSync.

These are plain dicts/dataclasses for now. When you're ready to add
persistence, swap the stores here for SQLAlchemy models + Redis pub/sub
and the rest of the app doesn't need to change much.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import time
import uuid


@dataclass
class User:
    user_id: str
    username: str
    password_hash: str
    created_at: float = field(default_factory=time.time)

    def to_public(self) -> dict:
        return {"user_id": self.user_id, "username": self.username}


@dataclass
class ChatMessage:
    id: str
    username: str
    color: str
    text: str
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "color": self.color,
            "text": self.text,
            "ts": int(self.ts),
        }


@dataclass
class CodeRoom:
    room_id: str
    name: str
    owner: str
    files: Dict[str, str] = field(default_factory=lambda: {"main.py": "# Welcome to CodeSync!\nprint('Hello, world!')\n"})
    active_file: str = "main.py"
    members: List[str] = field(default_factory=list)
    chat: List[ChatMessage] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)

    def add_chat(self, msg: ChatMessage, max_history: int = 200):
        self.chat.append(msg)
        if len(self.chat) > max_history:
            self.chat = self.chat[-max_history:]

    def to_summary(self) -> dict:
        return {
            "room_id": self.room_id,
            "name": self.name,
            "owner": self.owner,
            "member_count": len(self.members),
            "file_count": len(self.files),
        }

    def to_detail(self) -> dict:
        return {
            "room_id": self.room_id,
            "name": self.name,
            "owner": self.owner,
            "files": list(self.files.keys()),
            "active_file": self.active_file,
        }


@dataclass
class Session:
    """Tracks one connected Socket.IO client."""
    sid: str
    username: str
    room_id: str
    color: str
    cursor_line: Optional[int] = None
    cursor_col: Optional[int] = None

    def to_presence(self) -> dict:
        return {"username": self.username, "color": self.color}


# Cursor colors — one per connected user, cycles on hash
CURSOR_COLORS = [
    "#FF5C8A", "#7C6FFF", "#00E5A0", "#FFB547",
    "#38BDF8", "#FB923C", "#A78BFA", "#34D399",
]

def pick_color(sid: str) -> str:
    return CURSOR_COLORS[hash(sid) % len(CURSOR_COLORS)]