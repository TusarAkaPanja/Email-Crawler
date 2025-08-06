from django.urls import path, include
from . import views

# Country URLs (read-only)
country_patterns = [
    path('', views.CountryListView.as_view(), name='country-list'),
]

# State URLs (read-only)
state_patterns = [
    path('by-country/<uuid:country_uuid>/', views.StateByCountryListView.as_view(), name='state-by-country-list'),
]

# Currency URLs (read-only)
currency_patterns = [
    path('', views.CurrencyListView.as_view(), name='currency-list'),
]

# Timezone URLs (read-only)
timezone_patterns = [
    path('', views.TimezoneListView.as_view(), name='timezone-list'),
]

# Main URL patterns
urlpatterns = [
    path('countries/', include(country_patterns)),
    path('states/', include(state_patterns)),
    path('currencies/', include(currency_patterns)),
    path('timezones/', include(timezone_patterns)),
] 