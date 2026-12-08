import csv
from functools import lru_cache
from pathlib import Path
from django.conf import settings
import requests
from math import radians,sin,cos,asin,sqrt
from .models import FuelStation
from decimal import Decimal


DATA_DIR = Path(settings.BASE_DIR) / 'data'

@lru_cache
def load_cities():

    cities = {}

    with open(DATA_DIR / 'uscities.csv',encoding='utf-8') as f:
        for row in csv.DictReader(f):

            key = (row['city_ascii'].strip().lower(),row['state_id'])

            cities.setdefault(key,(float(row['lat']),float(row['lng'])))

    return cities


def geocode(place):

    if place:
        split_name = place.split(",")

        if len(split_name) != 2:
            raise ValueError("Use format 'City, ST'")

        city = split_name[0].strip().lower()
        state = split_name[1].strip().upper()

        us_cities = load_cities()

        coords = us_cities.get((city,state))

        if coords is None:
            raise ValueError(f"Unknown location : {place}")

        return coords
    else:
        raise ValueError(f"Place is empty")


def get_route(start,end):

    start_lat , start_lng = start
    end_lat , end_lng = end

    response = requests.post(
        "https://api.heigit.org/openrouteservice/v2/directions/driving-car/geojson",
        headers={"Authorization": settings.ORS_API_KEY},
        json={'coordinates' : [[start_lng,start_lat],[end_lng,end_lat]]},
        timeout=30
        )

    response.raise_for_status()
    data = response.json()

    features = data["features"][0]

    raw_points = features["geometry"]["coordinates"]
    meters = features['properties']['summary']['distance']

    points = []

    for lng , lat in raw_points:
        points.append((lat,lng))


    miles = meters / 1609.34

    return points , miles


def haversine(lat1,lng1,lat2,lng2):

    R = 3958.8

    dif_lat = lat1 - lat2
    dif_lng = lng1 - lng2

    a = sin(radians(dif_lat)/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(dif_lng)/2)**2

    return 2 * R * asin(sqrt(a))


def cumulative_miles(points):
    cum = [0.0]

    for i in range(1,len(points)):

        lat1 , lng1 = points[i-1]
        lat2 , lng2 = points[i]

        gap = haversine(lat1=lat1,lng1=lng1,lat2=lat2,lng2=lng2)

        cum.append(cum[-1]+gap)

    return cum


def sample_route(points,cum,every=2):

    lat , lng = (points[0])

    samples = [ (lat, lng,0.0), ]

    last_kept =(0.0)

    for i in range(1,len(points)):
        if cum[i] - last_kept >= every:
            lat , lng = points[i]
            samples.append((lat,lng,cum[i]))
            last_kept = cum[i]
    if samples[-1][2] != cum[-1]:
        lat , lng = points[-1]
        samples.append((lat,lng,cum[-1]))

    return samples


def station_near_route(samples, max_miles = 10):

    lats = [s[0] for s in samples]
    lngs = [s[1] for s in samples]

    found = []

    candidates = FuelStation.objects.filter(
        latitude__isnull = False,
        latitude__range = (min(lats)-0.15 , max(lats)+0.15),
        longitude__range = (min(lngs)-0.2 , max(lngs)+0.2),
    )

    for station in candidates:

        best_dist = (float('inf'))
        best_mile = None

        for lat,lng,mile in samples:

            d = haversine(station.latitude,station.longitude,lat,lng)

            if d < best_dist:

                best_dist = d
                best_mile = mile

        if best_dist <= max_miles:
            found.append((station,best_mile))

    found.sort(key= lambda item : item[1])

    return found


def plan_fuel_stops(stations,total_miles,max_range=500):


    current = 0.0
    stops =[]

    while current + max_range < total_miles:

        reachable = []

        for station , mile in stations:

            if mile > current and mile <= current+max_range:

                reachable.append((station,mile))

        if not reachable:
            raise ValueError("No fuel station within range")
        
        best = min(reachable, key=lambda item: item[0].price)
        stops.append(best)

        current = best[1]

    return stops


def calculate_cost(stops,total_miles,mpg=10):

    total = Decimal("0")
    details = []

    for i in range(len(stops)):

        station , mile = stops[i]

        if i == (len(stops)-1):
            next_mile = total_miles
        else:
            next_mile = stops[i+1][1]

        leg = next_mile - mile

        gallons = leg/mpg

        cost = (Decimal(str(gallons)) * station.price).quantize(Decimal("0.01"))

        total += cost

        details.append(
            {"name":station.name,
            "city":station.city,
            "state": station.state,
            "price": station.price,
            "mile": round(mile,1),
            "gallons" : round(gallons,1),
            "cost":cost
             }
            )

    return total , details


