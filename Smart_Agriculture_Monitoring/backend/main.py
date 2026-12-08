
from fastapi import FastAPI, HTTPException, Depends
from fastapi import UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field

import sqlite3
import hashlib
import secrets
import random
import os
import hmac
import urllib.request
import urllib.parse
import json

from pathlib import Path
from PIL import Image
from io import BytesIO
from ai_models.advanced import crop_model, yield_model, disease


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="AgriSmart",
    description="Smart Agriculture Monitoring System",
    version="1.0.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DB = Path(__file__).with_name("agri.db")

tokens = {}
security = HTTPBearer()


def db():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection


def password(p, s):
    return hashlib.pbkdf2_hmac(
        "sha256",
        p.encode(),
        bytes.fromhex(s),
        200000
    ).hex()


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

with db() as c:

    schema_path = (
        Path(__file__).parents[1]
        / "database"
        / "schema.sql"
    )

    c.executescript(
        schema_path.read_text(encoding="utf-8")
    )

    default_users = [
        ("admin@agri.local", "Admin123!", "admin"),
        ("farmer@agri.local", "Farmer123!", "farmer")
    ]

    for email, p, role in default_users:

        salt = secrets.token_hex(16)

        c.execute(
            """
            INSERT OR IGNORE INTO users
            (email, salt, password, role)
            VALUES (?, ?, ?, ?)
            """,
            (email, salt, password(p, salt), role)
        )


# ==========================================
# REQUEST MODELS
# ==========================================

class Login(BaseModel):
    email: str
    password: str


class Reading(BaseModel):
    moisture: float
    temperature: float
    humidity: float
    ph: float


class Pump(BaseModel):
    on: bool


class Crop(BaseModel):
    ph: float
    temperature: float
    humidity: float


class YieldInput(BaseModel):

    area: float = Field(gt=0, le=20)

    moisture: float = Field(
        ge=20,
        le=90
    )

    temperature: float = Field(
        ge=15,
        le=40
    )

    rainfall: float = Field(
        ge=0,
        le=250
    )


# ==========================================
# AUTHENTICATION
# ==========================================

def user(t=Depends(security)):

    u = tokens.get(t.credentials)

    if not u:
        raise HTTPException(
            status_code=401,
            detail="Please sign in"
        )

    return u


# ==========================================
# HOME API
# ==========================================

@app.get("/")
def home():

    return {
        "status": "success",
        "message": "AgriSmart Backend is Running",
        "documentation": "/docs"
    }


# ==========================================
# HEALTH CHECK API
# ==========================================

@app.get("/api/health")
def health():

    return {
        "status": "ok"
    }


# ==========================================
# FARMER REGISTRATION
# ==========================================

@app.post("/api/register")
def register(x: Login):

    if len(x.password) < 8 or "@" not in x.email:

        raise HTTPException(
            status_code=400,
            detail="Valid email and 8 character password required"
        )

    salt = secrets.token_hex(16)

    try:

        with db() as c:

            c.execute(
                """
                INSERT INTO users
                (email, salt, password, role)
                VALUES (?, ?, ?, ?)
                """,
                (
                    x.email.lower(),
                    salt,
                    password(x.password, salt),
                    "farmer"
                )
            )

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Email exists"
        )

    return {
        "ok": True
    }


# ==========================================
# FARMER AND ADMIN LOGIN
# ==========================================

@app.post("/api/login")
def login(x: Login):

    with db() as c:

        r = c.execute(
            "SELECT * FROM users WHERE email=?",
            (x.email.lower(),)
        ).fetchone()

    if not r or not hmac.compare_digest(
        r["password"],
        password(x.password, r["salt"])
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    token = secrets.token_urlsafe(32)

    tokens[token] = {
        "id": r["id"],
        "role": r["role"],
        "email": r["email"]
    }

    return {
        "token": token,
        **tokens[token]
    }


# ==========================================
# SAVE SENSOR READINGS
# ==========================================

@app.post("/api/readings")
def reading(x: Reading, u=Depends(user)):

    if not (
        0 <= x.moisture <= 100
        and 0 <= x.humidity <= 100
        and 0 <= x.ph <= 14
        and -40 <= x.temperature <= 70
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid sensor values"
        )

    with db() as c:

        c.execute(
            """
            INSERT INTO readings
            (user_id, moisture, temperature, humidity, ph)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                u["id"],
                x.moisture,
                x.temperature,
                x.humidity,
                x.ph
            )
        )

    return {
        "ok": True
    }


# ==========================================
# GET SENSOR READINGS
# ==========================================

@app.get("/api/readings")
def readings(u=Depends(user)):

    with db() as c:

        rows = c.execute(
            """
            SELECT * FROM readings
            WHERE user_id=?
            ORDER BY id DESC
            LIMIT 30
            """,
            (u["id"],)
        )

        return [dict(r) for r in rows]


# ==========================================
# SENSOR DATA SIMULATION
# ==========================================

@app.post("/api/simulate")
def simulate(u=Depends(user)):

    data = Reading(
        moisture=random.randint(15, 80),
        temperature=random.randint(20, 38),
        humidity=random.randint(35, 90),
        ph=round(random.uniform(5.5, 8), 1)
    )

    return reading(data, u)


# ==========================================
# IRRIGATION PUMP CONTROL
# ==========================================

@app.post("/api/pump")
def pump(x: Pump, u=Depends(user)):

    with db() as c:

        c.execute(
            """
            INSERT INTO irrigation
            (user_id, state)
            VALUES (?, ?)
            """,
            (u["id"], int(x.on))
        )

    return {
        "on": x.on,
        "simulated": True
    }


# ==========================================
# IRRIGATION PUMP STATUS
# ==========================================

@app.get("/api/pump")
def pump_state(u=Depends(user)):

    with db() as c:

        r = c.execute(
            """
            SELECT state FROM irrigation
            WHERE user_id=?
            ORDER BY id DESC
            LIMIT 1
            """,
            (u["id"],)
        ).fetchone()

    return {
        "on": bool(r[0]) if r else False
    }


# ==========================================
# RULE-BASED CROP RECOMMENDATION
# ==========================================

@app.post("/api/crop")
def crop(x: Crop, u=Depends(user)):

    from ai_models.crop_recommendation import recommend

    return recommend(
        x.ph,
        x.temperature,
        x.humidity
    )


# ==========================================
# MACHINE LEARNING CROP RECOMMENDATION
# ==========================================

@app.post("/api/ml-crop")
def ml_crop(x: Crop, u=Depends(user)):

    prediction = crop_model.predict([
        [
            x.ph,
            x.temperature,
            x.humidity
        ]
    ])[0]

    return {
        "crop": str(prediction),
        "method": "Random Forest trained on synthetic demo data"
    }


# ==========================================
# CROP YIELD PREDICTION
# ==========================================

@app.post("/api/yield")
def predict_yield(
    x: YieldInput,
    u=Depends(user)
):

    prediction = yield_model.predict([
        [
            x.area,
            x.moisture,
            x.temperature,
            x.rainfall
        ]
    ])[0]

    return {
        "tonnes": round(float(prediction), 2),
        "method": "Synthetic demo regression; not a farm forecast"
    }


# ==========================================
# PLANT DISEASE SCREENING
# ==========================================

@app.post("/api/disease")
async def plant(
    file: UploadFile = File(...),
    u=Depends(user)
):

    raw = await file.read(5_000_001)

    if len(raw) > 5_000_000:

        raise HTTPException(
            status_code=413,
            detail="Maximum 5 MB"
        )

    try:

        with Image.open(BytesIO(raw)) as im:

            if im.width * im.height > 12000000:
                raise ValueError("Image too large")

            return disease(im)

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid or oversized image"
        )


# ==========================================
# LIVE WEATHER API
# ==========================================

@app.get("/api/weather")
def weather(
    lat: float = 25.61,
    lon: float = 85.14,
    u=Depends(user)
):

    if not (
        -90 <= lat <= 90
        and -180 <= lon <= 180
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid coordinates"
        )

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation"
        ),
        "daily": "precipitation_sum",
        "timezone": "auto"
    }

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urllib.parse.urlencode(params)
    )

    try:

        with urllib.request.urlopen(
            url,
            timeout=10
        ) as response:

            return json.load(response)

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Weather provider unavailable"
        )


# ==========================================
# ESP32 HARDWARE INTEGRATION
# ==========================================

@app.post("/api/device/readings")
def device(
    x: Reading,
    x_device_key: str = Header(default="")
):

    key = os.environ.get(
        "AGRI_DEVICE_KEY",
        ""
    )

    if not key or not hmac.compare_digest(
        key,
        x_device_key
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid device key"
        )

    owner = os.environ.get(
        "AGRI_DEVICE_OWNER",
        "farmer@agri.local"
    )

    with db() as c:

        r = c.execute(
            "SELECT id FROM users WHERE email=?",
            (owner,)
        ).fetchone()

    if not r:

        raise HTTPException(
            status_code=404,
            detail="Device owner missing"
        )

    reading(
        x,
        {"id": r[0]}
    )

    return {
        "ok": True,
        "irrigation_advice": x.moisture < 30
    }


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.get("/api/admin")
def admin(u=Depends(user)):

    if u["role"] != "admin":

        raise HTTPException(
            status_code=403,
            detail="Admin only"
        )

    with db() as c:

        users = [
            dict(r)
            for r in c.execute(
                "SELECT id, email, role FROM users"
            )
        ]

        total_readings = c.execute(
            "SELECT count(*) FROM readings"
        ).fetchone()[0]

    return {
        "users": users,
        "readings": total_readings
    }
