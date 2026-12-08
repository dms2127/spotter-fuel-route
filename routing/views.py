from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import requests
from .services import geocode,get_route,cumulative_miles,sample_route,station_near_route,plan_fuel_stops,calculate_cost

# Create your views here.

class RouteView(APIView):

    def post(self,request):

        start = request.data.get('start')
        finish = request.data.get('finish')

        if not start or not finish:
            return Response({"error": "start and finish are required"},status=status.HTTP_400_BAD_REQUEST)

        try:
            start_coords = geocode(start)
            finish_coords = geocode(finish)

            points , miles = get_route(start=start_coords,end=finish_coords)

            cum = cumulative_miles(points=points)

            samples = sample_route(points=points,cum=cum)

            near_station = station_near_route(samples=samples)

            stops = plan_fuel_stops(stations=near_station,total_miles=miles)

            total , details = calculate_cost(stops=stops,total_miles=miles)

            return Response({
                "start":start,
                "finish": finish,
                "total_miles": round(miles,1),
                "total_gallons": round(miles/10,1),
                "total_fuel_cost": total,
                "fuel_stops": details,
                "route": {"type": "LineString", "coordinates": [[lng,lat] for lat , lng in points]}
            })
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except requests.RequestException:
            return Response({"error":"Routing service unavailable"},status=status.HTTP_502_BAD_GATEWAY)
        

