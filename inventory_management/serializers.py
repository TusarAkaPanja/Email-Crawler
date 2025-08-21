from rest_framework import serializers
from django.db.models import Count, Q
from django.utils import timezone
from .models import InventoryCategory, InventoryItem
from accounts.models import User, Organization


def get_user_full_name(user):
    """Helper function to get user's full name or username as fallback"""
    if not user:
        return None
    if hasattr(user, 'first_name') and hasattr(user, 'last_name') and user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    return user.username


class OrganizationSerializer(serializers.ModelSerializer):
    """Serializer for organization information"""
    
    class Meta:
        model = Organization
        fields = ['uuid', 'name', 'organization_type']


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user information"""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['uuid', 'email', 'first_name', 'last_name', 'full_name']
    
    def get_full_name(self, obj):
        return get_user_full_name(obj)


class InventoryCategorySerializer(serializers.ModelSerializer):
    """Serializer for inventory categories"""
    organization = OrganizationSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    updated_by = UserSerializer(read_only=True)
    item_count = serializers.SerializerMethodField()
    
    class Meta:
        model = InventoryCategory
        fields = [
            'uuid', 'name', 'slug', 'description', 'organization', 'is_active',
            'created_by', 'updated_by', 'created_at', 'updated_at', 'item_count'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'organization', 'created_by', 'updated_by', 'item_count']
    
    def get_item_count(self, obj):
        """Get the count of active items in this category"""
        return obj.items.filter(is_active=True, is_deleted=False).count()


class InventoryCategoryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating inventory categories"""
    
    class Meta:
        model = InventoryCategory
        fields = ['name', 'description']
    
    def validate_name(self, value):
        """Validate category name is unique within the organization"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        
        if not organization:
            raise serializers.ValidationError("Organization is required")
        
        # Check if category with same name exists in the organization
        existing_category = InventoryCategory.objects.filter(
            name__iexact=value,
            organization=organization,
            is_deleted=False
        ).first()
        
        if existing_category:
            raise serializers.ValidationError(f"Category with name '{value}' already exists in this organization")
        
        return value


class InventoryCategoryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating inventory categories"""
    
    class Meta:
        model = InventoryCategory
        fields = ['name', 'description', 'is_active']
    
    def validate_name(self, value):
        """Validate category name is unique within the organization"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        instance = self.instance
        
        if not organization:
            raise serializers.ValidationError("Organization is required")
        
        # Check if category with same name exists in the organization (excluding current instance)
        existing_category = InventoryCategory.objects.filter(
            name__iexact=value,
            organization=organization,
            is_deleted=False
        ).exclude(uuid=instance.uuid).first()
        
        if existing_category:
            raise serializers.ValidationError(f"Category with name '{value}' already exists in this organization")
        
        return value


class InventoryItemSerializer(serializers.ModelSerializer):
    """Serializer for inventory items"""
    category = InventoryCategorySerializer(read_only=True)
    organization = OrganizationSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    updated_by = UserSerializer(read_only=True)
    
    class Meta:
        model = InventoryItem
        fields = [
            'uuid', 'name', 'slug', 'count', 'description', 'category', 'organization',
            'is_active', 'created_by', 'updated_by', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'organization', 'created_by', 'updated_by']


class InventoryItemCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating inventory items"""
    category_uuid = serializers.UUIDField(write_only=True)
    count = serializers.IntegerField(required=False, allow_null=True)
    
    class Meta:
        model = InventoryItem
        fields = ['name', 'description', 'category_uuid', 'count']

    def validate_count(self, value):
        """Validate count is a positive integer"""
        if value is None:
            return None
        if value < 0:
            raise serializers.ValidationError("Count must be a positive integer")
        return value
        
    
    def validate_category_uuid(self, value):
        """Validate category exists and belongs to the organization"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        
        if not organization:
            raise serializers.ValidationError("Organization is required")
        
        try:
            category = InventoryCategory.objects.get(
                uuid=value,
                organization=organization,
                is_active=True,
                is_deleted=False
            )
            # Store category for later use
            self.context['category'] = category
            return value
        except InventoryCategory.DoesNotExist:
            raise serializers.ValidationError("Invalid category or category not found in this organization")
    
    def validate_name(self, value):
        """Validate item name is unique within the category"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        category = self.context.get('category')
        
        if not category:
            return value
        
        # Check if item with same name exists in the category
        existing_item = InventoryItem.objects.filter(
            name__iexact=value,
            category=category,
            organization=organization,
            is_deleted=False
        ).first()
        
        if existing_item:
            raise serializers.ValidationError(f"Item with name '{value}' already exists in this category")
        
        return value


class InventoryItemUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating inventory items"""
    category_uuid = serializers.UUIDField(write_only=True, required=False)
    count = serializers.IntegerField(required=False, allow_null=True)
    class Meta:
        model = InventoryItem
        fields = ['name', 'description', 'count', 'category_uuid', 'is_active']

    def validate_count(self, value):
        """Validate count is a positive integer"""
        if value is None:
            return None
        if value < 0:
            raise serializers.ValidationError("Count must be a positive integer")
        return value
    
    def validate_category_uuid(self, value):
        """Validate category exists and belongs to the organization"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        instance = self.instance
        
        if not organization:
            raise serializers.ValidationError("Organization is required")
        
        try:
            category = InventoryCategory.objects.get(
                uuid=value,
                organization=organization,
                is_active=True,
                is_deleted=False
            )
            # Store category for later use
            self.context['category'] = category
            return value
        except InventoryCategory.DoesNotExist:
            raise serializers.ValidationError("Invalid category or category not found in this organization")
    
    def validate_name(self, value):
        """Validate item name is unique within the category"""
        user = self.context['request'].user
        organization = self.context.get('organization')
        category = self.context.get('category') or self.instance.category
        instance = self.instance
        
        if not category:
            return value
        
        # Check if item with same name exists in the category (excluding current instance)
        existing_item = InventoryItem.objects.filter(
            name__iexact=value,
            category=category,
            organization=organization,
            is_deleted=False
        ).exclude(uuid=instance.uuid).first()
        
        if existing_item:
            raise serializers.ValidationError(f"Item with name '{value}' already exists in this category")
        
        return value

class InventoryItemListSerializer(serializers.ModelSerializer):
    """Serializer for listing inventory items with summary information"""
    category = serializers.SerializerMethodField()
    organization = OrganizationSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    
    class Meta:
        model = InventoryItem
        fields = [
            'uuid', 'name', 'slug', 'count', 'description', 'category', 'organization',
            'is_active', 'created_by', 'created_at'
        ]
    
    def get_category(self, obj):
        """Get category information"""
        return {
            'uuid': obj.category.uuid,
            'name': obj.category.name
        }
    
class InventoryItemDetailSerializer(serializers.ModelSerializer):
    """Serializer for detailed inventory item information"""
    class Meta:
        model = InventoryItem
        fields = ['uuid', 'name', 'slug', 'count', 'description', 'category', 'organization', 'is_active', 'created_by', 'created_at', 'updated_at']

class InventoryCategoryListSerializer(serializers.ModelSerializer):
    """Serializer for listing inventory categories with summary information"""
    organization = OrganizationSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    items = InventoryItemDetailSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    
    class Meta:
        model = InventoryCategory
        fields = [
            'uuid', 'name', 'slug', 'description', 'organization', 'is_active',
            'created_by', 'created_at', 'item_count', 'items'
        ]
    
    def get_item_count(self, obj):
        """Get the count of active items in this category"""
        return obj.items.filter(is_active=True, is_deleted=False).count()


