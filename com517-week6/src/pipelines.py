
"""Week 6: aggregation pipelines."""

from pprint import pprint
from db import books, branches


def show(pipeline, collection=books, limit=5):
    results = list(collection.aggregate(pipeline))
    print(f"{len(results)} documents")
    for doc in results[:limit]:
        pprint(doc, sort_dicts=False)
    if len(results) > limit:
        print(f"... and {len(results) - limit} more")


# Task 2
books_per_genre = [
    {"$unwind": "$genres"},
    {"$group": {"_id": "$genres", "books": {"$sum": 1}}},
    {"$sort": {"books": -1, "_id": 1}},
]


# Task 3
stars_by_genre = [
    {"$match": {"year": {"$gte": 2015}}},
    {"$unwind": "$reviews"},
    {"$unwind": "$genres"},
    {"$group": {
        "_id": "$genres",
        "avg_stars": {"$avg": "$reviews.stars"},
        "review_count": {"$sum": 1}
    }},
    {"$sort": {"avg_stars": -1}}
]


# Task 4
b04 = [
    {"$match": {"book_id": "B04"}},
    {"$project": {"_id": 0, "book_id": 1, "title": 1, "year": 1}},
]

missing = [
    {"$match": {"year": {"$type": "string"}}},
    {"$project": {"_id": 0, "book_id": 1, "title": 1, "year": 1}},
]


# Task 5
totals = [
    {"$group": {"_id": None,
                "shortest": {"$min": "$pages"},
                "longest": {"$max": "$pages"},
                "average_pages": {"$avg": "$pages"},
                "copies": {"$sum": "$copies"},
                "available": {"$sum": "$available"}}},
]

by_country = [
    {"$group": {"_id": "$author.country",
                "books": {"$sum": 1},
                "titles": {"$push": "$title"}}},
    {"$sort": {"books": -1, "_id": 1}},
]


# Task 6
per_reader = [
    {"$unwind": "$reviews"},
    {"$group": {"_id": "$reviews.reader",
                "reviews": {"$sum": 1},
                "average": {"$avg": "$reviews.stars"}}},
    {"$sort": {"reviews": -1, "_id": 1}},
]

longest = [
    {"$sort": {"pages": -1}},
    {"$limit": 3},
    {"$project": {"_id": 0, "title": 1, "pages": 1}},
]


# Task 7
unwound = [
    {"$unwind": {"path": "$reviews", "preserveNullAndEmptyArrays": True}},
    {"$count": "documents"},
]

per_book = [
    {"$unwind": {"path": "$reviews", "preserveNullAndEmptyArrays": True}},
    {"$group": {"_id": "$title", "average": {"$avg": "$reviews.stars"}}},
    {"$sort": {"average": -1, "_id": 1}},
]


# Task 8
per_branch = [
    {"$group": {"_id": "$branch", "books": {"$sum": 1}}},
    {"$lookup": {"from": "branches", "localField": "_id",
                 "foreignField": "code", "as": "branch"}},
    {"$unwind": "$branch"},
    {"$project": {"_id": 0, "code": "$_id", "name": "$branch.name", "books": 1}},
    {"$sort": {"books": -1, "code": 1}},
]

branch_counts = [
    {"$lookup": {"from": "books", "localField": "code",
                 "foreignField": "branch", "as": "books"}},
    {"$project": {"_id": 0, "code": 1, "book_count": {"$size": "$books"}}},
]


# Task 9
broken_1 = [
    {"$unwind": "$genres"},
    {"$group": {"_id": "$genres", "books": {"$sum": 1}}},
]

broken_2 = [
    {"$unwind": "$reviews"},
    {"$group": {"_id": "$reviews.reader", "reviews": {"$sum": 1}}},
]

broken_3 = [
    {"$unwind": "$genres"},
    {"$group": {"_id": "$genres", "books": {"$sum": 1}}},
    {"$match": {"_id": "Fiction"}},
]


# Task 10
detective_books = [
    {"$match": {"$text": {"$search": "detective"}}},
    {"$project": {"_id": 0, "book_id": 1, "title": 1}},
    {"$sort": {"book_id": 1}},
]

database_books = [
    {"$match": {"$text": {"$search": "databases"}}},
    {"$project": {"_id": 0, "book_id": 1, "title": 1}},
    {"$sort": {"book_id": 1}},
]


# Task 11
ratings = [
    {"$addFields": {"rating": {"$avg": "$reviews.stars"}}},
    {"$addFields": {"verdict": {"$cond": [
        {"$eq": ["$rating", None]},
        "no reviews",
        {"$cond": [
            {"$gte": ["$rating", 4]},
            "recommended",
            "standard"
        ]}
    ]}}},
    {"$project": {"_id": 0, "title": 1, "verdict": 1,
                  "rating": {"$round": ["$rating", 1]}}},
    {"$sort": {"rating": -1, "title": 1}},
]


if __name__ == "__main__":
    print("\nTask 8 - All branches")
    show(branch_counts, branches)

    print("\nTask 10 - Detective books")
    show(detective_books)

    print("\nTask 10 - Database books")
    show(database_books)

    print("\nTask 11 - Ratings")
    show(ratings, limit=15)
