import os
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv
import resend

# ── 1. Setup & Config ─────────────────────────────────────────────────────────
load_dotenv()
GOOGLE_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
resend.api_key = os.getenv("RESEND_API_KEY")

app = FastAPI(title="QGET Google Maps Wrapper")

# ── 2. CORS ───────────────────────────────────────────────────────────────────
# Flutter web runs in the browser — the browser blocks fetch() to a different
# origin unless the server sends back Access-Control-Allow-Origin headers.
#
# Flutter web dev uses a random high port (e.g. localhost:52738) so a hardcoded
# list will never match. We use:
#   ENV=dev  → allow_origins=["*"]   (wildcard, safe on localhost only)
#   ENV=prod → allow_origins from CORS_ALLOWED_ORIGINS in .env (comma-separated)
#
# .env example:
#   ENV=dev
#   CORS_ALLOWED_ORIGINS=https://your-prod-domain.com
ENV = os.getenv("ENV", "dev")

if ENV == "dev":
    cors_origins = ["*"]
else:
    raw = os.getenv("CORS_ALLOWED_ORIGINS", "")
    cors_origins = [o.strip() for o in raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=ENV != "dev",   # credentials incompatible with wildcard
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# ── 3. Rate Limit Handler ─────────────────────────────────────────────────────
async def custom_rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Sends an email alert when the daily quota is hit."""
    try:
        resend.Emails.send({
            "from": "alerts@resend.dev",  # use your verified domain in prod
            "to": os.getenv("ADMIN_EMAIL"),
            "subject": "⚠️ QGET API Quota Alert",
            "html": (
                f"<strong>Quota Exceeded!</strong><br>"
                f"IP: {request.client.host} has hit the daily request limit."
            ),
        })
    except Exception as e:
        print(f"Alert failed: {e}")

    return JSONResponse(
        status_code=429,
        content={"error": "Daily limit reached. Admin notified."},
    )

app.add_exception_handler(RateLimitExceeded, custom_rate_limit_handler)

# ── 4. Health Check ───────────────────────────────────────────────────────────
# Called by the Flutter route editor on startup to confirm the wrapper is
# reachable. If this returns 200 all other endpoints should work.
@app.get("/health")
async def health():
    return {"status": "ok", "service": "QGET Google Maps Wrapper"}

# ── 5a. Reverse Geocoding  (lat/lng → street name) ───────────────────────────
@app.get("/geocode")
@limiter.limit("50/day")
async def get_street_name(request: Request, lat: float, lng: float):
    url = (
        f"https://maps.googleapis.com/maps/api/geocode/json"
        f"?latlng={lat},{lng}&key={GOOGLE_KEY}"
    )
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        data = resp.json()

        if data.get("status") == "OK":
            return {"street": data["results"][0]["formatted_address"]}

        raise HTTPException(
            status_code=400,
            detail=data.get("error_message", "Reverse geocoding failed"),
        )

# ── 5b. Forward Geocoding  (address string → lat/lng) ────────────────────────
# Called by Flutter route editor to resolve Start/End address fields into
# real map coordinates. Returns lat, lng and the cleaned formatted address.
@app.get("/forward-geocode")
@limiter.limit("500/day")
async def forward_geocode(request: Request, address: str):
    url = (
        f"https://maps.googleapis.com/maps/api/geocode/json"
        f"?address={address}&key={GOOGLE_KEY}"
    )
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        data = resp.json()

        if data.get("status") == "OK":
            location = data["results"][0]["geometry"]["location"]
            return {
                "lat":               location["lat"],
                "lng":               location["lng"],
                "formatted_address": data["results"][0]["formatted_address"],
            }

        raise HTTPException(
            status_code=400,
            detail=data.get("error_message", "Forward geocoding failed"),
        )

# ── 6. Directions Endpoint (Waypoints support) ────────────────────────────────
@app.get("/directions")
@limiter.limit("500/day")
async def get_route(
    request: Request,
    origin: str,
    destination: str,
    waypoints: str = "",
):
    """
    origin / destination: 'lat,lng'
    waypoints:            'lat,lng|lat,lng'  (pipe-separated, up to 23 middle points)
    Returns the full Google Directions API response — Flutter decodes
    routes[0].overview_polyline.points into LatLng list for the map.
    """
    url = "https://maps.googleapis.com/maps/api/directions/json"
    params = {
        "origin":      origin,
        "destination": destination,
        "waypoints":   waypoints,
        "key":         GOOGLE_KEY,
    }

    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        data = resp.json()

        if data.get("status") == "OK":
            return data

        raise HTTPException(
            status_code=400,
            detail=data.get("error_message", "Routing failed"),
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)