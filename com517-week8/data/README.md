# Week 8 practice dataset: Boat trips

This is the practice dataset for the Week 8 lab. It is **not** one of the twenty Coursework 2
datasets, so nobody is allocated it: use it to follow the worked example, then do the same on
your own dataset. It has exactly the same shape as every Coursework 2 dataset.

The whole dataset is one JSON file, `00-trips.json`, holding three collections. `src/seed.py`
loads it into the database `com517_week8`.

| Collection | Documents |
|------------|-----------|
| `trips` | 60 |
| `operators` | 8 |
| `tickets` | 150 |

How they link: each document in `trips` names its operator in `operator`, which matches
`code` in `operators`. Each document in `tickets` names its trip in `trip_id`, which matches
`trip_id` in `trips`; one trip can have many tickets.

Everything in this dataset is made up: the people, businesses and towns.

## `trips` collection

| Field | Type | Description |
|-------|------|-------------|
| `trip_id` | text | Unique identifier of the trip, for example `T003` |
| `name` | text | Name of the trip |
| `description` | text | A short description. Good for text search |
| `trip_type` | text | One of: Fishing, Island hop, River tour, Sightseeing, Sunset cruise, Wildlife |
| `features` | array | A list of text values, from: accessible, cafe, castle, dog-friendly, dolphins, family, guided, lighthouse, picnic, puffins, seals, toilets |
| `departure` | embedded document | Embedded document with `pier` (text), `town` (text), `parking` (true or false) |
| `first_run_year` | whole number | Year the trip first ran |
| `duration_minutes` | whole number | Length of the trip, in minutes |
| `price_pounds` | number | Price of an adult ticket, in pounds |
| `bookings_this_season` | whole number | Number of bookings so far this season |
| `last_inspected` | date | Date of the last safety inspection of the boat |
| `running_this_week` | true or false | Whether the trip is running this week |
| `operator` | text | Code of the operator: matches `code` in the `operators` collection |
| `reviews` | array | A list of embedded documents, each with `passenger` (text) and `rating` (whole number from 1 to 5) |
| `award` | embedded document | Embedded document with `name` (text), `year` (whole number). Only some trips have this field |

## `operators` collection

| Field | Type | Description |
|-------|------|-------------|
| `code` | text | Unique code of the operator, for example `OP01` |
| `name` | text | Name of the operator |
| `town` | text | Town where the operator is based |
| `founded` | whole number | Year founded |
| `family_run` | true or false | Whether the operator is a family business |

## `tickets` collection

| Field | Type | Description |
|-------|------|-------------|
| `ticket_id` | text | Unique identifier of the ticket, for example `TK0001` |
| `trip_id` | text | The trip it belongs to: matches `trip_id` in the `trips` collection |
| `passenger` | text | Name of the person who bought the ticket |
| `travelled` | date | Date of the trip |
| `seats` | whole number | How many seats were bought |
| `weather` | text | One of: Calm, Choppy, Windy, Rain |
| `on_time` | true or false | Whether the boat left on time |
