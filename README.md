# SoFlo Rentals

Rental intelligence dashboard for South Florida properties near Delray Beach:
price history charts, a 30-day trend forecast, a scored recommendation
ranking, and a Claude-powered chat box for asking questions about the data.

## Files
- `backend.py` — FastAPI app: property data, prediction, recommendation, chat
- `index.html` — Home page: live stats, top pick, how-it-works
- `properties.html` — Property grid + 1-year price charts (Chart.js) + recommendations
- `chat.html` — Dedicated AI chat page, grounded in the live recommendation table
- `assets/style.css`, `assets/app.js` — Shared styles/behavior (nav, scroll reveal, status pill) across all three pages
- `requirements.txt` — Python dependencies

## 1. Run it locally

```bash
cd SoFlo
pip install -r requirements.txt

# Required only for the chat feature — get a key at console.anthropic.com
export ANTHROPIC_API_KEY="your-key-here"

python3 -m uvicorn backend:app --reload
```

Then open `index.html` directly in your browser (double-click it, or
`open index.html` on macOS) and use the nav to reach Properties/Chat. It
talks to `http://127.0.0.1:8000` by default.

**Never put your API key in the HTML file or commit it to git.** It only
belongs in the backend's environment.

## 2. Deploy it

**Backend → Render (or Railway / Fly.io — any host that runs a Python web service):**

1. Push this folder to a GitHub repo (`.gitignore` already excludes `.env` and logs).
2. On Render: New → Web Service → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn backend:app --host 0.0.0.0 --port $PORT`
5. Under Environment, add `ANTHROPIC_API_KEY` as a secret — not in any file.
6. Deploy. Note the resulting URL, e.g. `https://soflo-rentals.onrender.com`.

**Frontend → Netlify (or GitHub Pages / Vercel — any static host):**

1. Open `assets/app.js` and change the `API_BASE` constant at the top from
   `http://127.0.0.1:8000` to your Render URL — all three pages read from it.
2. Drag the whole folder (`index.html`, `properties.html`, `chat.html`,
   `assets/`) onto [app.netlify.com/drop](https://app.netlify.com/drop), or
   push it as a static site.

## Notes on the data

`fetch_live_data()` in `backend.py` is a stub — no specific rental listing
source was given, so the app currently generates a stable, seeded 1-year
history per property so the charts/prediction/recommendation pipeline has
real data shapes to work against. Point `fetch_live_data()` at a real
scraper or listings API when you have a source, and the scheduled 9:00 AM
job will pick it up automatically (`APScheduler`, already wired in).

## Scaling past 5 properties

Add entries to the `PROPERTIES` list in `backend.py` — everything else
(history generation, charts, prediction, scoring, chat context) works off
that list automatically.
