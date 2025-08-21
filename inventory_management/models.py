from django.db import models
from accounts.models import User, Organization
from django.utils.text import slugify
import uuid

# Inventory Management Models

class InventoryCategory(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='inventory_categories', null=True, blank=True)
    slug = models.SlugField(max_length=100, unique=True, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_inventory_categories')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_inventory_categories')
    
    class Meta:
        verbose_name = 'Inventory Category'
        verbose_name_plural = 'Inventory Categories'
        db_table = 'inventory_categories'

    def __str__(self):
        return f"{self.name} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        if not self.slug:
            # Create a shorter slug using only the first 8 characters of UUID
            base_slug = slugify(self.name)
            unique_id = str(self.uuid)[:8]
            self.slug = f"{base_slug}-{unique_id}"
        super().save(*args, **kwargs)


class InventoryItem(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    category = models.ForeignKey(InventoryCategory, on_delete=models.CASCADE, related_name='items')
    slug = models.SlugField(max_length=100, unique=True, null=True, blank=True)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='items', null=True, blank=True)
    count = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_inventory_items')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_inventory_items')

    class Meta:
        verbose_name = 'Inventory Item'
        verbose_name_plural = 'Inventory Items'
        db_table = 'inventory_items'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['is_active']),
            models.Index(fields=['is_deleted']),
            models.Index(fields=['category']),
        ]

    def __str__(self):
        return f"{self.name} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        if not self.slug:
            # Create a shorter slug using only the first 8 characters of UUID
            base_slug = slugify(self.name)
            unique_id = str(self.uuid)[:8]
            self.slug = f"{base_slug}-{unique_id}"
        super().save(*args, **kwargs)