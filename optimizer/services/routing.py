import os
import requests
from django.conf import settings


# Separate API endpoints
GEOCODING_URL = "https://api.heigit.org/pelias/v1/search"

ROUTING_URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-car/geojson"


class RoutingError(Exception):
    pass


def ors_headers():
    key = os.getenv("ORS_API_KEY", "").strip()

    if not key or key.startswith("put_your"):
        raise RoutingError(
            "Missing ORS_API_KEY. Add your valid API key to the .env file."
        )

    return {
        "Authorization": key,
        "Content-Type": "application/json"
    }


def geocode_place(text):

    try:
        headers = ors_headers()

        response = requests.get(
            GEOCODING_URL,
            params={
                "text": text,
                "boundary.country": "US",
                "size": 1
            },
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        features = data.get("features", [])

        if not features:
            raise RoutingError(
                f"Could not find a US location for: {text}"
            )

        feature = features[0]

        coordinates = feature["geometry"]["coordinates"]

        lon, lat = coordinates

        properties = feature.get("properties", {})

        label = properties.get("label", text)

        return {
            "lat": lat,
            "lon": lon,
            "label": label
        }

    except requests.RequestException as exc:

        raise RoutingError(
            f"Geocoding service error: {exc}"
        ) from exc

    except (ValueError, KeyError, IndexError) as exc:

        raise RoutingError(
            f"Invalid geocoding response: {exc}"
        ) from exc


def get_driving_route(start, destination):

    payload = {
        "coordinates": [
            [start["lon"], start["lat"]],
            [destination["lon"], destination["lat"]]
        ]
    }

    try:

        response = requests.post(
            ROUTING_URL,
            json=payload,
            headers=ors_headers(),
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        feature = data["features"][0]

        summary = feature["properties"]["summary"]

        distance = summary["distance"]
        duration = summary["duration"]

        return {
            "geometry": feature["geometry"],

            "distance_miles": round(
                distance / 1609.344, 2
            ),

            "duration_minutes": round(
                duration / 60
            ),

            "steps": feature["properties"]
            .get("segments", [{}])[0]
            .get("steps", [])
        }

    except requests.RequestException as exc:

        raise RoutingError(
            f"Directions service error: {exc}"
        ) from exc

    except (KeyError, IndexError, ValueError) as exc:

        raise RoutingError(
            f"Invalid directions response: {exc}"
        ) from exc