"""Profile a collection: every field, how many documents have it, and its types."""
import sys

from db import db

PIPELINE = [
    {"$project": {"fields": {"$objectToArray": "$$ROOT"}}},  # each document as key/value pairs
    {"$unwind": "$fields"},                                   # one document per field
    {"$group": {"_id": "$fields.k",                           # group by field name
                "documents": {"$sum": 1},
                "types": {"$addToSet": {"$type": "$fields.v"}}}},
    {"$sort": {"_id": 1}},
]


def profile(name):
    collection = db[name]
    total = collection.count_documents({})
    print(f"{name}: {total} documents\n")
    print(f"{'field':<12}{'documents':>10}   types")
    for row in collection.aggregate(PIPELINE):
        print(f"{row['_id']:<12}{row['documents']:>10}   {', '.join(sorted(row['types']))}")


if __name__ == "__main__":
    profile(sys.argv[1] if len(sys.argv) > 1 else "books")
