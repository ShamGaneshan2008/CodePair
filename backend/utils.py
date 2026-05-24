import os
import re
import uuid
import subprocess
import tempfile
from typing import Tuple, Optional


SUPPORTED_LANGS = {
    "python":     {"ext": ".py",  "cmd": ["python3"]},
    "javascript": {"ext": ".js",  "cmd": ["node"]},
    "bash":       {"ext": ".sh",  "cmd": ["bash"]},
}

# Filenames we'll accept — letters, numbers, dots, dashes, underscores only
SAFE_FILENAME = re.compile(r'^[\w\-. ]+$')


def is_valid_username(name: str) -> Tuple[bool, str]:
    name = name.strip()
    if not name:
        return False, "Username can't be empty."
    if len(name) < 2:
        return False, "Username must be at least 2 characters."
    if len(name) > 30:
        return False, "Username can't be longer than 30 characters."
    if not re.match(r'^[a-zA-Z0-9_\-]+$', name):
        return False, "Username can only contain letters, numbers, _ and -"
    return True, ""


def is_valid_filename(name: str) -> Tuple[bool, str]:
    name = name.strip()
    if not name:
        return False, "Filename can't be empty."
    if len(name) > 80:
        return False, "Filename is too long."
    if not SAFE_FILENAME.match(name):
        return False, "Filename has invalid characters."
    if name.startswith('.'):
        return False, "Hidden files not allowed."
    return True, ""


def run_code(code: str, lang: str, timeout: int = 10, max_output: int = 50_000) -> dict:
    """
    Run code in a subprocess and return stdout/stderr/exit_code.
    Nothing fancy — no Docker, no namespaces. Good enough for a dev tool,
    not good enough for untrusted public execution.
    """
    cfg = SUPPORTED_LANGS.get(lang)
    if not cfg:
        return {"error": f"Language '{lang}' not supported.", "stdout": "", "stderr": "", "exit_code": -1}

    with tempfile.NamedTemporaryFile(suffix=cfg["ext"], mode="w", delete=False) as f:
        f.write(code)
        tmp = f.name

    try:
        result = subprocess.run(
            cfg["cmd"] + [tmp],
            capture_output=True, text=True, timeout=timeout
        )
        stdout = result.stdout[:max_output]
        stderr = result.stderr[:max_output]
        return {
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": result.returncode,
            "truncated": len(result.stdout) > max_output or len(result.stderr) > max_output,
        }
    except subprocess.TimeoutExpired:
        return {"error": f"Timed out after {timeout}s.", "stdout": "", "stderr": "", "exit_code": -1}
    except Exception as e:
        return {"error": str(e), "stdout": "", "stderr": "", "exit_code": -1}
    finally:
        os.unlink(tmp)


def ok(data: dict = None, status: int = 200):
    return (data or {}), status


def err(message: str, status: int = 400):
    return {"error": message}, status