# Library API

A Flask REST API over a MongoDB library: 15 books and 5 branches. It is the COM517 practice
project; your Coursework 2 API follows the same structure with its own dataset.

## Requirements

- Python 3.10 or later
- MongoDB running on `localhost:27017`

## Set up

```
python -m venv .venv
.venv\Scripts\activate            (Windows)
source .venv/bin/activate         (macOS)
python -m pip install -r requirements.txt
copy .env.example .env            (Windows; on macOS: cp .env.example .env)
python src/seed.py
```

`seed.py` loads `data/books.json` and `data/branches.json`, creates the indexes, and turns the
one text `year` ("2015") into a number. Run it again at any time to reset the data.

## Run

```
python src/app.py
```

The API runs at http://127.0.0.1:5000. The query console is at
http://127.0.0.1:5000/static/console.html.

## Test

```
python -m pytest
```

The tests use a separate database, `com517_library_test`, and reload it before every test.
The Postman collection is in `tests/library.postman_collection.json`.

## Endpoints

Every response is JSON. Errors look like `{"error": "message"}`.

| Type | Method | Path | Parameters or body | Responses |
|------|--------|------|--------------------|-----------|
| 1 | GET | `/books` | none | 200 |
| - | GET | `/books/<book_id>` | none | 200, 404 |
| 2 | GET | `/books/by-genre` | `genre` (required) | 200, 400 |
| 3 | GET | `/books/all-genres` | `genre`, one or more times | 200, 400 |
| 4 | GET | `/books/reviewed` | `reader` (required), `min_stars` 1 to 5 (default 1) | 200, 400 |
| 5 | GET | `/books/by-country` | `country` (required) | 200, 400 |
| 6 | GET | `/books/quick-or-new` | `max_pages` (default 250), `since` (default 2022) | 200, 400 |
| 7 | GET | `/books/awards` | none | 200 |
| 8 | GET | `/books/page` | `page` (default 1), `size` 1 to 50 (default 5), `sort`: title, year or pages | 200, 400 |
| 9 | GET | `/books/search` | `q` (required) | 200, 400 |
| 10 | GET | `/branches` | none | 200 |
| 11, 12 | GET | `/genres/stats` | none | 200 |
| 13 | GET | `/books/ratings` | none | 200 |
| - | POST | `/books` | book_id, title, author.name, author.country, genres, year, pages, copies, branch | 201, 400, 409 |
| - | PATCH | `/books/<book_id>` | any of title, summary | 200, 400, 404 |
| - | DELETE | `/books/<book_id>` | none | 200, 404 |

### Example

`GET /books/by-genre?genre=Mystery` returns 200 and

```
{"count": 3, "results": [{"book_id": "B01", "title": "The Glass Harbour", ...}, ...]}
```

## AI use

Every use of an AI assistant is logged in `PROMPTS.md`: the prompt, what it produced, how it
was checked, and what was changed.
