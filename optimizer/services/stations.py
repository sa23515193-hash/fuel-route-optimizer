import math
from pathlib import Path
import pandas as pd
from django.conf import settings

CSV_PATH = Path(settings.BASE_DIR) / "data" / "fuel-prices-for-be-assessment.csv"

def load_stations():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Fuel price CSV not found: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)
    required = ["OPIS Truckstop ID", "Truckstop Name", "Address", "City", "State", "Rack ID", "Retail Price"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(missing))
    df = df.dropna(subset=["City", "State", "Retail Price"]).copy()
    df["Retail Price"] = pd.to_numeric(df["Retail Price"], errors="coerce")
    df = df.dropna(subset=["Retail Price"])
    df["State"] = df["State"].astype(str).str.upper().str.strip()
    df["City"] = df["City"].astype(str).str.strip()
    return df

def route_cumulative_distances(coords):
    cumulative = [0.0]
    for i in range(1, len(coords)):
        cumulative.append(cumulative[-1] + haversine_miles(coords[i-1][1], coords[i-1][0], coords[i][1], coords[i][0]))
    return cumulative

def haversine_miles(lat1, lon1, lat2, lon2):
    r = 3958.7613
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def nearest_route_position(lat, lon, coords, cumulative):
    # Equirectangular approximation is sufficient for screening stations within a small corridor.
    best = None
    for i in range(1, len(coords)):
        lon1, lat1 = coords[i-1]
        lon2, lat2 = coords[i]
        mean_lat = math.radians((lat1 + lat2 + lat) / 3)
        x1, y1 = lon1 * math.cos(mean_lat), lat1
        x2, y2 = lon2 * math.cos(mean_lat), lat2
        px, py = lon * math.cos(mean_lat), lat
        dx, dy = x2-x1, y2-y1
        denom = dx*dx + dy*dy
        t = 0 if denom == 0 else max(0, min(1, ((px-x1)*dx + (py-y1)*dy)/denom))
        qx, qy = x1+t*dx, y1+t*dy
        cross_track = haversine_miles(lat, lon, qy, qx / max(math.cos(mean_lat), 1e-9))
        segment_miles = cumulative[i] - cumulative[i-1]
        candidate = (cross_track, cumulative[i-1] + t*segment_miles)
        if best is None or candidate[0] < best[0]:
            best = candidate
    return best or (float("inf"), 0.0)

def stations_near_route(coords, corridor_miles=15):
    df = load_stations()
    if not {"Latitude", "Longitude"}.issubset(df.columns):
        return [], {
            "code": "STATION_COORDINATES_REQUIRED",
            "message": "The supplied assessment CSV contains station names, addresses, cities, states and prices, but no latitude/longitude. Add Latitude and Longitude columns to enable geographically accurate station markers and optimization.",
            "csv_rows": int(len(df)),
            "geocoding_note": "Do not guess station coordinates. The included tools/prepare_census_batch.py creates a Census batch file, but the supplied highway-exit descriptions may not match Census street-address records. Review geocoding matches before using them."
        }
    df["Latitude"] = pd.to_numeric(df["Latitude"], errors="coerce")
    df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")
    df = df.dropna(subset=["Latitude", "Longitude"])
    cumulative = route_cumulative_distances(coords)
    found = []
    for row in df.to_dict("records"):
        cross_track, along = nearest_route_position(float(row["Latitude"]), float(row["Longitude"]), coords, cumulative)
        if cross_track <= corridor_miles:
            found.append({
                "id": str(row["OPIS Truckstop ID"]),
                "name": str(row["Truckstop Name"]),
                "address": str(row["Address"]),
                "city": str(row["City"]),
                "state": str(row["State"]),
                "price_per_gallon": round(float(row["Retail Price"]), 4),
                "lat": float(row["Latitude"]),
                "lon": float(row["Longitude"]),
                "route_mile": round(along, 2),
                "off_route_miles": round(cross_track, 2),
            })
    return found, None
