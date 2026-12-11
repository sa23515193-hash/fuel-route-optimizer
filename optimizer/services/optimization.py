def choose_fuel_stops(stations, route_distance, max_range=500, mpg=10):
    """
    Shortest-path dynamic programming over ordered route stations.
    Assumption: vehicle starts with a full tank; starting fuel is not charged.
    At each stop it buys exactly enough fuel for the next selected leg.
    """
    if route_distance <= max_range:
        return {"stops": [], "fuel_cost": 0.0, "gallons_purchased": 0.0, "note": "The destination is within the assumed initial full-tank range."}

    candidates = sorted(stations, key=lambda s: s["route_mile"])
    nodes = [{"route_mile": 0.0, "price": None, "station": None}]
    nodes += [{"route_mile": s["route_mile"], "price": s["price_per_gallon"], "station": s} for s in candidates]
    nodes += [{"route_mile": float(route_distance), "price": None, "station": None}]

    n = len(nodes)
    cost = [float("inf")] * n
    prev = [None] * n
    gallons_to = [0.0] * n
    cost[0] = 0.0

    for i in range(n - 1):
        if cost[i] == float("inf"):
            continue
        for j in range(i + 1, n):
            leg = nodes[j]["route_mile"] - nodes[i]["route_mile"]
            if leg <= 0:
                continue
            if leg > max_range:
                break
            # Fuel for a leg is purchased at the departure node.
            if i == 0:
                added = 0.0  # initial tank is assumed full
                gallons = 0.0
            else:
                gallons = leg / mpg
                added = gallons * nodes[i]["price"]
            new_cost = cost[i] + added
            if new_cost < cost[j]:
                cost[j] = new_cost
                prev[j] = i
                gallons_to[j] = gallons

    destination_index = n - 1
    if cost[destination_index] == float("inf"):
        return {
            "stops": [],
            "fuel_cost": None,
            "gallons_purchased": None,
            "error": "No feasible sequence of fuel stations was found within the vehicle range. Station coordinate coverage may be incomplete."
        }

    path = []
    cursor = destination_index
    while prev[cursor] is not None:
        parent = prev[cursor]
        if nodes[parent]["station"] is not None:
            station = dict(nodes[parent]["station"])
            leg = nodes[cursor]["route_mile"] - nodes[parent]["route_mile"]
            station["recommended_gallons"] = round(leg / mpg, 2)
            station["next_leg_miles"] = round(leg, 2)
            station["estimated_purchase_cost"] = round((leg / mpg) * nodes[parent]["price"], 2)
            path.append(station)
        cursor = parent
    path.reverse()
    gallons = sum(s["recommended_gallons"] for s in path)
    return {
        "stops": path,
        "fuel_cost": round(cost[destination_index], 2),
        "gallons_purchased": round(gallons, 2),
        "note": "Starting tank assumed full and excluded from trip purchases. Fuel is purchased at each selected stop for the next leg."
    }
