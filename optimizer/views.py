import os
from django.shortcuts import render
from django.http import JsonResponse
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.throttling import AnonRateThrottle
from rest_framework.response import Response
from rest_framework import status
from .serializers import OptimizeRequestSerializer
from .services.routing import geocode_place, get_driving_route, RoutingError
from .services.stations import stations_near_route, load_stations
from .services.optimization import choose_fuel_stops

def dashboard(request):
    return render(request, "dashboard.html")

@api_view(["GET"])
def health(request):
    try:
        count = len(load_stations())
        csv_status = "ready"
    except Exception as exc:
        count, csv_status = 0, str(exc)
    return Response({
        "status": "ok",
        "service": "Fuel Route Optimizer API",
        "fuel_price_records": count,
        "csv_status": csv_status,
        "ors_api_key_configured": bool(os.getenv("ORS_API_KEY", "").strip() and not os.getenv("ORS_API_KEY", "").startswith("put_your"))
    })

@api_view(["GET"])
def fuel_prices(request):
    try:
        df = load_stations()
        state = request.query_params.get("state", "").upper()
        search = request.query_params.get("search", "").strip().lower()
        if state:
            df = df[df["State"] == state]
        if search:
            mask = df.apply(lambda r: search in str(r["Truckstop Name"]).lower() or search in str(r["City"]).lower(), axis=1)
            df = df[mask]
        rows = df.sort_values("Retail Price").head(100).to_dict("records")
        results = [{
            "id": str(r["OPIS Truckstop ID"]), "name": str(r["Truckstop Name"]),
            "city": str(r["City"]), "state": str(r["State"]),
            "price_per_gallon": round(float(r["Retail Price"]), 4)
        } for r in rows]
        return Response({"count": len(results), "results": results})
    except Exception as exc:
        return Response({"error": str(exc)}, status=500)

@api_view(["POST"])
def optimize_route(request):
    serializer = OptimizeRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"error": "Invalid request", "details": serializer.errors}, status=400)
    data = serializer.validated_data
    try:
        start = geocode_place(data["start"])
        destination = geocode_place(data["destination"])
        route = get_driving_route(start, destination)
        coordinates = route["geometry"]["coordinates"]
        stations, station_notice = stations_near_route(coordinates, data["corridor_miles"])
        optimization = choose_fuel_stops(
            stations, route["distance_miles"],
            max_range=data["max_range_miles"], mpg=data["mpg"]
        ) if stations else {
            "stops": [], "fuel_cost": None, "gallons_purchased": None,
            "error": "Fuel stations cannot be optimized until the supplied CSV has validated latitude/longitude coordinates."
        }
        return Response({
            "route": {
                "start": start, "destination": destination,
                "distance_miles": route["distance_miles"],
                "duration_minutes": route["duration_minutes"],
                "geometry": route["geometry"],
                "steps": [{"instruction": s.get("instruction", ""), "distance_miles": round(s.get("distance", 0)/1609.344, 2)} for s in route["steps"][:30]]
            },
            "vehicle": {"max_range_miles": data["max_range_miles"], "mpg": data["mpg"], "corridor_miles": data["corridor_miles"]},
            "fuel": optimization,
            "nearby_station_count": len(stations),
            "station_data_notice": station_notice,
            "api_calls": {"geocoding": 2, "directions": 1, "total": 3}
        })
    except RoutingError as exc:
        return Response({"error": str(exc)}, status=502)
    except FileNotFoundError as exc:
        return Response({"error": str(exc)}, status=500)
    except Exception as exc:
        return Response({"error": f"Unexpected server error: {exc}"}, status=500)
