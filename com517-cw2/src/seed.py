from bson import json_util
import os
from pathlib import Path

from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))
db = client[os.getenv("MONGODB_DB")]

data_path = Path(__file__).resolve().parent.parent / "data" / "13-trails.json"

with open(data_path, encoding="utf-8") as file:
    data = json_util.loads(file.read())

for collection in ["trails", "parks", "walks"]:
    db[collection].delete_many({})
    db[collection].insert_many(data[collection])

    print(f"Seeded {db[collection].count_documents({})} {collection}")

db.trails.create_index([
    ("name", "text"),
    ("description", "text")
])

print("Text index created")
client.close()