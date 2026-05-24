import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    # App
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-please-change")
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"
    PORT = int(os.getenv("PORT", 5000))

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET", "jwt-dev-secret-please-change")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)

    # Execution sandbox limits
    EXEC_TIMEOUT_SECONDS = int(os.getenv("EXEC_TIMEOUT", 10))
    EXEC_MAX_OUTPUT_BYTES = 50_000  # 50KB output cap

    # Room limits (keeps things sane without a DB)
    MAX_FILES_PER_ROOM = 20
    MAX_CHAT_HISTORY = 200
    MAX_ROOMS_TOTAL = 500  # soft cap on in-memory rooms

    # CORS — in prod, replace * with your frontend domain
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")