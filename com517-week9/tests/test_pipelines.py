"""Aggregation: Table 1 types 10 to 13."""


def test_every_branch_is_listed_even_with_no_books(client):
    body = client.get("/branches").get_json()
    assert body["count"] == 5
    armagh = body["results"][0]
    assert armagh["code"] == "ARM"
    assert armagh["book_count"] == 0


def test_fiction_is_the_largest_genre(client):
    body = client.get("/genres/stats").get_json()
    assert body["count"] == 11
    assert body["results"][0] == {"genre": "Fiction", "books": 8, "average_pages": 376}


def test_best_rated_book_comes_first(client):
    body = client.get("/books/ratings").get_json()
    first = body["results"][0]
    assert first["book_id"] == "B12"
    assert first["band"] == "top rated"
