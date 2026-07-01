# /effective-config service

Implements the 4-layer 12-factor config merge (defaults → config.development.yaml
→ .env → OS env `APP_*`) plus `?set=key=value` CLI overrides (highest
precedence, repeatable).

## Files
- `main.py` — the FastAPI app
- `config.development.yaml` — layer 2 (port: 8092, workers: 9)
- `.env` — layer 3 (APP_PORT, NUM_WORKERS→workers alias, APP_DEBUG, APP_API_KEY)
- `requirements.txt`

## Layer 4 — set these as real OS environment variables on your host
(not in a file — these represent OS-level env vars):

```
APP_PORT=8088
APP_WORKERS=12
APP_LOG_LEVEL=debug
APP_API_KEY=key-p08lrh3vwv
```

## Run locally
```bash
pip install -r requirements.txt
APP_PORT=8088 APP_WORKERS=12 APP_LOG_LEVEL=debug APP_API_KEY=key-p08lrh3vwv \
  uvicorn main:app --host 0.0.0.0 --port 8000
```

Verified locally, output matches spec exactly:
```
GET /effective-config
{"port":8088,"workers":12,"debug":false,"log_level":"debug","api_key":"****"}

GET /effective-config?set=port=9000&set=debug=true
{"port":9000,"workers":12,"debug":true,"log_level":"debug","api_key":"****"}
```

## Deploying to get a public URL

I can't spin up a live public server from this sandbox (no inbound network
access here), so you'll need to deploy this yourself — it only takes a
couple of minutes on a free-tier host. Any of these work well with FastAPI:

- **Render** (render.com) — new "Web Service", connect a repo or upload
  these files, build command `pip install -r requirements.txt`, start
  command `uvicorn main:app --host 0.0.0.0 --port $PORT`. Add the 4
  `APP_*` env vars above in the dashboard's Environment tab.
- **Railway** (railway.app) — similar flow, "New Project" → deploy from
  repo/files, set the same env vars.
- **Fly.io** — `fly launch` in this folder, then `fly secrets set
  APP_PORT=8088 APP_WORKERS=12 APP_LOG_LEVEL=debug APP_API_KEY=key-p08lrh3vwv`.

Once deployed, your endpoint will be something like:
`https://<your-app>.onrender.com/effective-config`

Paste that URL into the assignment field.
