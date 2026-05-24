# CodePair

A real-time multiplayer coding platform. Multiple people can edit the same files simultaneously, see each other's cursors, run code, and chat — all in the browser.

Built with Flask + Socket.IO on the backend, plain HTML/CSS/JS on the frontend. No build step needed.

---

## Getting started

**Prerequisites:** Python 3.10+, Node.js (for running JS code in the sandbox)

```bash
# 1. Clone
git clone https://github.com/yourname/codesync
cd codesync

# 2. Backend
cd backend
cp .env.example .env          # edit the secrets
pip install -r requirements.txt
python app.py

# 3. Frontend
# Just open frontend/login.html in your browser.
# Or serve it with any static file server:
cd frontend
python -m http.server 8080
# then open http://localhost:8080/login.html
```

The backend runs on `http://localhost:5000` by default.

---

## Project structure

```
codesync/
├── backend/
│   ├── app.py          # Flask app — routes + Socket.IO events
│   ├── config.py       # All config in one place
│   ├── models.py       # User, CodeRoom, Session dataclasses
│   ├── utils.py        # Validation, code execution, helpers
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── login.html      # Auth (login + register)
│   ├── dashboard.html  # Room list, create, join
│   ├── index.html      # The actual editor
│   ├── style.css       # Shared styles
│   ├── app.js          # Shared utilities (toast, esc, etc.)
│   └── socket.js       # All Socket.IO wiring
│
├── .gitignore
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Features

- **Real-time code sync** — edits broadcast to everyone in the room within ~60ms
- **Live cursors** — see where your teammates are in the file
- **Code execution** — run Python, JavaScript, or Bash with a 10s timeout
- **In-room chat** — persists for the session, replayed to new joiners
- **File tree** — multiple files per room, switch files together
- **Auth** — JWT-based login/register, bcrypt passwords

---

## Configuration

All options live in `backend/.env`:

| Variable | Default | What it does |
|---|---|---|
| `SECRET_KEY` | `dev-secret...` | Flask session secret |
| `JWT_SECRET` | `jwt-dev-secret...` | JWT signing key |
| `DEBUG` | `true` | Flask debug mode |
| `PORT` | `5000` | Server port |
| `EXEC_TIMEOUT` | `10` | Code execution timeout (seconds) |
| `CORS_ORIGINS` | `*` | Allowed CORS origins |

---

## Production notes

The current setup is fine for dev and small teams. For production you'd want to:

- Replace in-memory dicts with PostgreSQL (SQLAlchemy) + Redis (for Socket.IO pub/sub across workers)
- Run the sandbox in an isolated Docker container with CPU/memory limits
- Put secrets in a proper secrets manager
- Add rate limiting on `/exec` and `/auth`
- Serve the frontend from a CDN or nginx

---

## License

MIT
