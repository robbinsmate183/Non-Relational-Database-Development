"""Rebuild the trips, operators and tickets collections from data/00-trips.json."""
from pathlib import Path

from bson import json_util

from db import db

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "00-trips.json"


def seed():
    data = json_util.loads(DATA.read_text(encoding="utf-8"))
    for name, docs in data.items():
        db[name].drop()
        db[name].insert_many(docs)
        print(f"Seeded {len(docs)} {name}")
    db["trips"].create_index("trip_id", unique=True)
    db["trips"].create_index([("name", "text"), ("description", "text")])
    db["operators"].create_index("code", unique=True)


if __name__ == "__main__":
    seed()
