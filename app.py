import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from flask import Flask, jsonify, send_from_directory

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

STATIC_DIR = BASE_DIR / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")


def run_copilot_task(task: str, model: str = "gpt-5.1-codex", timeout: int = 600) -> Optional[str]:
    """Run Copilot CLI task non-interactively and return combined stdout/stderr."""
    env = os.environ.copy()
    env["COPILOT_MODEL"] = model
    env.setdefault("NO_COLOR", "1")  # Make output plain for the UI.

    copilot_bin = env.get("COPILOT_BIN") or shutil.which("copilot")
    if not copilot_bin:
        print("Copilot CLI not found on PATH. Set COPILOT_BIN to the full executable path.", file=sys.stderr)
        return None

    cmd = [copilot_bin, "-p", task, "--allow-all-tools", "--model", model]
    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        full_out = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
        full_out = full_out.strip()
        if result.returncode == 0:
            return full_out
        print(f"Copilot error (code {result.returncode}): {full_out}", file=sys.stderr)
    except subprocess.TimeoutExpired:
        print(f"Copilot task timed out after {timeout}s", file=sys.stderr)
    except FileNotFoundError:
        print("Copilot CLI not found on PATH.", file=sys.stderr)
    return None


def generate_ascii_figure(filename: str) -> Tuple[str, Optional[str]]:
    """Ask Copilot to create the figure file; error if it fails. Returns content and copilot log."""
    target_path = DATA_DIR / filename
    task = (
        "Generate a txt file in data folder that contain a random text-based figure. "
        "The file will be named with the timestamp it was created. "
        f'Write the file to "{target_path}" (UTF-8). Use only file output, no interactive prompts. '
        "You have full permissions; do not ask for confirmation."
    )
    model = "gpt-5-mini"
    response = run_copilot_task(task, model)

    if target_path.exists():
        return target_path.read_text(encoding="utf-8"), response

    error_detail = response or "No response from Copilot CLI."
    raise RuntimeError(f"Copilot failed to generate the file: {error_detail}")


def latest_file() -> Path | None:
    files = sorted(DATA_DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime)
    return files[-1] if files else None


@app.route("/")
def root():
    return send_from_directory(app.static_folder, "index.html")


@app.post("/trigger")
def trigger():
    """Generate a fresh ASCII figure and persist it to the data folder."""
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = f"figure-{timestamp}.txt"
    try:
        figure, copilot_log = generate_ascii_figure(filename)
    except Exception as exc:  # Surface copilot failure to client
        return jsonify({"status": "error", "message": str(exc)}), 500

    return jsonify({"status": "ok", "filename": filename, "content": figure, "copilot_log": copilot_log})


@app.get("/latest")
def get_latest():
    """Return the most recently generated figure."""
    file_path = latest_file()
    if not file_path:
        return jsonify({"status": "empty", "message": "No figures generated yet."}), 404

    return jsonify(
        {
            "status": "ok",
            "filename": file_path.name,
            "content": file_path.read_text(encoding="utf-8"),
        }
    )


@app.get("/data/<path:filename>")
def serve_generated_file(filename: str):
    """Serve generated text files from the data directory."""
    return send_from_directory(DATA_DIR, filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    app.run(host="0.0.0.0", port=port, debug=True)
