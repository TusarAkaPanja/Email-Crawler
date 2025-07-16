from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from django.shortcuts import get_object_or_404
from .models import Country, State, Currency, Timezone
from .serializers import (
    CountryListSerializer,
    StateListSerializer,
    CurrencyListSerializer,
    TimezoneListSerializer
)
from utils.api_response import APIResponseBuilder


class CountryListView(APIView):
    """
    List all countries with optional filtering and search
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        try:
            queryset = Country.objects.filter(is_active=True)

            # ordering by name
            ordering = request.query_params.get('ordering', 'name')
            queryset = queryset.order_by(ordering)

            serializer = CountryListSerializer(queryset, many=True)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="Countries retrieved successfully"
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message="Error retrieving countries",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StateByCountryListView(APIView):
    """
    List all states by country
    """
    permission_classes = [AllowAny]
    
    def get(self, request, country_uuid):
        try:
            country = get_object_or_404(Country, uuid=country_uuid)
            queryset = State.objects.filter(country=country, is_active=True)

            # ordering by name
            ordering = request.query_params.get('ordering', 'name')
            queryset = queryset.order_by(ordering)  

            serializer = StateListSerializer(queryset, many=True)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="States retrieved successfully"
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message="Error retrieving states",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class CurrencyListView(APIView):
    """
    List all currencies with optional filtering and search
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        try:
            queryset = Currency.objects.filter(is_active=True)

            # params by country uuid
            country_uuid = request.query_params.get('country_uuid')
            if country_uuid:
                queryset = queryset.filter(country__uuid=country_uuid)

            # sort by name
            ordering = request.query_params.get('ordering', 'name')
            queryset = queryset.order_by(ordering)

            serializer = CurrencyListSerializer(queryset, many=True)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="Currencies retrieved successfully"
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message="Error retrieving currencies",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TimezoneListView(APIView):
    """
    List all timezones with optional filtering and search
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        try:
            queryset = Timezone.objects.filter(is_active=True)
            
            # params by country uuid
            country_uuid = request.query_params.get('country_uuid')
            if country_uuid:
                queryset = queryset.filter(country__uuid=country_uuid)
            
            # sort by utc_offset and name
            ordering = request.query_params.get('ordering', 'utc_offset')
            queryset = queryset.order_by(ordering)
            
            serializer = TimezoneListSerializer(queryset, many=True)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="Timezones retrieved successfully"
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message="Error retrieving timezones",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
