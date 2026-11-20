"""Create, update and delete."""

NEW_BOOK = {"book_id": "B16", "title": "Night Trains",
            "author": {"name": "Ana Silva", "country": "Portugal"},
            "genres": ["Fiction", "Travel"], "year": 2025, "pages": 220,
            "copies": 2, "branch": "ARM"}


def test_create_book(client):
    response = client.post("/books", json=NEW_BOOK)
    assert response.status_code == 201
    assert response.get_json()["available"] == 2


def test_create_the_same_book_twice_is_409(client):
    client.post("/books", json=NEW_BOOK)
    response = client.post("/books", json=NEW_BOOK)
    assert response.status_code == 409


def test_create_without_country_is_400(client):
    book = {**NEW_BOOK, "author": {"name": "Ana Silva"}}
    response = client.post("/books", json=book)
    assert response.status_code == 400


def test_create_with_year_as_text_is_400(client):
    response = client.post("/books", json={**NEW_BOOK, "year": "2025"})
    assert response.get_json() == {"error": "year must be a whole number"}


def test_update_title(client):
    response = client.patch("/books/B01", json={"title": "The Glass Harbour (new edition)"})
    assert response.status_code == 200
    assert response.get_json()["title"] == "The Glass Harbour (new edition)"


def test_update_a_field_that_is_not_editable_is_400(client):
    response = client.patch("/books/B01", json={"copies": 99})
    assert response.status_code == 400


def test_delete_then_delete_again(client):
    assert client.delete("/books/B15").status_code == 200
    assert client.delete("/books/B15").status_code == 404
