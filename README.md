# BlackBox
Different clues. Limited experiments. One hidden truth.

Create a room and share the link. Compare private clues, test symbols, then vote on a rule.

## Local play
Use Node 24 and Python 3.12.
```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
(cd frontend && npm ci && npm run build)
uvicorn app.main:app --app-dir backend --workers 1 --ws-max-size 4096
```
Open http://localhost:8000. Rooms live in one process and are lost on restart.

## Deploy
In Render choose New → Blueprint, connect this GitHub repository, select main and apply render.yaml. Keep the free Docker service on a single instance. Check /healthz and join from a second tab. The service may take a minute to wake.
