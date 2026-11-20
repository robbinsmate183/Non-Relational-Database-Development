"""Find queries: Table 1 types 1 to 9."""


def test_books_lists_all_fifteen_without_id(client):
    response = client.get("/books")
    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 15
    assert "_id" not in body["results"][0]


def test_unknown_book_is_404(client):
    response = client.get("/books/B99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "book not found"}


def test_by_genre_finds_three_mysteries(client):
    body = client.get("/books/by-genre?genre=Mystery").get_json()
    assert [book["book_id"] for book in body["results"]] == ["B01", "B06", "B13"]


def test_by_genre_is_case_sensitive(client):
    body = client.get("/books/by-genre?genre=mystery").get_json()
    assert body["count"] == 0


def test_by_genre_without_genre_is_400(client):
    response = client.get("/books/by-genre")
    assert response.status_code == 400
    assert response.get_json() == {"error": "genre is required"}


def test_all_genres_needs_every_genre(client):
    url = "/books/all-genres?genre=Non-fiction&genre=Computing&genre=Science"
    body = client.get(url).get_json()
    assert [book["book_id"] for book in body["results"]] == ["B05", "B09"]


def test_reviewed_by_ali_with_four_stars_or_more(client):
    body = client.get("/books/reviewed?reader=Ali&min_stars=4").get_json()
    assert body["count"] == 4


def test_reviewed_rejects_six_stars(client):
    response = client.get("/books/reviewed?reader=Ali&min_stars=6")
    assert response.status_code == 400


def test_by_country_uses_the_embedded_author(client):
    body = client.get("/books/by-country?country=Ireland").get_json()
    assert body["count"] == 4


def test_quick_or_new_defaults(client):
    body = client.get("/books/quick-or-new").get_json()
    assert body["count"] == 7


def test_quick_or_new_rejects_text(client):
    response = client.get("/books/quick-or-new?max_pages=abc")
    assert response.status_code == 400


def test_awards_finds_three(client):
    body = client.get("/books/awards").get_json()
    assert body["count"] == 3


def test_second_page_sorted_by_year(client):
    body = client.get("/books/page?page=2&size=5&sort=year").get_json()
    assert body["total"] == 15
    assert [book["year"] for book in body["results"]] == [2017, 2018, 2019, 2019, 2020]


def test_page_after_the_last_is_empty(client):
    body = client.get("/books/page?page=4&size=5").get_json()
    assert body["count"] == 0


def test_page_rejects_an_unknown_sort_field(client):
    response = client.get("/books/page?sort=price")
    assert response.status_code == 400


def test_search_without_words_is_400(client):
    response = client.get("/books/search")
    assert response.status_code == 400


def test_wrong_method_is_405(client):
    response = client.delete("/books")
    assert response.status_code == 405
