import json
import requests
import pytz
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from others.models import Country, State, Currency, Timezone

# Import constants
from others.constants.countries import country as COUNTRIES_DATA
from others.constants.currency import currencies as CURRENCIES_DATA
from others.constants.timezones import timezones as TIMEZONES_DATA


class Command(BaseCommand):
    help = 'Populate world data (countries, states, currencies, timezones) from constants and free APIs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force-update',
            action='store_true',
            help='Force update existing data',
        )
        parser.add_argument(
            '--data-type',
            type=str,
            choices=['countries', 'states', 'currencies', 'timezones', 'all'],
            default='all',
            help='Type of data to populate',
        )

    def handle(self, *args, **options):
        force_update = options['force_update']
        data_type = options['data_type']
        
        self.stdout.write(self.style.SUCCESS('Starting world data population...'))
        
        try:
            if data_type in ['countries', 'all']:
                self.populate_countries(force_update)
            
            if data_type in ['currencies', 'all']:
                self.populate_currencies(force_update)
            
            if data_type in ['timezones', 'all']:
                self.populate_timezones(force_update)
            
            if data_type in ['states', 'all']:
                self.populate_states(force_update)
            
            self.stdout.write(self.style.SUCCESS('World data population completed successfully!'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error populating world data: {str(e)}'))
            raise

    def populate_countries(self, force_update=False):
        """Populate countries data from constants"""
        self.stdout.write('Populating countries data from constants...')
        
        # Check if data exists and force_update is False
        if not force_update and Country.objects.exists():
            self.stdout.write(self.style.WARNING('Countries data already exists. Use --force-update to update.'))
            return
        
        with transaction.atomic():
            for country_info in COUNTRIES_DATA:
                try:
                    # Extract country information from constants
                    name = country_info.get('name', '').strip()
                    iso_code_2 = country_info.get('iso_code_2', '').strip().upper()
                    iso_code_3 = country_info.get('iso_code_3', '').strip().upper()
                    numeric_code = country_info.get('numeric_code', '').strip()
                    phone_code = country_info.get('phone_code', '').strip()
                    capital = country_info.get('capital', '').strip()
                    region = country_info.get('region', '').strip()
                    subregion = country_info.get('subregion', '').strip()
                    flag_emoji = country_info.get('flag_emoji', '').strip()
                    is_active = country_info.get('is_active', True)
                    
                    # Skip if essential fields are missing
                    if not name or not iso_code_2 or not iso_code_3:
                        self.stdout.write(self.style.WARNING(f'Skipping country with missing essential data: {name}'))
                        continue
                    
                    # Validate ISO codes length
                    if len(iso_code_2) != 2 or len(iso_code_3) != 3:
                        self.stdout.write(self.style.WARNING(f'Skipping country with invalid ISO codes: {name}'))
                        continue
                    
                    # Set numeric_code to None if empty to avoid unique constraint issues
                    if not numeric_code:
                        numeric_code = None
                    
                    country, created = Country.objects.update_or_create(
                        iso_code_2=iso_code_2,
                        defaults={
                            'name': name,
                            'iso_code_3': iso_code_3,
                            'numeric_code': numeric_code,
                            'phone_code': phone_code,
                            'capital': capital,
                            'region': region,
                            'subregion': subregion,
                            'flag_emoji': flag_emoji,
                            'is_active': is_active
                        }
                    )
                    
                    if created:
                        self.stdout.write(f'Created country: {name}')
                    else:
                        self.stdout.write(f'Updated country: {name}')
                        
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Error processing country {name}: {str(e)}'))
                    continue
        
        self.stdout.write(self.style.SUCCESS(f'Countries populated: {Country.objects.count()}'))

    def populate_currencies(self, force_update=False):
        """Populate currencies data from constants"""
        self.stdout.write('Populating currencies data from constants...')
        
        # Check if data exists and force_update is False
        if not force_update and Currency.objects.exists():
            self.stdout.write(self.style.WARNING('Currencies data already exists. Use --force-update to update.'))
            return
        
        # Create a lookup dictionary for currency details
        currency_details = {}
        for currency_info in CURRENCIES_DATA:
            code = currency_info.get('value', '').strip().upper()
            if code:
                currency_details[code] = currency_info
        
        # Track processed currencies to avoid duplicates within this run
        processed_currencies = set()
        
        with transaction.atomic():
            for country_info in COUNTRIES_DATA:
                try:
                    country_currency_code = country_info.get('currency', '').strip().upper()
                    
                    # Skip if currency code is empty or already processed in this run
                    if not country_currency_code or country_currency_code in processed_currencies:
                        continue
                    
                    # Skip if currency already exists in database (unless force_update)
                    if not force_update and Currency.objects.filter(code=country_currency_code).exists():
                        processed_currencies.add(country_currency_code)
                        continue
                    
                    # Get currency details from currency constants
                    currency_detail = currency_details.get(country_currency_code)
                    if not currency_detail:
                        self.stdout.write(self.style.WARNING(f'Currency details not found for code: {country_currency_code}'))
                        continue
                    
                    # Extract currency information
                    label = currency_detail.get('label', '').strip()
                    code = currency_detail.get('value', '').strip().upper()
                    symbol = currency_detail.get('symbol', '').strip()
                    # Extract name from label (e.g., "Afghan Afghani (AFN)" -> "Afghan Afghani")
                    name = label.split(' (')[0].strip() if ' (' in label else label
                    
                    # Skip if essential fields are missing
                    if not name or not code or not symbol:
                        self.stdout.write(self.style.WARNING(f'Skipping currency with missing essential data: {code}'))
                        continue
                    
                    # Set default decimal places (2 for most currencies, 0 for some like JPY)
                    decimal_places = 2
                    if code in ['JPY', 'KRW', 'VND', 'IDR', 'CLP', 'PYG', 'BIF', 'DJF', 'GNF', 'ISK', 'KMF', 'XAF', 'XOF', 'XPF']:
                        decimal_places = 0
                    
                    # For currencies used by multiple countries, don't associate with a specific country
                    # Common multi-country currencies
                    multi_country_currencies = {'EUR', 'USD', 'XAF', 'XOF', 'XPF', 'XCD'}
                    country = None
                    
                    # Only associate with country if it's not a multi-country currency
                    if code not in multi_country_currencies:
                        iso_code_2 = country_info.get('iso_code_2', '').strip().upper()
                        if iso_code_2:
                            try:
                                country = Country.objects.get(iso_code_2=iso_code_2)
                            except Country.DoesNotExist:
                                pass
                    
                    currency, created = Currency.objects.update_or_create(
                        code=code,
                        defaults={
                            'name': name,
                            'symbol': symbol,
                            'decimal_places': decimal_places,
                            'country': country,
                            'is_active': True
                        }
                    )
                    
                    if created:
                        self.stdout.write(f'Created currency: {name} ({code})')
                    else:
                        self.stdout.write(f'Updated currency: {name} ({code})')
                    
                    # Mark as processed to avoid duplicates within this run
                    processed_currencies.add(country_currency_code)
                        
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Error processing currency {country_currency_code}: {str(e)}'))
                    continue
        
        self.stdout.write(self.style.SUCCESS(f'Currencies populated: {Currency.objects.count()}'))

    def populate_timezones(self, force_update=False):
        """Populate timezones data from constants"""
        self.stdout.write('Populating timezones data from constants...')
        
        # Check if data exists and force_update is False
        if not force_update and Timezone.objects.exists():
            self.stdout.write(self.style.WARNING('Timezones data already exists. Use --force-update to update.'))
            return
        
        with transaction.atomic():
            for timezone_info in TIMEZONES_DATA:
                try:
                    # Extract timezone information from constants
                    name = timezone_info.get('name', '').strip()
                    display_name = timezone_info.get('display_name', '').strip()
                    utc_offset = timezone_info.get('utc_offset', '').strip()
                    region = timezone_info.get('region', '').strip()
                    country_name = timezone_info.get('country', '').strip()
                    is_active = timezone_info.get('is_active', True)
                    
                    # Skip if essential fields are missing
                    if not name or not display_name or not utc_offset:
                        self.stdout.write(self.style.WARNING(f'Skipping timezone with missing essential data: {name}'))
                        continue
                    
                    # Skip if timezone already exists (unless force_update)
                    if not force_update and Timezone.objects.filter(name=name).exists():
                        continue
                    
                    # Try to match with country
                    country = None
                    if country_name:
                        try:
                            country = Country.objects.filter(name__icontains=country_name).first()
                        except Country.DoesNotExist:
                            pass
                    
                    timezone_obj, created = Timezone.objects.update_or_create(
                        name=name,
                        defaults={
                            'display_name': display_name,
                            'utc_offset': utc_offset,
                            'region': region,
                            'country': country,
                            'is_active': is_active
                        }
                    )
                    
                    if created:
                        self.stdout.write(f'Created timezone: {name} ({display_name})')
                    else:
                        self.stdout.write(f'Updated timezone: {name} ({display_name})')
                        
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Error processing timezone {name}: {str(e)}'))
                    continue
        
        self.stdout.write(self.style.SUCCESS(f'Timezones populated: {Timezone.objects.count()}'))

    def populate_states(self, force_update=False):
        """Populate states data using free API"""
        self.stdout.write('Populating states data from API...')
        
        # Check if data exists and force_update is False
        if not force_update and State.objects.exists():
            self.stdout.write(self.style.WARNING('States data already exists. Use --force-update to update.'))
            return
        
        # Free API endpoint for countries and states
        api_url = 'https://countriesnow.space/api/v0.1/countries/states'
        
        try:
            self.stdout.write('Fetching states data from API...')
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            api_data = response.json()
            
            if not api_data.get('error') and api_data.get('data'):
                states_data = api_data['data']
                self.stdout.write(f'Retrieved data for {len(states_data)} countries')
            else:
                self.stdout.write(self.style.ERROR('Failed to fetch states data from API'))
                return
                
        except requests.RequestException as e:
            self.stdout.write(self.style.ERROR(f'Failed to fetch states data: {str(e)}'))
            return
        
        with transaction.atomic():
            for country_data in states_data:
                try:
                    country_name = country_data.get('name', '').strip()
                    iso_code_2 = country_data.get('iso2', '').strip().upper()
                    iso_code_3 = country_data.get('iso3', '').strip().upper()
                    states_list = country_data.get('states', [])
                    
                    # Try to find the country in our database
                    country = None
                    if iso_code_2:
                        try:
                            country = Country.objects.get(iso_code_2=iso_code_2)
                        except Country.DoesNotExist:
                            pass
                    
                    if not country and iso_code_3:
                        try:
                            country = Country.objects.get(iso_code_3=iso_code_3)
                        except Country.DoesNotExist:
                            pass
                    
                    if not country and country_name:
                        try:
                            country = Country.objects.filter(name__icontains=country_name).first()
                        except Country.DoesNotExist:
                            pass
                    
                    if not country:
                        self.stdout.write(self.style.WARNING(f'Country not found: {country_name} ({iso_code_2})'))
                        continue
                    
                    # Track processed states to avoid duplicates within this country
                    processed_states = set()
                    
                    # Process states for this country
                    for state_data in states_list:
                        try:
                            state_name = state_data.get('name', '').strip()
                            state_code = state_data.get('state_code', '').strip()
                            
                            # Skip if state name is empty or already processed
                            if not state_name or state_name in processed_states:
                                continue
                            
                            # Skip if state already exists for this country (unless force_update)
                            if not force_update and State.objects.filter(country=country, name=state_name).exists():
                                processed_states.add(state_name)
                                continue
                            
                            # Determine state type based on country
                            state_type = 'state'
                            if country.iso_code_2 == 'CA':
                                state_type = 'province'
                            elif country.iso_code_2 == 'AU':
                                state_type = 'state'
                            elif country.iso_code_2 == 'IN':
                                state_type = 'state'
                            elif country.iso_code_2 == 'GB':
                                state_type = 'region'
                            
                            state, created = State.objects.update_or_create(
                                country=country,
                                name=state_name,
                                defaults={
                                    'code': state_code or '',
                                    'type': state_type,
                                    'is_active': True
                                }
                            )
                            
                            if created:
                                self.stdout.write(f'Created state: {state_name}, {country.name}')
                            else:
                                self.stdout.write(f'Updated state: {state_name}, {country.name}')
                            
                            # Mark as processed to avoid duplicates within this country
                            processed_states.add(state_name)
                                
                        except Exception as e:
                            self.stdout.write(self.style.ERROR(f'Error processing state {state_name}: {str(e)}'))
                            continue
                            
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Error processing country {country_name}: {str(e)}'))
                    continue
        
        self.stdout.write(self.style.SUCCESS(f'States populated: {State.objects.count()}'))

    def get_fallback_countries_data(self):
        """Fallback countries data if constants are not available"""
        return COUNTRIES_DATA[:10]  # Return first 10 countries as fallback 