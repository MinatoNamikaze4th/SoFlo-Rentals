"""
SoFlo Rentals — backend
------------------------
Serves rental property data (price history + availability), generates simple
trend-based predictions, ranks properties into recommendations, and proxies
chat questions to Claude.

Run locally:
    export ANTHROPIC_API_KEY="your-key-here"
    python3 -m uvicorn backend:app --reload

The ANTHROPIC_API_KEY is read from the environment only. Never hardcode it
in this file, in the frontend HTML, or commit it to git.
"""

import os
import random
import statistics
from datetime import date, timedelta
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler

import anthropic

app = FastAPI(title="SoFlo Rentals API")

# Allow the static frontend (served from anywhere — file://, Netlify, etc.)
# to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None

# ---------------------------------------------------------------------------
# Property catalog (starter set of 5, per the original spec — add more here
# as you scale up).
# ---------------------------------------------------------------------------

PROPERTIES = [
    {
        "id": "san-marco-boca-raton",
        "name": "San Marco Apartments",
        "city": "Boca Raton, FL",
        "beds": 2,
        "baths": 2,
        "sqft": 1198,
        "base_price": 2628,
        "image": "https://www.willowbridgepc.com/uploads/images/images/1336x1336G/775199/SanMarco-002.jpg?1717087326",
        "transit": "On N Military Trail — Palm Tran Route 3 (Palm Beach Gardens–Boca Raton).",
        "website": "https://www.sanmarcobocaraton.com/",
    },
    {
        "id": "mizner-court-boca-raton",
        "name": "Mizner Court Apartments",
        "city": "Boca Raton, FL",
        "beds": 1,
        "baths": 1,
        "sqft": 680,
        "base_price": 2008,
        "image": "https://www.willowbridgepc.com/uploads/images/images/1336x1336G/775333/19.jpg?1717096950",
        "transit": "On N Military Trail — Palm Tran Route 3 (Palm Beach Gardens–Boca Raton).",
        "website": "https://www.miznercourtapts.com/",
    },
    {
        "id": "fountains-delray-beach",
        "name": "The Fountains at Delray Beach",
        "city": "Delray Beach, FL",
        "beds": 2,
        "baths": 1,
        "sqft": 955,
        "base_price": 2359,
        "image": "https://www.willowbridgepc.com/uploads/images/images/1336x1336G/745108/1_Fountains_pool_overview.jpg?1686061965",
        "transit": "On S Military Trail — Palm Tran Route 3 (Military Trail corridor).",
        "website": "https://www.fountainsdelraybeach.com/",
    },
    {
        "id": "axis-delray-beach",
        "name": "AXIS Delray Beach",
        "city": "Delray Beach, FL",
        "beds": 1,
        "baths": 1,
        "sqft": 764,
        "base_price": 2348,
        "image": "https://axisdelraybeach.com/assets/images/cache/DSC3928-HDR-fe0dee3d8d2c1bd80b92539e48649810.jpg",
        "transit": "Near Lake Ida Rd — closest to Palm Tran Route 80 (Delray Crosstown via Lake Ida); confirm the exact stop at palmtran.org.",
        "website": "https://axisdelraybeach.com/",
    },
    {
        "id": "stella-boca-raton",
        "name": "Stella Boca Raton Apartments",
        "city": "Boca Raton, FL",
        "beds": 1,
        "baths": 1.5,
        "sqft": 886,
        "base_price": 1737,
        "image": "https://g5-assets-cld-res.cloudinary.com/image/upload/x_0,y_610,h_3360,w_6720,c_crop/q_auto,f_auto,c_fill,g_center,h_1000,w_2000/v1753460231/g5/g5-c-60my76eob-starwood-capital-fka-highmark-residential/g5-cl-1q0icjpmfr-starwood-capital-fka-highmark-residential-scg-global-holdings-l-l-c-boca-raton-fl/uploads/Arium_Boca_Raton_9_sfiylx.jpg",
        "transit": "Boca Del Mar area — nearest service is the Route 91/92 Boca Raton Crosstown corridors (Glades Rd / Palmetto Park Rd); confirm the exact stop at palmtran.org.",
        "website": "https://www.stellabocaratonapartments.com/",
    },
    {
        "id": "palm-haven-deer-creek",
        "name": "Palm Haven at Deer Creek",
        "city": "Deerfield Beach, FL",
        "beds": 1,
        "baths": 1,
        "sqft": 700,
        "base_price": 1900,
        "image": "https://cdn.prod.website-files.com/654a3becfc7b795510429eae/663de2f110025e4e53563682_06_gallery.webp",
        "transit": "In the free Deerfield Beach Express I/II community shuttle area, with connections to BCT Routes 10, 14, 20, 34, 48, 50 and the US1 Breeze.",
        "website": "https://www.liveatpalmhaven.com/",
    },
    {
        "id": "atlantic-east-delray",
        "name": "The Atlantic at East Delray",
        "city": "Delray Beach, FL",
        "beds": 1,
        "baths": 1,
        "sqft": 833,
        "base_price": 2080,
        "image": "https://sxxweb8cdn.cachefly.net/img/thumbnail.aspx?p=/common/uploads/zrs2019/386/media/9702538e-f637-4fd6-9d18-44edafbb0d33.jpg&w=0&h=0&extent=true&f=jpg",
        "transit": "Near W Atlantic Ave — closest to Palm Tran Route 81 (Delray Crosstown via Atlantic); confirm the exact stop at palmtran.org.",
        "website": "https://www.theatlanticateastdelraybeachfl.com/",
    },
    {
        "id": "waters-edge-delray-beach",
        "name": "Water's Edge Delray",
        "city": "Delray Beach, FL",
        "beds": 2,
        "baths": 1,
        "sqft": 833,
        "base_price": 2295,
        "image": "https://www.willowbridgepc.com/uploads/images/images/1336x1336G/746044/1_waters_pool_overview_1_1_.jpg?1686185589",
        "transit": "On N Congress Ave, near Palm Tran's South County hub — use the Palm Tran Trip Planner for the current Congress Ave route serving this stretch.",
        "website": "https://www.watersedgedelray.com/",
    },
]

# ---------------------------------------------------------------------------
# Data source
#
# The original spec calls for scraping a rental listing site daily at 9am.
# No specific source site was provided, so this is wired up as a pluggable
# fetch function you can point at a real listing API/site. Until then, it
# generates a stable, seeded 1-year daily history per property so the rest
# of the app (charts, prediction, recommendation) has real data shapes to
# work with.
# ---------------------------------------------------------------------------


def generate_price_history(prop: dict, days: int = 365) -> List[dict]:
    rng = random.Random(prop["id"])  # seeded per-property so it's stable across restarts
    base = prop["base_price"]
    history = []
    price = base
    today = date.today()
    for i in range(days, -1, -1):
        d = today - timedelta(days=i)
        # slow seasonal drift + small day-to-day noise
        seasonal = 60 * ((i % 180) / 180 - 0.5)
        noise = rng.uniform(-25, 25)
        price = max(base * 0.85, min(base * 1.2, price * 0.995 + (base + seasonal) * 0.005 + noise * 0.1))
        available = rng.randint(0, 4)
        history.append({
            "date": d.isoformat(),
            "price": round(price, 2),
            "available": available,
        })
    return history


def fetch_live_data(prop: dict) -> Optional[dict]:
    """
    Stub for the daily 9am live fetch. Replace this with a real scraper or
    API call against the source site, and return {"price": float,
    "available": int} for today. Returning None falls back to the
    generated series above.
    """
    return None


_HISTORY_CACHE = {p["id"]: generate_price_history(p) for p in PROPERTIES}


def refresh_daily():
    """Scheduled job: append/refresh today's data point for every property."""
    today_iso = date.today().isoformat()
    for prop in PROPERTIES:
        live = fetch_live_data(prop)
        history = _HISTORY_CACHE[prop["id"]]
        if history and history[-1]["date"] == today_iso:
            history.pop()
        if live:
            point = {"date": today_iso, **live}
        else:
            rng = random.Random(f"{prop['id']}-{today_iso}")
            last_price = history[-1]["price"] if history else prop["base_price"]
            point = {
                "date": today_iso,
                "price": round(last_price * rng.uniform(0.99, 1.01), 2),
                "available": rng.randint(0, 4),
            }
        history.append(point)


scheduler = BackgroundScheduler()
scheduler.add_job(refresh_daily, "cron", hour=9, minute=0)
scheduler.start()

# ---------------------------------------------------------------------------
# Prediction — simple linear trend over the trailing 90 days, projected
# forward 30 days. Swap in a heavier model later (Prophet, ARIMA, etc.)
# once you have real multi-year data.
# ---------------------------------------------------------------------------


def predict_next_30_days(history: List[dict]) -> List[dict]:
    window = history[-90:]
    n = len(window)
    xs = list(range(n))
    ys = [p["price"] for p in window]
    mean_x = statistics.mean(xs)
    mean_y = statistics.mean(ys)
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    var = sum((x - mean_x) ** 2 for x in xs) or 1
    slope = cov / var
    intercept = mean_y - slope * mean_x

    last_date = date.fromisoformat(window[-1]["date"])
    preds = []
    for i in range(1, 31):
        x = n - 1 + i
        y = slope * x + intercept
        preds.append({
            "date": (last_date + timedelta(days=i)).isoformat(),
            "predicted_price": round(max(y, 0), 2),
        })
    return preds


def score_property(prop: dict, history: List[dict], predictions: List[dict]) -> dict:
    current = history[-1]["price"]
    year_ago = history[0]["price"]
    trend_pct = (current - year_ago) / year_ago * 100
    predicted_30 = predictions[-1]["predicted_price"]
    forecast_pct = (predicted_30 - current) / current * 100
    avg_available = statistics.mean(p["available"] for p in history[-30:])

    # Lower current price relative to sqft, stable/falling forecast, and
    # higher availability all push the score up.
    price_per_sqft = current / prop["sqft"]
    score = (
        (1 / price_per_sqft) * 1000
        - forecast_pct * 2
        + avg_available * 3
    )
    return {
        "current_price": round(current, 2),
        "trend_pct_1yr": round(trend_pct, 2),
        "forecast_pct_30d": round(forecast_pct, 2),
        "avg_availability_30d": round(avg_available, 2),
        "price_per_sqft": round(price_per_sqft, 2),
        "score": round(score, 2),
    }


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


@app.get("/api/properties")
def list_properties():
    out = []
    for prop in PROPERTIES:
        history = _HISTORY_CACHE[prop["id"]]
        out.append({**prop, "history": history})
    return out


@app.get("/api/properties/{prop_id}")
def get_property(prop_id: str):
    prop = next((p for p in PROPERTIES if p["id"] == prop_id), None)
    if not prop:
        raise HTTPException(404, "Property not found")
    history = _HISTORY_CACHE[prop_id]
    predictions = predict_next_30_days(history)
    return {**prop, "history": history, "predictions": predictions}


@app.get("/api/recommend")
def recommend():
    results = []
    for prop in PROPERTIES:
        history = _HISTORY_CACHE[prop["id"]]
        predictions = predict_next_30_days(history)
        metrics = score_property(prop, history, predictions)
        results.append({**prop, **metrics})
    results.sort(key=lambda r: r["score"], reverse=True)
    for rank, r in enumerate(results, start=1):
        r["rank"] = rank
    return results


class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
def chat(req: ChatRequest):
    if not client:
        raise HTTPException(
            503,
            "ANTHROPIC_API_KEY is not set on the server. Set it as an "
            "environment variable (never in code) and restart the backend.",
        )
    recs = recommend()
    context_lines = [
        f"{r['rank']}. {r['name']} ({r['city']}) — ${r['current_price']}/mo, "
        f"{r['beds']}bd/{r['baths']}ba, 30-day forecast {r['forecast_pct_30d']:+.1f}%. "
        f"Transit: {r['transit']}"
        for r in recs
    ]
    system_prompt = (
        "You are a rental market assistant for South Florida properties near "
        "Delray Beach. Use the property data below to answer the user's "
        "question concisely. Transit notes are approximate nearest-corridor "
        "info, not live schedules — tell the user to confirm exact stops and "
        "times at palmtran.org or broward.org/BCT when it matters. Data:\n"
        + "\n".join(context_lines)
    )
    try:
        resp = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=500,
            system=system_prompt,
            messages=[{"role": "user", "content": req.message}],
        )
        text = "".join(block.text for block in resp.content if block.type == "text")
        return {"reply": text}
    except Exception as e:
        raise HTTPException(502, f"Claude API error: {e}")


@app.get("/api/health")
def health():
    return {"status": "ok", "properties": len(PROPERTIES), "claude_configured": bool(client)}
