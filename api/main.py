from contextlib import asynccontextmanager
from typing import Annotated, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, Field

# Load the data once, when the file is read
users = pd.read_csv("data/carnet_users.csv")

# Sign-ups and upgrade rate per country, the largest country first
countries = users.groupby("country").agg(
    signups=("user_id", "count"),
    upgrade_rate=("upgraded", "mean"),
)
countries = countries.reset_index()
countries = countries.sort_values("signups", ascending=False)
countries["upgrade_rate"] = countries["upgrade_rate"].round(3)

# The models of the API, filled when the server starts
models = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once, when the server starts
    print("Loading the upgrade model...")
    models["upgrade"] = joblib.load("model/carnet_upgrade_model.joblib")
    print("Model ready")
    yield
    # Runs once, when the server stops
    models.clear()


description = """
The numbers of **Carnet**, for the product team and the mobile team.

Data: one row per user who signed up between January 2025 and October 2026.
Contact: the data team.
"""

tags_metadata = [
    {"name": "Welcome", "description": "Check that the API answers."},
    {"name": "Countries", "description": "Sign-ups and upgrade rate of each country."},
    {"name": "Users", "description": "The users of Carnet, one row per sign-up."},
    {"name": "Predictions", "description": "The upgrade model of the data team."},
]

app = FastAPI(
    title="Carnet API",
    description=description,
    version="1.0.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)


class CountryStats(BaseModel):
    country: str
    signups: int
    upgrade_rate: float


class User(BaseModel):
    user_id: int
    signup_date: str
    country: str
    device: str
    channel: str
    active_days_30d: int
    notes_30d: int
    shared_notes_30d: int
    upgraded: int


class UserProfile(BaseModel):
    device: Literal["iOS", "Android", "Web"]
    channel: Literal["App Store search", "Word of mouth", "Social ads", "Partner school"]
    active_days_30d: int = Field(ge=0, le=30, description="Days with a visit in 30 days")
    notes_30d: int = Field(ge=0, description="Notes written in 30 days")
    shared_notes_30d: int = Field(ge=0, description="Notes shared in 30 days")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "device": "iOS",
                    "channel": "Word of mouth",
                    "active_days_30d": 12,
                    "notes_30d": 20,
                    "shared_notes_30d": 2,
                }
            ]
        }
    }


class Prediction(BaseModel):
    upgrade_probability: float


@app.get("/", tags=["Welcome"])
def welcome():
    return {"message": "Welcome to the Carnet API. Read the documentation at /docs"}


@app.get("/countries", response_model=list[CountryStats], tags=["Countries"])
def list_countries():
    """Sign-ups and upgrade rate of every country, the largest first."""
    return countries.to_dict(orient="records")


@app.get("/countries/{country}", response_model=CountryStats, tags=["Countries"])
def get_country(country: Annotated[str, Path(description="Country code, such as DE")]):
    """Sign-ups and upgrade rate of one country."""
    rows = countries[countries["country"] == country]
    if len(rows) == 0:
        message = f"No country {country}. Use a code from GET /countries."
        raise HTTPException(status_code=404, detail=message)
    records = rows.to_dict(orient="records")
    return records[0]


@app.get("/users", response_model=list[User], tags=["Users"])
def list_users(
    country: Annotated[str | None, Query(description="Country code, such as DE")] = None,
    device: Annotated[str | None, Query(description="iOS, Android or Web")] = None,
    limit: Annotated[int, Query(ge=1, le=100, description="Number of users")] = 10,
):
    """The first users who signed up, with optional filters."""
    selection = users
    if country is not None:
        selection = selection[selection["country"] == country]
    if device is not None:
        selection = selection[selection["device"] == device]
    selection = selection.head(limit)
    return selection.to_dict(orient="records")


@app.get("/users/{user_id}", response_model=User, tags=["Users"])
def get_user(user_id: Annotated[int, Path(ge=1)]):
    """One user, found by its id."""
    rows = users[users["user_id"] == user_id]
    if len(rows) == 0:
        message = f"No user with id {user_id}."
        raise HTTPException(status_code=404, detail=message)
    records = rows.to_dict(orient="records")
    return records[0]


@app.post("/predict-upgrade", response_model=Prediction, tags=["Predictions"])
def predict_upgrade(profile: UserProfile):
    """Probability that a new user moves to Premium within 60 days.

    Send the activity of the user in their first 30 days.
    """
    model = models["upgrade"]
    values = profile.model_dump()
    row = pd.DataFrame([values])
    probabilities = model.predict_proba(row)
    probability = probabilities[0, 1]
    return {"upgrade_probability": round(probability, 3)}
