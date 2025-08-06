from rest_framework import serializers
from .models import Country, State, Currency, Timezone


class CountrySerializer(serializers.ModelSerializer):
    """
    Serializer for Country model
    """
    states_count = serializers.SerializerMethodField()
    timezones_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Country
        fields = [
            'id', 'uuid', 'name', 'iso_code_2', 'iso_code_3', 'numeric_code',
            'phone_code', 'capital', 'region', 'subregion', 'flag_emoji',
            'is_active', 'created_at', 'updated_at', 'states_count', 'timezones_count'
        ]
        read_only_fields = ['uuid']
    
    def get_states_count(self, obj):
        return obj.states.filter(is_active=True).count()
    
    def get_timezones_count(self, obj):
        return obj.timezones.filter(is_active=True).count()


class CountryListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for Country list view
    """
    class Meta:
        model = Country
        fields = ['uuid', 'name', 'iso_code_2', 'iso_code_3', 'numeric_code', 'phone_code', 'capital', 'region', 'subregion', 'flag_emoji', 'is_active']


class StateListSerializer(serializers.ModelSerializer):
    """
    Serializer for State model
    """
    country_name = serializers.CharField(source='country.name', read_only=True)
    
    class Meta:
        model = State
        fields = [
            'uuid', 'name', 'code', 'type', 'country_name', 'is_active'
        ]
        read_only_fields = ['uuid']


class CurrencyListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for Currency list view
    """
    country_name = serializers.CharField(source='country.name', read_only=True)
    
    class Meta:
        model = Currency
        fields = [
            'uuid', 'name', 'code', 'symbol', 'decimal_places', 'country_name', 'is_active'
        ]   


class TimezoneListSerializer(serializers.ModelSerializer):
    """
    Serializer for Timezone model
    """
    country_name = serializers.CharField(source='country.name', read_only=True)
    
    class Meta:
        model = Timezone
        fields = [
            'uuid', 'name', 'display_name', 'utc_offset', 'region',
            'country_name', 'is_active'
        ]
        read_only_fields = ['uuid']
