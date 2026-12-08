# Fuel Route Spotter
Find and spot the best fuel station which has the lowest price

## Setup
clone the project - https://github.com/dms2127/spotter-fuel-route

before setting up the project create the virtual environment

then install the requirements - pip install -r requirements.txt

create a .env file and add ORS_API_KEY and DJANGO_SECRET_KEY

then

```python manage.py migrate```

```python manage.py load_fuel_stations```

```python manage.py runserver```

## Usage
POST /api/route/

This api requires two data start and finish as "City, ST" strings. 

example - {
    "start": "Dallas, TX", 
    "finish": "Chicago, IL"
    }

## How it works
so based on the start and finish we are getting the geocode then the route based on the route we fetching the stations with in 10 miles range and filtering out the stops which higher price and check the next minimum price station and calculating the cost. Only one api call per request(ORS) geocoding is done offline

## Assumptions
- Truck starts with a full tank
- 500-mile range, 10 miles per gallon
- From each stop, go to the cheapest station within 500 miles; buy only enough fuel to reach the next stop

## Data issues
So based on the fuel price list csv there were around 620 canadian station which were skipped and there were duplicate truck stops with same opis id and different price in that case kept the lowest price stop.  the csv has no coordinates so they are geocoded offline using city centers based on the simple maps us cities around 533 missing in the simple maps data the 10 mile radius allows for city center accuracy


## Notes
while testing noted ORS has moved from "api.openrouteservice.org" to "api.heigit.org/openrouteservice"

City coordinates: SimpleMaps US Cities (simplemaps.com), CC BY 4.0.

Built with an AI assistant as a mentor (concept explanations and code review); the implementation and debugging are my own