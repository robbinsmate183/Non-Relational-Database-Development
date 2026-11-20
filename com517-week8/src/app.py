from flask import Flask, jsonify, request

from db import operators, trips

app = Flask(__name__)

PUBLIC = {"_id": 0}  # never send ObjectIds to the client
SUMMARY = {"_id": 0, "trip_id": 1, "name": 1, "trip_type": 1, "first_run_year": 1}


# ---------------- Helpers ----------------

def int_arg(name, default, low, high):
    """Read a whole-number query parameter. Returns (value, error)."""
    raw = request.args.get(name)
    if raw is None:
        return default, None
    if not raw.isdecimal() or not low <= int(raw) <= high:
        return None, f"{name} must be a whole number from {low} to {high}"
    return int(raw), None


def text_arg(name):
    """Read a required text query parameter. Returns (value, error)."""
    value = request.args.get(name, "").strip()
    if not value:
        return None, f"{name} is required"
    return value, None


def bad_request(message):
    return jsonify({"error": message}), 400


def results(found):
    return jsonify({"count": len(found), "results": found})


# ---------------- Find queries: Table 1 types 1 to 9 ----------------

@app.get("/")
def index():
    return jsonify({"message": "COM517 Week 8 practice: boat trips API"})


@app.get("/trips")
def list_trips():
    """Type 1, projection: a short summary of every trip."""
    found = list(trips.find({}, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/<trip_id>")
def get_trip(trip_id):
    trip = trips.find_one({"trip_id": trip_id}, PUBLIC)
    if trip is None:
        return jsonify({"error": "trip not found"}), 404
    return jsonify(trip)


@app.get("/trips/by-feature")
def by_feature():
    """Type 2, a single value in an array: ?feature=cafe"""
    feature, error = text_arg("feature")
    if error:
        return bad_request(error)
    found = list(trips.find({"features": feature}, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/all-features")
def all_features():
    """Type 3, every listed value in an array: ?features=cafe,toilets"""
    raw, error = text_arg("features")
    if error:
        return bad_request(error)
    wanted = [f.strip() for f in raw.split(",") if f.strip()]
    found = list(trips.find({"features": {"$all": wanted}}, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/reviewed")
def reviewed():
    """Type 4, one array element that matches two rules: ?passenger=Riley&min_rating=4"""
    passenger, error = text_arg("passenger")
    if error:
        return bad_request(error)
    min_rating, error = int_arg("min_rating", 4, 1, 5)
    if error:
        return bad_request(error)
    query = {"reviews": {"$elemMatch": {"passenger": passenger, "rating": {"$gte": min_rating}}}}
    found = list(trips.find(query, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/by-town")
def by_town():
    """Type 5, a field inside an embedded document: ?town=Kilbrook"""
    town, error = text_arg("town")
    if error:
        return bad_request(error)
    found = list(trips.find({"departure.town": town}, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/short-or-new")
def short_or_new():
    """Type 6, ranges with alternatives: ?max_minutes=60&min_year=2023"""
    max_minutes, error = int_arg("max_minutes", 60, 1, 600)
    if error:
        return bad_request(error)
    min_year, error = int_arg("min_year", 2023, 1900, 2100)
    if error:
        return bad_request(error)
    query = {"$or": [{"duration_minutes": {"$lte": max_minutes}},
                     {"first_run_year": {"$gte": min_year}}]}
    found = list(trips.find(query, SUMMARY).sort("trip_id", 1))
    return results(found)


@app.get("/trips/awards")
def awards():
    """Type 7, field presence: only the trips that have an award."""
    projection = {**SUMMARY, "award": 1}
    found = list(trips.find({"award": {"$exists": True}}, projection).sort("trip_id", 1))
    return results(found)


@app.get("/trips/page")
def page_of_trips():
    """Type 8, sort, skip and limit: ?page=2&size=10, dearest first"""
    page, error = int_arg("page", 1, 1, 100)
    if error:
        return bad_request(error)
    size, error = int_arg("size", 10, 1, 50)
    if error:
        return bad_request(error)
    projection = {**SUMMARY, "price_pounds": 1}
    found = list(trips.find({}, projection)
                 .sort([("price_pounds", -1), ("trip_id", 1)])
                 .skip((page - 1) * size).limit(size))
    return jsonify({"page": page, "size": size, "count": len(found), "results": found})


@app.get("/trips/search")
def search():
    """Type 9, text search on name and description: ?q=seals"""
    words, error = text_arg("q")
    if error:
        return bad_request(error)
    projection = {"_id": 0, "trip_id": 1, "name": 1}
    found = list(trips.find({"$text": {"$search": words}}, projection)
                 .sort([("score", {"$meta": "textScore"}), ("trip_id", 1)]))
    return results(found)


# ---------------- Errors as JSON ----------------

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "not found"}), 404


@app.errorhandler(405)
def wrong_method(error):
    return jsonify({"error": "method not allowed"}), 405



# ---------------- Aggregation: Table 1 types 10 to 13 ----------------

@app.get("/operators")
def operators_with_trips():
    pipeline = [
        {"$lookup": {"from": "trips", "localField": "code",
                     "foreignField": "operator", "as": "trips"}},
        {"$addFields": {"trip_count": {"$size": "$trips"}}},
        {"$sort": {"code": 1}},
        {"$project": {"_id": 0, "code": 1, "name": 1,
                      "trip_count": 1, "trips.name": 1}},
    ]
    return results(list(operators.aggregate(pipeline)))


@app.get("/features/stats")
def feature_stats():
    pipeline = [
        {"$unwind": "$features"},
        {"$group": {"_id": "$features", "trips": {"$sum": 1}}},
        {"$sort": {"trips": -1, "_id": 1}},
        {"$project": {"_id": 0, "feature": "$_id", "trips": 1}},
    ]
    return results(list(trips.aggregate(pipeline)))


@app.get("/trip-types/stats")
def trip_type_stats():
    pipeline = [
        {"$group": {"_id": "$trip_type", "trips": {"$sum": 1},
                    "average_price": {"$avg": "$price_pounds"}}},
        {"$sort": {"trips": -1, "_id": 1}},
        {"$project": {"_id": 0, "trip_type": "$_id", "trips": 1,
                      "average_price": {"$round": ["$average_price", 2]}}},
    ]
    return results(list(trips.aggregate(pipeline)))


@app.get("/trips/ratings")
def ratings():
    pipeline = [
        {"$addFields": {
            "average_rating": {"$avg": "$reviews.rating"},
            "review_count": {"$size": {"$ifNull": ["$reviews", []]}}
        }},
        {"$addFields": {
            "band": {"$cond": [
                {"$gte": ["$average_rating", 4]},
                "highly rated", "other"
            ]}
        }},
        {"$sort": {"average_rating": -1, "trip_id": 1}},
        {"$project": {"_id": 0, "trip_id": 1, "name": 1,
                      "review_count": 1, "band": 1,
                      "average_rating": {"$round": ["$average_rating", 1]}}},
    ]
    return results(list(trips.aggregate(pipeline)))


# ---------------- Updates: Table 1 type 14 ----------------

@app.post("/operators/<code>/promote")
def promote(code):
    if operators.find_one({"code": code}) is None:
        return jsonify({"error": "operator not found"}), 404

    result = trips.update_many(
        {"operator": code, "running_this_week": True},
        {"$inc": {"bookings_this_season": 100}}
    )

    return jsonify({
        "matched": result.matched_count,
        "modified": result.modified_count
    })



# ---------------- Type 15: Modify arrays ----------------

@app.put("/trips/<trip_id>/features/<feature>")
def add_feature(trip_id, feature):
    result = trips.update_one(
        {"trip_id": trip_id},
        {"$addToSet": {"features": feature}}
    )

    if result.matched_count == 0:
        return jsonify({"error": "trip not found"}), 404

    found = trips.find_one(
        {"trip_id": trip_id},
        {"_id": 0, "trip_id": 1, "features": 1}
    )
    return jsonify(found)


@app.delete("/trips/<trip_id>/features/<feature>")
def remove_feature(trip_id, feature):
    result = trips.update_one(
        {"trip_id": trip_id},
        {"$pull": {"features": feature}}
    )

    if result.matched_count == 0:
        return jsonify({"error": "trip not found"}), 404

    found = trips.find_one(
        {"trip_id": trip_id},
        {"_id": 0, "trip_id": 1, "features": 1}
    )
    return jsonify(found)


if __name__ == "__main__":
    app.run(debug=True, port=5001)


