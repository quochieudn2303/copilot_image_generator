# Copilot ASCII Figure Lab

Small Flask app that triggers GitHub Copilot CLI to generate text-based figures into a `data/` folder, with a simple HTML UI to trigger and view results. Listens on `localhost:5001`.

## Setup
- Python 3.10+ recommended.
- Ensure GitHub Copilot CLI is installed and authenticated.
- Install deps:
  ```bash
  pip install -r requirements.txt
  ```

### Pointing to the Copilot executable (Windows)
If `copilot` is not on PATH, set an explicit location before starting the server, e.g.:
```powershell
$env:COPILOT_BIN = "C:\Users\<you>\AppData\Local\Programs\GitHub\Copilot\copilot.exe"
python app.py
```
Otherwise, make sure `copilot` is available on PATH.

## Run
```bash
python app.py
```
Then open http://localhost:5001/.

## How it works
- `/trigger` calls Copilot CLI (`copilot -p "<prompt>" --allow-all-tools --model <model>`) to write a timestamped figure file into `data/`.
- The UI shows Copilot’s stdout (usage, durations, model info). If Copilot fails, the backend returns an error and the UI reflects it.
- `/latest` returns the newest figure content; `/data/<file>` serves generated files directly.

## Notes
- Default model is `gpt-5.1-codex`; adjust in `app.py` if desired.
- Output is decoded as UTF-8 with `NO_COLOR=1` to keep the log clean in the UI.
