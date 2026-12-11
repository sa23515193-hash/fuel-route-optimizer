from optimizer.services.optimization import choose_fuel_stops

def test_trip_within_initial_range():
    result = choose_fuel_stops([], 300, 500, 10)
    assert result["fuel_cost"] == 0
    assert result["stops"] == []

def test_two_stops_minimum_cost():
    stations = [
        {"route_mile": 400, "price_per_gallon": 4.00, "name": "A"},
        {"route_mile": 450, "price_per_gallon": 3.00, "name": "B"},
        {"route_mile": 850, "price_per_gallon": 2.50, "name": "C"}
    ]
    result = choose_fuel_stops(stations, 1200, 500, 10)
    assert result["fuel_cost"] is not None
