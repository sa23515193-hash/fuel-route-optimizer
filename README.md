# FuelRoute — Smart Fuel Route Optimizer

A Django REST Framework assessment project that calculates a US driving route, visualizes it on an interactive Leaflet map, reads the supplied fuel-price CSV, and selects a minimum-cost feasible sequence of fuel stops when station coordinates are available.

## Important data limitation

The assessment CSV contains 8,151 rows and these seven fields:
`OPIS Truckstop ID`, `Truckstop Name`, `Address`, `City`, `State`, `Rack ID`, `Retail Price`.

It does **not** contain latitude/longitude. Accurate station markers and route-corridor optimization require validated coordinates. The app deliberately does not invent station positions. Add `Latitude` and `Longitude` columns to the CSV after a verified geocoding workflow. The app automatically detects those columns.

`tools/prepare_census_batch.py` creates a Census batch input file. The Census Geocoder supports batches up to 10,000 addresses, but its matching engine expects street addresses. Some supplied values are highway/interchange descriptions and may return No_Match. Review results; do not use unverified matches as exact station coordinates.

Census batch geocoder documentation: https://www.census.gov/programs-surveys/geography/technical-documentation/complete-technical-documentation/census-geocoder.html

## Stack

- Django 6.1.4 + Django REST Framework
- OpenRouteService: geocoding and driving directions
- Leaflet + OpenStreetMap: interactive map
- Pandas: fuel-price CSV processing
- SQLite: local development

## Setup (Windows PowerShell)

Use Python 3.12, 3.13, or 3.14.

```powershell
cd fuel-route-optimizer
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and set `ORS_API_KEY`.

Get a key: https://openrouteservice.org/dev/#/signup

Copy the assessment CSV to:
`data/fuel-prices-for-be-assessment.csv`

Then run:

```powershell
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/

## API endpoints

### GET `/api/health/`
Checks API and CSV readiness.

### GET `/api/fuel-prices/?state=NY`
Returns up to 100 lowest price records (optional state and search filters).

### POST `/api/optimize/`

```json
{
  "start": "New York, NY",
  "destination": "Washington, DC",
  "max_range_miles": 500,
  "mpg": 10,
  "corridor_miles": 15
}
```

The endpoint makes exactly three OpenRouteService requests per uncached calculation: two geocoding lookups and one directions request. For a production deployment, add caching for repeated locations/routes and secure rate limits.

## Optimization model

- The starting vehicle tank is assumed full; initial fuel is excluded from the trip's purchased-fuel cost.
- Each selected stop buys enough fuel for the next leg.
- An edge between consecutive route points/stations is allowed only if its route distance is within the maximum vehicle range.
- Dynamic programming finds the lowest-cost feasible sequence using each departure station's retail price.
- The calculation assumes sufficient tank capacity for the stated range: `max_range_miles / mpg` gallons.
- Station candidates must have validated latitude/longitude and fall within the configured route corridor.

## Map attribution

The map uses Leaflet and OpenStreetMap tiles. Keep the visible OpenStreetMap attribution. For high-volume/production use, choose a tile provider with a suitable service agreement rather than relying on the public OSM tile server.

## Postman

Import `postman/FuelRoute.postman_collection.json`. Set `baseUrl` to `http://127.0.0.1:8000`.

## Known limitations to explain honestly in the demo

1. The source CSV has no station coordinates. The project exposes this limitation instead of fabricating locations.
2. Census geocoding may not match highway-exit descriptions. Only validated matches should be added to the coordinate columns.
3. Public routing/geocoding quotas and tile policies apply.
4. This is an assessment prototype, not a turn-by-turn navigation service.
