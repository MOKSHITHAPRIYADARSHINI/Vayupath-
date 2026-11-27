from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import os
import sys

# Ensure Backend directory is in sys.path when running uvicorn from root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, engine
from routers.auth import router as auth_router
from routers.routes import router as routes_router
from routers.alerts import router as alerts_router
from routers.feedback import router as feedback_router

# Import Dashboard Services
from cpcb_service import get_all_stations, get_station_by_id_or_name, update_stations_from_openaq, get_data_source
from weather_services import fetch_live_weather, fetch_batch_weather
from LSTM_services import run_lstm_forecast, predict_all_stations


# Create database tables
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Air Quality Prediction Backend",
)


# Allow React frontend to communicate with FastAPI (local and Vercel production)
frontend_url = os.getenv("FRONTEND_URL", "")
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]
if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include existing authentication router
app.include_router(auth_router)
app.include_router(routes_router, prefix="/api")
app.include_router(alerts_router, prefix="/api")
app.include_router(feedback_router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    # Trigger initial OpenAQ update on startup so the data is cached immediately
    asyncio.create_task(update_stations_from_openaq())


# Root check
@app.get("/")
def root():
    return {
        "message": "Air Quality Prediction Backend is running"
    }


# =========================================================
# DASHBOARD API ENDPOINTS
# =========================================================

@app.get("/api/dashboard/stations")
async def list_stations():
    """Returns the list of all Delhi monitoring stations with coordinates and base AQI."""
    asyncio.create_task(update_stations_from_openaq())
    stations_list = get_all_stations()
    await predict_all_stations(stations_list)
    await fetch_batch_weather(stations_list)
    return {
        "stations": stations_list,
        "dataSource": get_data_source()
    }


@app.get("/api/dashboard/weather")
async def get_weather(lat: float = Query(28.6139), lng: float = Query(77.2090)):
    """Fetches real-time weather from Open-Meteo for the given coordinates."""
    return await fetch_live_weather(lat, lng)


@app.get("/api/dashboard/forecast")
async def get_station_forecast(station: str = Query("Alipur, Delhi - DPCC")):
    """
    Fetches weather and runs the trained LSTM model (+1h, +6h, +12h, +24h)
    for the selected monitoring station.
    """
    asyncio.create_task(update_stations_from_openaq())
    st_data = get_station_by_id_or_name(station)
    weather = await fetch_live_weather(st_data["lat"], st_data["lng"])
    forecast = await run_lstm_forecast(st_data["name"], st_data)
    
    return {
        "station": st_data,
        "weather": weather,
        "forecast": forecast,
        "dataSource": get_data_source()
    }