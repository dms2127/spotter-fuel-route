
from django.core.management.base import BaseCommand
import csv
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.db import transaction
from routing.models import FuelStation

DATA_DIR = Path(settings.BASE_DIR) / 'data'

class Command(BaseCommand):

    def handle(self, *args, **options):

        cities = {}

        with open(DATA_DIR / 'uscities.csv', encoding= "utf-8") as f:
            for row in csv.DictReader(f):
                key = (row["city_ascii"].strip().lower(), row["state_id"])
                cities.setdefault(key , (float(row["lat"]),float(row['lng'])))

        us_states = {state for (_,state) in cities} 

        best = {}
        skipped_non_us = 0

        with open(DATA_DIR / 'fuel-prices-for-be-assessment.csv' , encoding= 'utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row['State'].strip() not in us_states:
                    skipped_non_us += 1
                    continue

                opis_id = int(row['OPIS Truckstop ID'])
                price = Decimal(row['Retail Price'])

                if opis_id not in best or price < Decimal(best[opis_id]["Retail Price"]):
                    best[opis_id] = row

        stations= []
        missing= 0 

        for opis_id , row in best.items():

            city = row['City'].strip().lower()
            state = row['State'].strip()
            coords = cities.get((city,state))

            if coords is None:
                missing += 1

                lat , lng = None , None
            else:
                lat , lng = coords

            price = Decimal(row['Retail Price']).quantize(Decimal('0.001'))

            stations.append(
                FuelStation(
                    opis_id=opis_id,
                    name=row['Truckstop Name'].strip(),
                    address=row['Address'].strip(),
                    city=row['City'].strip(),
                    state = state,
                    price = price,
                    latitude = lat,
                    longitude = lng
                    ))

        with transaction.atomic():
            FuelStation.objects.all().delete()
            FuelStation.objects.bulk_create(stations,batch_size=1000)

        self.stdout.write(self.style.SUCCESS(f"Saved {len(stations)} stations | non us {skipped_non_us} | missing coords {missing}"))
            




