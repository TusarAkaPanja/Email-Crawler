from rest_framework import serializers
from django.db.models import Avg, Count
from django.utils import timezone
from .models import (
    Template, TemplateSection, TemplateLine, TemplateActionItem, 
    TemplateUsage, TemplateRating, TemplateLibrary, TemplateSubmission,
    FIELD_TYPE_CHOICES, CUSTOM_COMPONENT_CHOICES
)
from accounts.models import User, UserRoles


def get_user_full_name(user):
    """Helper function to get user's full name or username as fallback"""
    if not user:
        return None
    if hasattr(user, 'first_name') and hasattr(user, 'last_name') and user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    return user.username

class TemplateActionItemSerializer(serializers.ModelSerializer):
    """Serializer for template action items"""
    
    class Meta:
        model = TemplateActionItem
        fields = [
            'uuid', 'label', 'action_type', 'action_options', 'action_component',
            'is_other_option', 'other_option_text', 'action_placeholder_text', 'action_help_text', 
            'action_default_value', 'action_validation_rules',
            'is_required', 'is_active', 'order', 'width_percentage', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def validate_action_type(self, value):
        """Validate field type is in allowed choices"""
        valid_types = [choice[0] for choice in FIELD_TYPE_CHOICES]
        if value not in valid_types:
            raise serializers.ValidationError(f"Invalid action type. Must be one of: {valid_types}")
        return value

    def validate_action_component(self, value):
        """Validate custom component is in allowed choices when provided"""
        if value:
            valid_components = [choice[0] for choice in CUSTOM_COMPONENT_CHOICES]
            if value not in valid_components:
                raise serializers.ValidationError(f"Invalid action component. Must be one of: {valid_components}")
        return value

    def validate_width_percentage(self, value):
        """Validate width percentage is between 1 and 100"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Width percentage must be between 1 and 100")
        return value

    def validate(self, attrs):
        """Cross-field validation"""
        action_type = attrs.get('action_type')
        action_component = attrs.get('action_component')
        
        # If action_type is 'custom', action_component must be provided
        if action_type == 'custom' and not action_component:
            raise serializers.ValidationError("Action component is required when action type is 'custom'")
        
        # If action_type is not 'custom', action_component should not be provided
        if action_type != 'custom' and action_component:
            raise serializers.ValidationError("Action component should only be provided when action type is 'custom'")
        
        return attrs


class TemplateLineSerializer(serializers.ModelSerializer):
    """Serializer for template lines"""
    action_items = serializers.SerializerMethodField()
    action_item_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateLine
        fields = [
            'uuid', 'label', 'order', 'is_active', 'layout', 'width_distribution',
            'action_items', 'action_item_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_action_item_count(self, obj):
        """Get the count of active action items in this line"""
        return obj.action_items.filter(is_active=True).count()
        
    def get_action_items(self, obj):
        """Get action items sorted by order"""
        action_items = obj.action_items.filter(is_active=True).order_by('order')
        return TemplateActionItemSerializer(action_items, many=True, context=self.context).data


class TemplateSectionSerializer(serializers.ModelSerializer):
    """Serializer for template sections"""
    lines = serializers.SerializerMethodField()
    line_count = serializers.SerializerMethodField()
    action_item_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateSection
        fields = [
            'uuid', 'name', 'order', 'is_active', 'description',
            'lines', 'line_count', 'action_item_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_line_count(self, obj):
        """Get the count of active lines in this section"""
        return obj.lines.filter(is_active=True).count()

    def get_action_item_count(self, obj):
        """Get the total count of active action items across all lines in this section"""
        return TemplateActionItem.objects.filter(
            line__section=obj,
            line__is_active=True,
            is_active=True
        ).count()
    
    def get_lines(self, obj):
        """Get lines sorted by order"""
        lines = obj.lines.filter(is_active=True).order_by('order')
        return TemplateLineSerializer(lines, many=True, context=self.context).data


class TemplateSerializer(serializers.ModelSerializer):
    """Serializer for templates with comprehensive details"""
    sections = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    section_count = serializers.SerializerMethodField()
    line_count = serializers.SerializerMethodField()
    action_item_count = serializers.SerializerMethodField()
    average_rating = serializers.DecimalField(max_digits=3, decimal_places=2, read_only=True)
    rating_count = serializers.SerializerMethodField()
    is_in_user_library = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    
    class Meta:
        model = Template
        fields = [
            'uuid', 'name', 'is_active', 'is_deleted', 'is_global', 'is_shared',
            'category', 'tags', 'usage_count', 'average_rating', 'description',
            'sections', 'created_by_name', 'section_count', 'line_count', 'action_item_count',
            'rating_count', 'is_in_user_library', 'is_favorite', 'user_rating',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'usage_count', 'average_rating', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Get the full name of the creator"""
        return get_user_full_name(obj.created_by)

    def get_section_count(self, obj):
        """Get the count of active sections"""
        return obj.sections.filter(is_active=True).count()

    def get_line_count(self, obj):
        """Get the total count of active lines across all sections"""
        return TemplateLine.objects.filter(
            section__template=obj,
            section__is_active=True,
            is_active=True
        ).count()

    def get_action_item_count(self, obj):
        """Get the total count of active action items across all sections and lines"""
        return TemplateActionItem.objects.filter(
            line__section__template=obj,
            line__section__is_active=True,
            line__is_active=True,
            is_active=True
        ).count()
    
    def get_sections(self, obj):
        """Get sections sorted by order"""
        sections = obj.sections.filter(is_active=True).order_by('order')
        return TemplateSectionSerializer(sections, many=True, context=self.context).data

    def get_rating_count(self, obj):
        """Get the count of ratings for this template"""
        return obj.ratings.count()

    def get_is_in_user_library(self, obj):
        """Check if template is in current user's library"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return TemplateLibrary.objects.filter(
                user=request.user,
                template=obj
            ).exists()
        return False
    
    def get_is_favorite(self, obj):
        """Check if template is favorited by the current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            library_entry = TemplateLibrary.objects.filter(
                user=request.user,
                template=obj
            ).first()
            return library_entry.is_favorite if library_entry else False
        return False

    def get_user_rating(self, obj):
        """Get current user's rating for this template"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            rating = TemplateRating.objects.filter(
                user=request.user,
                template=obj
            ).first()
            return rating.rating if rating else None
        return None


class TemplateListSerializer(TemplateSerializer):
    """Simplified serializer for template listings"""
    
    class Meta(TemplateSerializer.Meta):
        fields = [
            'uuid', 'name', 'is_global', 'category', 'tags', 'usage_count',
            'average_rating', 'description', 'created_by_name', 'section_count',
            'line_count', 'action_item_count', 'rating_count', 'is_in_user_library', 'is_favorite', 'user_rating',
            'created_at', 'updated_at'
        ]


class TemplateCreateSerializer(serializers.ModelSerializer):
    """
    Enhanced serializer for creating complete templates with sections, lines, and action items in one call
    """
    sections = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        write_only=True,
        help_text="List of sections with their lines and action items to create"
    )
    
    class Meta:
        model = Template
        fields = [
            'name', 'is_global', 'is_shared', 'category', 'tags', 'description', 'sections'
        ]

    def validate_name(self, value):
        """Validate template name"""
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Template name must be at least 3 characters long")
        return value.strip()

    def validate_is_global(self, value):
        """Validate global template permissions"""
        user = self.context['request'].user
        
        # Only superadmins can create global templates
        if value and user.role.name != UserRoles.SUPERADMIN:
            raise serializers.ValidationError("Only superadmins can create global templates")
        return value

    def validate_tags(self, value):
        """Validate tags format"""
        if value and not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list")
        
        if value and len(value) > 10:
            raise serializers.ValidationError("Maximum 10 tags allowed")
        
        return value

    def validate_sections(self, value):
        """Validate sections structure"""
        if not value:
            return value
            
        if not isinstance(value, list):
            raise serializers.ValidationError("Sections must be a list")
        
        if len(value) > 20:
            raise serializers.ValidationError("Maximum 20 sections allowed per template")
        
        # Check for duplicate UUIDs in sections
        section_uuids = [section.get('uuid') for section in value if section.get('uuid')]
        if len(section_uuids) != len(set(section_uuids)):
            raise serializers.ValidationError("Duplicate section UUIDs found. Each section UUID must be unique.")
        
        # Check for duplicate order numbers in sections
        section_orders = []
        for section in value:
            if 'order' in section:
                order = section.get('order')
                if order < 1:
                    raise serializers.ValidationError(f"Section order must be greater than or equal to 1, found {order}")
                section_orders.append(order)
        
        if len(section_orders) != len(set(section_orders)):
            raise serializers.ValidationError("Duplicate section order numbers found. Each section must have a unique order.")
        
        for i, section in enumerate(value):
            # Validate section structure
            if not isinstance(section, dict):
                raise serializers.ValidationError(f"Section {i+1} must be an object")
            
            # Required fields for section
            if 'name' not in section:
                raise serializers.ValidationError(f"Section {i+1} must have a 'name' field")
            
            if len(section['name'].strip()) < 2:
                raise serializers.ValidationError(f"Section {i+1} name must be at least 2 characters long")
            
            # Set default order if not provided
            if 'order' not in section:
                section['order'] = i + 1  # Start from 1
            
            # Validate lines if provided
            if 'lines' in section:
                if not isinstance(section['lines'], list):
                    raise serializers.ValidationError(f"Section {i+1} lines must be a list")
                
                if len(section['lines']) > 100:
                    raise serializers.ValidationError(f"Section {i+1} can have maximum 100 lines")
                
                # Check for duplicate UUIDs in lines
                line_uuids = [line.get('uuid') for line in section['lines'] if line.get('uuid')]
                if len(line_uuids) != len(set(line_uuids)):
                    raise serializers.ValidationError(f"Duplicate line UUIDs found in section {i+1}. Each line UUID must be unique.")
                
                # Check for duplicate order numbers in lines
                line_orders = []
                for line in section['lines']:
                    if 'order' in line:
                        order = line.get('order')
                        if order < 1:
                            raise serializers.ValidationError(f"Line order in section {i+1} must be greater than or equal to 1, found {order}")
                        line_orders.append(order)
                
                if len(line_orders) != len(set(line_orders)):
                    raise serializers.ValidationError(f"Duplicate line order numbers found in section {i+1}. Each line must have a unique order.")
                
                for j, line in enumerate(section['lines']):
                    # Set default order if not provided
                    if 'order' not in line:
                        line['order'] = j + 1  # Start from 1
                    
                    self._validate_line_structure(line, i+1, j+1)
        
        return value

    def _validate_line_structure(self, line, section_num, line_num):
        """Validate individual line structure"""
        if not isinstance(line, dict):
            raise serializers.ValidationError(f"Section {section_num}, Line {line_num} must be an object")
        
        # Validate action_items if provided
        if 'action_items' in line:
            if not isinstance(line['action_items'], list):
                raise serializers.ValidationError(f"Section {section_num}, Line {line_num} action_items must be a list")
            
            if len(line['action_items']) > 10:
                raise serializers.ValidationError(f"Section {section_num}, Line {line_num} can have maximum 10 action items")
            
            # Check for duplicate UUIDs in action items
            action_item_uuids = [item.get('uuid') for item in line['action_items'] if item.get('uuid')]
            if len(action_item_uuids) != len(set(action_item_uuids)):
                raise serializers.ValidationError(f"Duplicate action item UUIDs found in section {section_num}, line {line_num}. Each action item UUID must be unique.")
            
            # Check for duplicate order numbers in action items
            action_item_orders = []
            for action_item in line['action_items']:
                if 'order' in action_item:
                    order = action_item.get('order')
                    if order < 1:
                        raise serializers.ValidationError(f"Action item order in section {section_num}, line {line_num} must be greater than or equal to 1, found {order}")
                    action_item_orders.append(order)
            
            if len(action_item_orders) != len(set(action_item_orders)):
                raise serializers.ValidationError(f"Duplicate action item order numbers found in section {section_num}, line {line_num}. Each action item must have a unique order.")
            
            total_width = 0
            for k, action_item in enumerate(line['action_items']):
                # Set default order if not provided
                if 'order' not in action_item:
                    action_item['order'] = k + 1  # Start from 1
                
                self._validate_action_item_structure(action_item, section_num, line_num, k+1)
                # Check width percentage
                width = action_item.get('width_percentage', 25)
                total_width += width
            
            # Validate total width doesn't exceed 100%
            if total_width > 100:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num} total action item widths ({total_width}%) exceed 100%"
                )

    def _validate_action_item_structure(self, action_item, section_num, line_num, action_item_num):
        """Validate individual action item structure"""
        if not isinstance(action_item, dict):
            raise serializers.ValidationError(f"Section {section_num}, Line {line_num}, Action Item {action_item_num} must be an object")
        
        # Required action item properties
        required_fields = ['action_type']
        for req_field in required_fields:
            if req_field not in action_item:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Action Item {action_item_num} must have '{req_field}' property"
                )
        
        # Validate action type
        valid_types = [choice[0] for choice in FIELD_TYPE_CHOICES]
        if action_item['action_type'] not in valid_types:
            raise serializers.ValidationError(
                f"Section {section_num}, Line {line_num}, Action Item {action_item_num} has invalid action_type. Must be one of: {valid_types}"
            )
        
        # Validate width percentage
        width = action_item.get('width_percentage', 25)
        if not isinstance(width, int) or not 1 <= width <= 100:
            raise serializers.ValidationError(
                f"Section {section_num}, Line {line_num}, Action Item {action_item_num} width_percentage must be between 1 and 100"
            )
        
        # Validate custom component if action_type is custom
        if action_item['action_type'] == 'custom':
            if 'action_component' not in action_item:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Action Item {action_item_num} of type 'custom' must specify 'action_component'"
                )
            valid_components = [choice[0] for choice in CUSTOM_COMPONENT_CHOICES]
            if action_item['action_component'] not in valid_components:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Action Item {action_item_num} has invalid action_component. Must be one of: {valid_components}"
                )
        
        # Validate choice fields have options
        if action_item['action_type'] in ['select', 'multiselect', 'radio']:
            action_options = action_item.get('action_options', [])
            if not action_options or len(action_options) < 2:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Action Item {action_item_num} of type '{action_item['action_type']}' must have at least 2 options in action_options"
                )

    def create(self, validated_data):
        sections_data = validated_data.pop('sections', [])
        user = self.context['request'].user
        
        # Set global flag automatically for superadmins
        if user.role.name == UserRoles.SUPERADMIN and 'is_global' not in validated_data:
            validated_data['is_global'] = True
        
        # Create the template
        template = Template.objects.create(
            created_by=user,
            updated_by=user,
            **validated_data
        )
        
        # If user is not a superadmin, add the template to their library automatically
        if user.role.name != UserRoles.SUPERADMIN:
            TemplateLibrary.objects.create(
                user=user,
                template=template,
                is_favorite=True
            )
        
        # Create sections, lines, and action items if provided
        for section_data in sections_data:
            lines_data = section_data.pop('lines', [])
            
            # Set default values for section
            section_data.setdefault('order', 0)
            section_data.setdefault('is_active', True)
            
            section = TemplateSection.objects.create(
                template=template,
                created_by=user,
                updated_by=user,
                **section_data
            )
            
            # Create lines for this section
            for line_data in lines_data:
                action_items_data = line_data.pop('action_items', [])
                
                # Set default values for line
                line_data.setdefault('order', 0)
                line_data.setdefault('is_active', True)
                line_data.setdefault('layout', 'horizontal')
                
                line = TemplateLine.objects.create(
                    section=section,
                    created_by=user,
                    updated_by=user,
                    **line_data
                )
                
                # Create action items for this line
                for action_item_data in action_items_data:
                    # Set default values for action item
                    action_item_data.setdefault('order', 0)
                    action_item_data.setdefault('is_active', True)
                    action_item_data.setdefault('is_required', False)
                    action_item_data.setdefault('action_validation_rules', {})
                    action_item_data.setdefault('width_percentage', 25)
                    
                    TemplateActionItem.objects.create(
                        line=line,
                        created_by=user,
                        updated_by=user,
                        **action_item_data
                    )
        
        return template

    def update(self, instance, validated_data):
        # If sections data is not provided, only update template fields
        sections_data = validated_data.pop('sections', None)
        user = self.context['request'].user
        
        # Update template fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.updated_by = user
        instance.save()
        
        # If user is not a superadmin, ensure the template is in their library
        if user.role.name != UserRoles.SUPERADMIN:
            # Check if template is already in user's library
            library_entry = TemplateLibrary.objects.filter(
                user=user,
                template=instance
            ).first()
            
            # If not, add it
            if not library_entry:
                TemplateLibrary.objects.create(
                    user=user,
                    template=instance,
                    is_favorite=True
                )
        
        # If sections data is provided, update sections
        if sections_data is not None:
            # First, get all existing sections to track updates and deletions
            existing_sections = {str(section.uuid): section for section in instance.sections.all()}
            updated_section_uuids = []
            
            # Track used order numbers to prevent duplicates
            used_orders = set()
            
            # Process each section
            for section_index, section_data in enumerate(sections_data):
                section_uuid = section_data.pop('uuid', None)
                lines_data = section_data.pop('lines', [])
                
                # Ensure order starts from 1 and is unique
                order = section_data.get('order', section_index + 1)
                if order < 1:
                    order = section_index + 1
                
                # Find next available order if duplicate
                while order in used_orders:
                    order += 1
                
                used_orders.add(order)
                section_data['order'] = order
                
                if section_uuid and section_uuid in existing_sections:
                    # Update existing section
                    section = existing_sections[section_uuid]
                    for attr, value in section_data.items():
                        setattr(section, attr, value)
                    section.updated_by = user
                    section.save()
                    updated_section_uuids.append(section_uuid)
                else:
                    # Create new section
                    section_data.setdefault('is_active', True)
                    section = TemplateSection.objects.create(
                        template=instance,
                        created_by=user,
                        updated_by=user,
                        **section_data
                    )
                
                # Process lines for this section
                self._process_lines(section, lines_data, user)
            
            # Delete sections that are no longer present
            for section_uuid, section in existing_sections.items():
                if section_uuid not in updated_section_uuids:
                    section.delete()  # Hard delete the section and its related items
        
        return instance
    
    def _process_lines(self, section, lines_data, user):
        # Get existing lines to track updates and deletions
        existing_lines = {str(line.uuid): line for line in section.lines.all()}
        updated_line_uuids = []
        
        # Track used order numbers to prevent duplicates
        used_orders = set()
        
        # Process each line
        for line_index, line_data in enumerate(lines_data):
            line_uuid = line_data.pop('uuid', None)
            # Use .pop(key, None) to handle case where action_items is not provided
            action_items_data = line_data.pop('action_items', None)
            
            # Ensure order starts from 1 and is unique
            order = line_data.get('order', line_index + 1)
            if order < 1:
                order = line_index + 1
            
            # Find next available order if duplicate
            while order in used_orders:
                order += 1
            
            used_orders.add(order)
            line_data['order'] = order
            
            if line_uuid and line_uuid in existing_lines:
                # Update existing line
                line = existing_lines[line_uuid]
                for attr, value in line_data.items():
                    setattr(line, attr, value)
                line.updated_by = user
                line.save()
                updated_line_uuids.append(line_uuid)
            else:
                # Create new line
                line_data.setdefault('is_active', True)
                line_data.setdefault('layout', 'horizontal')
                line = TemplateLine.objects.create(
                    section=section,
                    created_by=user,
                    updated_by=user,
                    **line_data
                )
            
            # Process action items for this line only if provided
            if action_items_data is not None:
                self._process_action_items(line, action_items_data, user)
        
        # Delete lines that are no longer present
        for line_uuid, line in existing_lines.items():
            if line_uuid not in updated_line_uuids:
                line.delete()  # Hard delete the line and its action items
    
    def _process_action_items(self, line, action_items_data, user):
        # Get existing action items to track updates and deletions
        existing_action_items = {str(action_item.uuid): action_item for action_item in line.action_items.all()}
        updated_action_item_uuids = []
        
        # Track used order numbers to prevent duplicates
        used_orders = set()
        
        # Process each action item
        for action_item_index, action_item_data in enumerate(action_items_data):
            action_item_uuid = action_item_data.pop('uuid', None)
            
            # Ensure order starts from 1 and is unique
            order = action_item_data.get('order', action_item_index + 1)
            if order < 1:
                order = action_item_index + 1
            
            # Find next available order if duplicate
            while order in used_orders:
                order += 1
            
            used_orders.add(order)
            action_item_data['order'] = order
            
            if action_item_uuid and action_item_uuid in existing_action_items:
                # Update existing action item
                action_item = existing_action_items[action_item_uuid]
                for attr, value in action_item_data.items():
                    setattr(action_item, attr, value)
                action_item.updated_by = user
                action_item.save()
                updated_action_item_uuids.append(action_item_uuid)
            else:
                # Create new action item
                action_item_data.setdefault('is_active', True)
                action_item_data.setdefault('is_required', False)
                action_item_data.setdefault('action_validation_rules', {})
                action_item_data.setdefault('width_percentage', 25)
                TemplateActionItem.objects.create(
                    line=line,
                    created_by=user,
                    updated_by=user,
                    **action_item_data
                )
        
        # Delete action items that are no longer present
        for action_item_uuid, action_item in existing_action_items.items():
            if action_item_uuid not in updated_action_item_uuids:
                action_item.delete()  # Hard delete


class TemplateUsageSerializer(serializers.ModelSerializer):
    """Serializer for template usage tracking"""
    template_name = serializers.CharField(source='template.name', read_only=True)
    user_name = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateUsage
        fields = ['uuid', 'template_name', 'user_name', 'used_at', 'session_id']
        read_only_fields = ['uuid', 'used_at']
    
    def get_user_name(self, obj):
        return get_user_full_name(obj.user)


class TemplateRatingSerializer(serializers.ModelSerializer):
    """Serializer for template ratings"""
    template_name = serializers.CharField(source='template.name', read_only=True)
    user_name = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateRating
        fields = ['uuid', 'template_name', 'user_name', 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def validate_rating(self, value):
        """Validate rating is between 1 and 5"""
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def get_user_name(self, obj):
        return get_user_full_name(obj.user)


class TemplateRatingCreateSerializer(TemplateRatingSerializer):
    """Serializer for creating/updating template ratings"""
    template_uuid = serializers.UUIDField(write_only=True)
    
    class Meta(TemplateRatingSerializer.Meta):
        fields = TemplateRatingSerializer.Meta.fields + ['template_uuid']

    def validate_template_uuid(self, value):
        """Validate template exists"""
        try:
            template = Template.objects.get(uuid=value, is_active=True, is_deleted=False)
            # check if template is in user's library or is global
            user = self.context['request'].user
            if not TemplateLibrary.objects.filter(user=user, template__uuid=value).exists() or template.is_global == False:
                raise serializers.ValidationError("Template is not in your library or is not global")
            return value
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")

    def validate_rating(self, value):
        """Validate rating is between 1 and 5"""
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value

    def create(self, validated_data):
        try:
            template_uuid = validated_data.pop('template_uuid')
            template = Template.objects.get(uuid=template_uuid)
            user = self.context['request'].user
            
            # Check if user already rated this template
            existing_rating = TemplateRating.objects.filter(
                template=template,
                user=user
            ).first()
            
            if existing_rating:
                # Update existing rating
                for attr, value in validated_data.items():
                    setattr(existing_rating, attr, value)
                existing_rating.updated_by = user
                existing_rating.save()
                return existing_rating
            else:
                # Create new rating
                rating = TemplateRating.objects.create(
                    template=template,
                    user=user,
                    created_by=user,
                    updated_by=user,
                    **validated_data
                )
                return rating
        except Exception as e:
            raise serializers.ValidationError(str(e))


class TemplateLibrarySerializer(serializers.ModelSerializer):
    """Serializer for template library entries"""
    template = TemplateListSerializer(read_only=True)
    
    class Meta:
        model = TemplateLibrary
        fields = ['uuid', 'template', 'added_at', 'is_favorite', 'notes']
        read_only_fields = ['uuid', 'added_at']


class TemplateLibraryCreateSerializer(serializers.ModelSerializer):
    """Serializer for adding templates to library"""
    template_uuid = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = TemplateLibrary
        fields = ['template_uuid', 'is_favorite', 'notes']
        read_only_fields = ['uuid', 'added_at']
        extra_kwargs = {
            'template_uuid': {'required': True},
            'is_favorite': {'required': False},
            'notes': {'required': False}
        }

    def validate_template_uuid(self, value):
        """Validate template exists and is accessible"""
        try:
            template = Template.objects.get(uuid=value, is_active=True, is_deleted=False)
            
            # Check if template is global or user has access
            user = self.context['request'].user
            if not template.is_global and template.created_by != user:
                # Check if it's shared with user's organization
                if not template.is_shared:
                    raise serializers.ValidationError("You don't have access to this template")
            
            return value
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")

    def validate(self, attrs):
        """Validate the data"""
        # No longer need to check if template is already in library
        return attrs

    def create(self, validated_data):
        template_uuid = validated_data.pop('template_uuid')
        template = Template.objects.get(uuid=template_uuid)
        user = self.context['request'].user
        
        # Use update_or_create instead of create
        library_entry, created = TemplateLibrary.objects.update_or_create(
            user=user,
            template=template,
            defaults=validated_data
        )
        return library_entry

class TemplateInfoSerializer(serializers.ModelSerializer):
    """Serializer for template information"""
    class Meta:
        model = Template
        fields = ['uuid', 'name']

class TemplateSubmissionSerializer(serializers.ModelSerializer):
    """Serializer for template submissions"""
    template = TemplateInfoSerializer(read_only=True)
    user_name = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateSubmission
        fields = [
            'uuid', 'template', 'user_name', 'submission_data',
            'label', 'description', 'generation_type', 'generation_script',
            'is_completed', 'completed_at', 'is_active', 'is_deleted',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']
    
    def get_user_name(self, obj):
        return get_user_full_name(obj.user)


class TemplateSubmissionCreateSerializer(serializers.Serializer):
    """Enhanced serializer for creating template submissions with validation"""
    template_uuid = serializers.UUIDField(required=True)
    label = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    is_completed = serializers.BooleanField(default=False)
    submission_data = serializers.DictField(required=True)
    generation_type = serializers.CharField(required=False, default='manual')
    generation_script = serializers.CharField(required=False, allow_blank=True)
    
    def validate_template_uuid(self, value):
        """
        Validate that:
        1. The template exists
        2. The template is in user's library or is global
        """
        try:
            template = Template.objects.get(uuid=value, is_active=True, is_deleted=False)
            user = self.context['request'].user
            
            # Check if template is in user's library
            if not TemplateLibrary.objects.filter(user=user, template=template).exists() and not template.is_global:
                raise serializers.ValidationError("Template is not in your library")
            
            return value
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")
    
    def validate_generation_type(self, value):
        """Validate generation type"""
        if value not in ['manual', 'ai']:
            raise serializers.ValidationError("Invalid generation type")
        return value
    
    def validate_submission_data(self, value):
        """
        Validate the submission data matches the template structure
        and action items have valid answers according to their types
        """
        if not isinstance(value, dict):
            raise serializers.ValidationError("Submission data must be a dictionary")
        
        # Get template from context
        try:
            template_uuid = self.initial_data.get('template_uuid')
            if not template_uuid:
                raise serializers.ValidationError("Template UUID is required")
            
            template = Template.objects.get(uuid=template_uuid, is_active=True, is_deleted=False)
            
            # Basic template structure validation
            if 'sections' not in value or not isinstance(value['sections'], list):
                raise serializers.ValidationError("Submission must include sections list")
            
            # Track all action item UUIDs in template for validation
            template_action_items = {}
            for section in template.sections.filter(is_active=True):
                for line in section.lines.filter(is_active=True):
                    for action_item in line.action_items.filter(is_active=True):
                        template_action_items[str(action_item.uuid)] = action_item
            
            # Validate sections and action_items
            for section_data in value['sections']:
                if 'uuid' not in section_data:
                    raise serializers.ValidationError("Each section must have a uuid")
                
                if 'lines' not in section_data or not isinstance(section_data['lines'], list):
                    raise serializers.ValidationError(f"Section {section_data['uuid']} must include lines list")
                
                for line_data in section_data['lines']:
                    if 'uuid' not in line_data:
                        raise serializers.ValidationError("Each line must have a uuid")
                    
                    if 'action_items' not in line_data or not isinstance(line_data['action_items'], list):
                        raise serializers.ValidationError(f"Line {line_data['uuid']} must include action_items list")
                    
                    for action_item_data in line_data['action_items']:
                        if 'uuid' not in action_item_data:
                            raise serializers.ValidationError("Each action_item must have a uuid")
                        
                        action_item_uuid = str(action_item_data['uuid'])
                        if action_item_uuid not in template_action_items:
                            raise serializers.ValidationError(f"Action item {action_item_uuid} not found in template")
                        
                        # Validate answer based on action_item type
                        if 'answer' not in action_item_data:
                            if template_action_items[action_item_uuid].is_required:
                                raise serializers.ValidationError(f"Answer is required for action item {action_item_uuid}")
                            continue
                        
                        self._validate_action_item_answer(template_action_items[action_item_uuid], action_item_data['answer'])
            
            return value
        
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")
    
    def _validate_action_item_answer(self, action_item, answer):
        """Validate an answer based on action item type"""
        action_type = action_item.action_type
        
        # Handle empty answers for non-required fields
        if answer in ['', None]:
            if action_item.is_required:
                raise serializers.ValidationError(f"Answer is required for {action_item.label}")
            return
        
        # Validate number type
        if action_type == 'number':
            try:
                float(answer)
            except (ValueError, TypeError):
                raise serializers.ValidationError(f"Invalid number format for {action_item.label}: {answer}")
        
        # Validate select/radio (single choice)
        elif action_type in ['select', 'radio']:
            options = action_item.action_options
            if options and answer not in options:
                # Check if "other" option is allowed
                if not (action_item.is_other_option and answer == action_item.other_option_text):
                    raise serializers.ValidationError(
                        f"Invalid option for {action_item.label}: {answer}. Must be one of: {options}"
                    )
        
        # Validate multiselect (multiple choices)
        elif action_type == 'multiselect':
            options = action_item.action_options
            if options:
                # Split by comma for multiple selections
                selected = [opt.strip() for opt in str(answer).split(',')] if isinstance(answer, str) else [answer]
                for option in selected:
                    if option not in options:
                        # Check if "other" option is allowed
                        if not (action_item.is_other_option and option == action_item.other_option_text):
                            raise serializers.ValidationError(
                                f"Invalid option for {action_item.label}: {option}. Must be one of: {options}"
                            )
        
        # Custom validation rules if provided
        validation_rules = action_item.action_validation_rules
        if validation_rules:
            if 'min_length' in validation_rules and len(str(answer)) < validation_rules['min_length']:
                raise serializers.ValidationError(
                    f"Answer for {action_item.label} is too short. Minimum length: {validation_rules['min_length']}"
                )
            
            if 'max_length' in validation_rules and len(str(answer)) > validation_rules['max_length']:
                raise serializers.ValidationError(
                    f"Answer for {action_item.label} is too long. Maximum length: {validation_rules['max_length']}"
                )
    
    def create(self, validated_data):
        """Create a template submission record"""
        template_uuid = validated_data.pop('template_uuid')
        template = Template.objects.get(uuid=template_uuid)
        user = self.context['request'].user
        
        # Set completion timestamp if completed
        completed_at = None
        if validated_data.get('is_completed', False):
            completed_at = timezone.now()
        
        # Create submission record
        submission = TemplateSubmission.objects.create(
            template=template,
            user=user,
            completed_at=completed_at,
            **validated_data
        )
        
        # Create usage record - handle UserSession requirement
        try:
            # Try to get current session
            from accounts.models import UserSession
            request = self.context.get('request')
            if hasattr(request, 'session'):
                session_id = request.session.session_key
                if not session_id:
                    request.session.create()
                    session_id = request.session.session_key
                
                session, _ = UserSession.objects.get_or_create(
                    session_id=session_id,
                    user=user
                )
                
                TemplateUsage.objects.create(
                    template=template,
                    user=user,
                    session_id=session
                )
        except ImportError:
            # If UserSession is not available, just skip usage tracking
            pass
        except Exception as e:
            # Log error but don't fail the submission creation
            print(f"Error creating template usage: {str(e)}")
        
        return submission
    
    def update(self, instance, validated_data):
        """Update a template submission record"""
        # No need to revalidate template_uuid as it can't be changed
        user = self.context['request'].user
        
        # Update submission data
        if 'submission_data' in validated_data:
            instance.submission_data = validated_data['submission_data']
        
        if 'label' in validated_data:
            instance.label = validated_data['label']
            
        if 'description' in validated_data:
            instance.description = validated_data['description']
            
        if 'generation_type' in validated_data:
            instance.generation_type = validated_data['generation_type']
            
        if 'generation_script' in validated_data:
            instance.generation_script = validated_data['generation_script']
        
        # Handle completion status changes
        if validated_data.get('is_completed', False) and not instance.is_completed:
            instance.is_completed = True
            instance.completed_at = timezone.now()
        
        instance.save()
        return instance

