import uuid
from django.db import models
from django.utils.text import slugify


class Country(models.Model):
    """
    Country model with ISO codes and basic information
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=100, unique=True)
    iso_code_2 = models.CharField(max_length=2, unique=True, help_text="ISO 3166-1 alpha-2 code")
    iso_code_3 = models.CharField(max_length=3, unique=True, help_text="ISO 3166-1 alpha-3 code")
    numeric_code = models.CharField(max_length=3, unique=True, help_text="ISO 3166-1 numeric code")
    phone_code = models.CharField(max_length=10, help_text="Country calling code")
    capital = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)
    subregion = models.CharField(max_length=100, blank=True)
    flag_emoji = models.CharField(max_length=10, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Country'
        verbose_name_plural = 'Countries'
        db_table = 'countries'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class State(models.Model):
    """
    State/Province model linked to countries
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='states')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, help_text="State/Province code")
    type = models.CharField(max_length=50, choices=[
        ('state', 'State'),
        ('province', 'Province'),
        ('territory', 'Territory'),
        ('region', 'Region'),
        ('district', 'District'),
        ('other', 'Other')
    ], default='state')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'State'
        verbose_name_plural = 'States'
        db_table = 'states'
        unique_together = ['country', 'name']
        ordering = ['country__name', 'name']
    
    def __str__(self):
        return f"{self.name}, {self.country.name}"


class Currency(models.Model):
    """
    Currency model with ISO codes and exchange information
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=3, unique=True, help_text="ISO 4217 currency code")
    symbol = models.CharField(max_length=10, help_text="Currency symbol")
    decimal_places = models.PositiveIntegerField(default=2, help_text="Number of decimal places")
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='currencies', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Currency'
        verbose_name_plural = 'Currencies'
        db_table = 'currencies'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class Timezone(models.Model):
    """
    Timezone model with IANA timezone identifiers
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=100, unique=True, help_text="IANA timezone identifier")
    display_name = models.CharField(max_length=100, help_text="Human-readable timezone name")
    utc_offset = models.CharField(max_length=10, help_text="UTC offset (e.g., +05:30)")
    region = models.CharField(max_length=100, blank=True)
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='timezones', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Timezone'
        verbose_name_plural = 'Timezones'
        db_table = 'timezones'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.display_name} ({self.utc_offset})"
