from flask import Flask, jsonify, request
from pymongo.errors import DuplicateKeyError

from db import books, branches

app = Flask(__name__)

PUBLIC = {"_id": 0}  # never send ObjectIds to the client
SUMMARY = {"_id": 0, "book_id": 1, "title": 1, "author.name": 1, "year": 1}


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
    return jsonify({"message": "COM517 library API"})


@app.get("/books")
def list_books():
    """Type 1, projection: a short summary of every book."""
    found = list(books.find({}, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/<book_id>")
def get_book(book_id):
    book = books.find_one({"book_id": book_id}, PUBLIC)
    if book is None:
        return jsonify({"error": "book not found"}), 404
    return jsonify(book)


@app.get("/books/by-genre")
def by_genre():
    """Type 2, a single value in an array: ?genre=Mystery"""
    genre, error = text_arg("genre")
    if error:
        return bad_request(error)
    found = list(books.find({"genres": genre}, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/all-genres")
def all_genres():
    """Type 3, every listed value: ?genre=Fiction&genre=Mystery"""
    wanted = [g.strip() for g in request.args.getlist("genre") if g.strip()]
    if not wanted:
        return bad_request("give at least one genre")
    found = list(books.find({"genres": {"$all": wanted}}, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/reviewed")
def reviewed():
    """Type 4, one array element meeting several conditions: ?reader=Ali&min_stars=4"""
    reader, error = text_arg("reader")
    if error:
        return bad_request(error)
    min_stars, error = int_arg("min_stars", 1, 1, 5)
    if error:
        return bad_request(error)
    query = {"reviews": {"$elemMatch": {"reader": reader, "stars": {"$gte": min_stars}}}}
    found = list(books.find(query, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/by-country")
def by_country():
    """Type 5, a field inside an embedded document: ?country=Ireland"""
    country, error = text_arg("country")
    if error:
        return bad_request(error)
    found = list(books.find({"author.country": country}, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/quick-or-new")
def quick_or_new():
    """Type 6, ranges with alternatives: ?max_pages=250&since=2022"""
    max_pages, error = int_arg("max_pages", 250, 1, 2000)
    if error:
        return bad_request(error)
    since, error = int_arg("since", 2022, 1900, 2100)
    if error:
        return bad_request(error)
    query = {"$or": [{"pages": {"$lte": max_pages}}, {"year": {"$gte": since}}]}
    found = list(books.find(query, SUMMARY).sort("book_id", 1))
    return results(found)


@app.get("/books/awards")
def awards():
    """Type 7, field presence: books that have an award field."""
    projection = {**SUMMARY, "award.name": 1}
    found = list(books.find({"award": {"$exists": True}}, projection).sort("book_id", 1))
    return results(found)


SORTABLE = {"title", "year", "pages"}


@app.get("/books/page")
def page_of_books():
    """Type 8, sort, skip and limit: ?page=2&size=5&sort=year"""
    page, error = int_arg("page", 1, 1, 1000)
    if error:
        return bad_request(error)
    size, error = int_arg("size", 5, 1, 50)
    if error:
        return bad_request(error)
    sort = request.args.get("sort", "title")
    if sort not in SORTABLE:
        return bad_request("sort must be one of: pages, title, year")
    cursor = (books.find({}, SUMMARY)
              .sort([(sort, 1), ("book_id", 1)])
              .skip((page - 1) * size)
              .limit(size))
    found = list(cursor)
    return jsonify({"page": page, "size": size, "total": books.count_documents({}),
                    "count": len(found), "results": found})


@app.get("/books/search")
def search():
    """Type 9, text search on title and summary: ?q=database"""
    words, error = text_arg("q")
    if error:
        return bad_request(error)
    projection = {"_id": 0, "book_id": 1, "title": 1}
    found = list(books.find({"$text": {"$search": words}}, projection)
                 .sort([("score", {"$meta": "textScore"}), ("book_id", 1)]))
    return results(found)


# ---------------- Errors as JSON ----------------

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "not found"}), 404


@app.errorhandler(405)
def wrong_method(error):
    return jsonify({"error": "method not allowed"}), 405


# ---------------- Aggregation: Table 1 types 10 to 13 ----------------

@app.get("/branches")
def branches_with_books():
    """Type 10, a left outer join: each branch with the titles of its books."""
    pipeline = [
        {"$lookup": {"from": "books", "localField": "code",
                     "foreignField": "branch", "as": "books"}},
        {"$addFields": {"book_count": {"$size": "$books"}}},
        {"$sort": {"code": 1}},
        {"$project": {"_id": 0, "code": 1, "name": 1, "book_count": 1, "books.title": 1}},
    ]
    return results(list(branches.aggregate(pipeline)))


@app.get("/genres/stats")
def genre_stats():
    """Types 11 and 12: one document per genre, then count and average pages."""
    pipeline = [
        {"$unwind": "$genres"},
        {"$group": {"_id": "$genres", "books": {"$sum": 1},
                    "average_pages": {"$avg": "$pages"}}},
        {"$sort": {"books": -1, "_id": 1}},
        {"$project": {"_id": 0, "genre": "$_id", "books": 1,
                      "average_pages": {"$round": ["$average_pages", 0]}}},
    ]
    return results(list(books.aggregate(pipeline)))


@app.get("/books/ratings")
def ratings():
    """Type 13: each book's average rating, and a band chosen with $cond."""
    pipeline = [
        {"$addFields": {"average_rating": {"$avg": "$reviews.stars"},
                        "review_count": {"$size": {"$ifNull": ["$reviews", []]}}}},
        {"$addFields": {"band": {"$cond": [{"$gte": ["$average_rating", 4.5]},
                                           "top rated", "other"]}}},
        {"$sort": {"average_rating": -1, "book_id": 1}},
        {"$project": {"_id": 0, "book_id": 1, "title": 1, "review_count": 1, "band": 1,
                      "average_rating": {"$round": ["$average_rating", 1]}}},
    ]
    return results(list(books.aggregate(pipeline)))


# ---------------- Create, update, delete ----------------

def json_body():
    """The body as a dict, or None."""
    body = request.get_json(silent=True)
    if isinstance(body, dict):
        return body
    return None


def is_text(value):
    return isinstance(value, str) and value.strip() != ""


def is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


@app.post("/books")
def create_book():
    body = json_body()
    if body is None:
        return bad_request("send a JSON object")
    author = body.get("author")
    genres = body.get("genres")
    if not (is_text(body.get("book_id")) and is_text(body.get("title"))
            and isinstance(author, dict) and is_text(author.get("name"))
            and is_text(author.get("country"))):
        return bad_request("book_id, title, author.name and author.country are required")
    if not (isinstance(genres, list) and genres and all(is_text(g) for g in genres)):
        return bad_request("genres must be a list of text")
    for field in ("year", "pages", "copies"):
        if not is_whole(body.get(field)) or body[field] < 0:
            return bad_request(f"{field} must be a whole number")
    if branches.find_one({"code": body.get("branch")}) is None:
        return bad_request("branch must be an existing branch code")
    doc = {"book_id": body["book_id"], "title": body["title"],
           "author": {"name": author["name"], "country": author["country"]},
           "genres": genres, "year": body["year"], "pages": body["pages"],
           "copies": body["copies"], "available": body["copies"],
           "branch": body["branch"], "reviews": []}
    try:
        books.insert_one(doc)
    except DuplicateKeyError:
        return jsonify({"error": "a book with that book_id already exists"}), 409
    return jsonify(books.find_one({"book_id": doc["book_id"]}, PUBLIC)), 201


EDITABLE = {"title": str, "summary": str}


@app.patch("/books/<book_id>")
def update_book(book_id):
    body = json_body()
    if not body:
        return bad_request("send the fields to change")
    for field, value in body.items():
        if field not in EDITABLE:
            return bad_request(f"{field} cannot be changed")
        if not isinstance(value, EDITABLE[field]):
            return bad_request(f"{field} has the wrong type")
    result = books.update_one({"book_id": book_id}, {"$set": body})
    if result.matched_count == 0:
        return jsonify({"error": "book not found"}), 404
    return jsonify(books.find_one({"book_id": book_id}, PUBLIC))


@app.delete("/books/<book_id>")
def delete_book(book_id):
    result = books.delete_one({"book_id": book_id})
    if result.deleted_count == 0:
        return jsonify({"error": "book not found"}), 404
    return jsonify({"deleted": book_id})


if __name__ == "__main__":
    app.run(debug=True)
