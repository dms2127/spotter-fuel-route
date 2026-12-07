import csv
from functools import lru_cache
from pathlib import Path
from django.conf import settings
import requests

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

