# BlackBox
**Different clues. Limited experiments. One hidden truth.** Reverse engineer the unknown in a cooperative browser game. Each player has private evidence about a machine that turns two or three symbols into a number.

[Play BlackBox](https://blackbox-lab.onrender.com) · [Interview walkthrough](docs/WALKTHROUGH.md) · [Phone checklist](docs/MANUAL_TESTING.md)

The game runs on Render’s free plan. The first visit after inactivity can take about a minute while the server wakes up.

## How to play
1. **Gather your team.** Share the room code. Everyone joins on their own phone.
2. **Compare clues.** Each of you has different evidence about the same machine.
3. **Experiment carefully.** Your team shares a few credits. Test what you don't know yet.
4. **Decide together.** Vote for the rule that explains everything. A majority locks it in.

**Casual** supports one team of 2–6. **Office tournament** splits 4–60 players into balanced teams with a host dashboard. **Try solo** starts one coached beginner round.

## Choices
BlackBox is designed around distributed information and collective decision-making. Instead of rewarding individual knowledge alone, it encourages colleagues to communicate, combine evidence and make strategic decisions together under limited resources. This makes it especially suitable for workplace breaks and team events.

- React, strict TypeScript and React Router keep screen state and invite URLs simple. Vite builds the bundle.
- Tailwind and CSS handle responsive controls. Motion animates tests, Web Audio synthesizes feedback and qrcode.react draws invites.
- Python 3.12, FastAPI and Pydantic validate actions. One Uvicorn worker owns the clock, locks, scores and in-memory rooms.
- Seeded generation builds candidates before choosing the truth and verifies solvability. No LLM means deterministic checks, reproducible tournaments and no inference cost. Teams get equivalent shuffled puzzles with a synchronized reveal.

```mermaid
flowchart LR
  Phones <-->|WebSockets| API[FastAPI]
  API --> Engine[Room and team locks]
  Engine --> Views[Per-player snapshots]
  Views --> API
```

## Run locally
Use Python 3.12, Node 24, npm and Chrome. From the repo root run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
(cd frontend && npm ci && npm run build)
uvicorn app.main:app --app-dir backend --workers 1 --ws-max-size 4096
```

Open http://127.0.0.1:8000. To test, leave it running and use a second terminal.

```sh
source .venv/bin/activate
python -m pytest -q
(cd frontend && npm test && npx playwright test)
python scripts/load_test.py
```

## Deploy and limits
On Render select **New → Blueprint**, connect GitHub, grant access to **krishhj/blackbox**, choose **main**, review the free Docker service in `render.yaml` and apply. Keep one instance. Check `/healthz` and run `(cd frontend && BASE_URL=https://blackbox-lab.onrender.com npx playwright test -g solo)`.

Rooms expire after 30 idle minutes and disappear on restart or redeploy. No database or accounts. Local macOS arm64 loopback with one worker, 60 simulated players plus a host, 15 teams and three rounds measured 180 experiment acknowledgements, median 27.7 ms, p95 43.3 ms, maximum 44.7 ms, zero errors. The same test from this Mac to the free Render service completed all 180 requests with zero errors, median 500.5 ms, p95 856.1 ms and maximum 1088.4 ms. These results cover one simulated tournament per environment. Real phones remain unverified.

Five-round ramps stay advanced after round three. Removal is available in the lobby. The best test minimizes expected remaining candidates after clues. Award ties are shared. Scaling beyond one instance would require shared state, atomic updates and Redis pub/sub.
