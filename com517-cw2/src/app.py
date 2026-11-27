import os
from bson import ObjectId
from flask import Flask, jsonify, request
from pymongo import MongoClient, ReturnDocument
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

client = MongoClient(os.getenv("MONGODB_URI"))
db = client[os.getenv("MONGODB_DB")]


@app.route("/trails", methods=["GET"])
def get_trails():
    results = list(db.trails.find({}, {
        "_id": 0,
        "trail_id": 1,
        "name": 1,
        "terrain": 1,
        "length_km": 1
    }))

    return jsonify(results), 200


@app.route("/trails/by-feature", methods=["GET"])
def get_by_feature():
    feature = request.args.get("feature", "").strip()

    if not feature:
        return jsonify({"error": "Feature is required"}), 400

    results = list(db.trails.find(
        {"features": feature},
        {"_id": 0}
    ))

    return jsonify(results), 200


@app.route("/trails/all-features", methods=["GET"])
def get_all_features():
    features = [
        feature.strip()
        for feature in request.args.get("features", "").split(",")
        if feature.strip()
    ]

    if not features:
        return jsonify({"error": "Features are required"}), 400

    results = list(db.trails.find(
        {"features": {"$all": features}},
        {"_id": 0}
    ))

    return jsonify(results), 200


@app.route("/trails/reviewed", methods=["GET"])
def get_reviewed_trails():
    walker = request.args.get("walker", "").strip()

    try:
        rating = int(request.args.get("rating", ""))
    except ValueError:
        return jsonify({"error": "Valid rating is required"}), 400

    if not walker or not 1 <= rating <= 5:
        return jsonify({"error": "Invalid walker or rating"}), 400

    results = list(db.trails.find({
        "reviews": {
            "$elemMatch": {
                "walker": walker,
                "rating": {"$gte": rating}
            }
        }
    }, {"_id": 0}))

    return jsonify(results), 200


@app.route("/parks", methods=["GET"])
def get_parks():
    pipeline = [
        {
            "$lookup": {
                "from": "trails",
                "localField": "code",
                "foreignField": "park",
                "as": "trails"
            }
        },
        {
            "$project": {
                "_id": 0,
                "trails._id": 0
            }
        }
    ]

    return jsonify(list(db.parks.aggregate(pipeline))), 200


@app.route("/trails/terrain/stats", methods=["GET"])
def get_terrain_stats():
    pipeline = [
        {
            "$group": {
                "_id": "$terrain",
                "count": {"$sum": 1},
                "total_length": {"$sum": "$length_km"},
                "average_length": {"$avg": "$length_km"}
            }
        },
        {"$sort": {"count": -1}}
    ]

    return jsonify(list(db.trails.aggregate(pipeline))), 200

@app.route("/trails/by-town", methods=["GET"])
def get_by_town():
    town = request.args.get("town", "").strip()

    if not town:
        return jsonify({"error": "Town is required"}), 400

    results = list(db.trails.find(
        {"start.town": town},
        {"_id": 0}
    ))

    return jsonify(results), 200


@app.route("/trails/by-range", methods=["GET"])
def get_by_range():
    try:
        minimum = float(request.args.get("min", ""))
        maximum = float(request.args.get("max", ""))
    except ValueError:
        return jsonify({"error": "Valid range is required"}), 400

    if not 0 <= minimum <= maximum:
        return jsonify({"error": "Invalid range"}), 400

    results = list(db.trails.find({
        "$and": [
            {"length_km": {"$gte": minimum, "$lte": maximum}},
            {"$or": [
                {"waymarked": True},
                {"terrain": "Coastal"}
            ]}
        ]
    }, {"_id": 0}))

    return jsonify(results), 200


@app.route("/trails/data-quality", methods=["GET"])
def get_data_quality():
    results = list(db.trails.find({
        "$or": [
            {"length_km": {"$exists": False}},
            {
                "length_km": {
                    "$exists": True,
                    "$not": {"$type": "number"}
                }
            }
        ]
    }, {"_id": 0}))

    return jsonify(results), 200


@app.route("/trails/paginated", methods=["GET"])
def get_paginated():
    try:
        page = int(request.args.get("page", 1))
        size = int(request.args.get("size", 10))
    except ValueError:
        return jsonify({"error": "Invalid pagination"}), 400

    if page < 1 or not 1 <= size <= 100:
        return jsonify({"error": "Invalid page or size"}), 400

    results = list(db.trails.find(
        {},
        {"_id": 0}
    ).sort([
        ("length_km", 1),
        ("trail_id", 1)
    ]).skip((page - 1) * size).limit(size))

    return jsonify(results), 200


@app.route("/trails/search", methods=["GET"])
def search_trails():
    term = request.args.get("q", "").strip()

    if not term:
        return jsonify({"error": "Search term is required"}), 400

    results = list(db.trails.find(
        {"$text": {"$search": term}},
        {
            "_id": 0,
            "name": 1,
            "description": 1,
            "score": {"$meta": "textScore"}
        }
    ).sort([("score", {"$meta": "textScore"})]))

    return jsonify(results), 200

@app.route("/trails/reviews", methods=["GET"])
def get_reviews():
    pipeline = [
        {"$unwind": "$reviews"},
        {
            "$project": {
                "_id": 0,
                "trail_id": 1,
                "name": 1,
                "walker": "$reviews.walker",
                "rating": "$reviews.rating"
            }
        }
    ]

    return jsonify(list(db.trails.aggregate(pipeline))), 200


@app.route("/trails/calculated", methods=["GET"])
def get_calculated():
    pipeline = [
        {
            "$addFields": {
                "length_metres": {
                    "$multiply": ["$length_km", 1000]
                },
                "estimated_hours": {
                    "$divide": ["$length_km", 4]
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "trail_id": 1,
                "name": 1,
                "length_km": 1,
                "length_metres": 1,
                "estimated_hours": 1
            }
        }
    ]

    return jsonify(list(db.trails.aggregate(pipeline))), 200


@app.route("/trails/bulk-update", methods=["PATCH"])
def bulk_update():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body required"}), 400

    terrain = data.get("terrain")
    waymarked = data.get("waymarked")
    increase = data.get("increase")

    if not isinstance(terrain, str) or not terrain.strip():
        return jsonify({"error": "Terrain is required"}), 400

    if not isinstance(waymarked, bool):
        return jsonify({"error": "Waymarked must be boolean"}), 400

    if type(increase) is not int or increase < 0:
        return jsonify({"error": "Invalid increase"}), 400

    result = db.trails.update_many(
        {"terrain": terrain},
        {
            "$set": {"waymarked": waymarked},
            "$inc": {"walkers_this_month": increase}
        }
    )

    return jsonify({
        "matched": result.matched_count,
        "modified": result.modified_count
    }), 200


@app.route("/trails/<trail_id>/features", methods=["PATCH"])
def update_features(trail_id):
    if not ObjectId.is_valid(trail_id):
        return jsonify({"error": "Invalid ObjectId"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body required"}), 400

    action = data.get("action")
    feature = data.get("feature")

    if not isinstance(feature, str) or not feature.strip():
        return jsonify({"error": "Feature is required"}), 400

    if action == "add":
        update = {"$addToSet": {"features": feature.strip()}}
    elif action == "remove":
        update = {"$pull": {"features": feature.strip()}}
    else:
        return jsonify({"error": "Invalid action"}), 400

    result = db.trails.find_one_and_update(
        {"_id": ObjectId(trail_id)},
        update,
        return_document=ReturnDocument.AFTER
    )

    if result is None:
        return jsonify({"error": "Trail not found"}), 404

    result["_id"] = str(result["_id"])

    return jsonify(result), 200

if __name__ == "__main__":
    app.run(debug=True, port=5001)