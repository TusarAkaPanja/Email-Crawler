from rest_framework import serializers
from django.db.models import Avg, Count
from django.utils import timezone
from .models import (
    Template, TemplateSection, TemplateLine, TemplateSectionField, 
    TemplateUsage, TemplateRating, TemplateLibrary, TemplateSubmission,
    FIELD_TYPE_CHOICES, CUSTOM_COMPONENT_CHOICES
)
from accounts.models import User, UserRoles


class TemplateSectionFieldSerializer(serializers.ModelSerializer):
    """Serializer for template section fields"""
    
    class Meta:
        model = TemplateSectionField
        fields = [
            'uuid', 'label', 'field_type', 'field_options', 'custom_component',
            'placeholder_text', 'help_text', 'default_value', 'validation_rules',
            'is_required', 'is_active', 'order', 'width_percentage', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def validate_field_type(self, value):
        """Validate field type is in allowed choices"""
        valid_types = [choice[0] for choice in FIELD_TYPE_CHOICES]
        if value not in valid_types:
            raise serializers.ValidationError(f"Invalid field type. Must be one of: {valid_types}")
        return value

    def validate_custom_component(self, value):
        """Validate custom component is in allowed choices when provided"""
        if value:
            valid_components = [choice[0] for choice in CUSTOM_COMPONENT_CHOICES]
            if value not in valid_components:
                raise serializers.ValidationError(f"Invalid custom component. Must be one of: {valid_components}")
        return value

    def validate_width_percentage(self, value):
        """Validate width percentage is between 1 and 100"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Width percentage must be between 1 and 100")
        return value

    def validate(self, attrs):
        """Cross-field validation"""
        field_type = attrs.get('field_type')
        custom_component = attrs.get('custom_component')
        
        # If field_type is 'custom', custom_component must be provided
        if field_type == 'custom' and not custom_component:
            raise serializers.ValidationError("Custom component is required when field type is 'custom'")
        
        # If field_type is not 'custom', custom_component should not be provided
        if field_type != 'custom' and custom_component:
            raise serializers.ValidationError("Custom component should only be provided when field type is 'custom'")
        
        return attrs


class TemplateLineSerializer(serializers.ModelSerializer):
    """Serializer for template lines"""
    fields = TemplateSectionFieldSerializer(many=True, read_only=True)
    field_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateLine
        fields = [
            'uuid', 'label', 'order', 'is_active', 'layout', 'width_distribution',
            'fields', 'field_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_field_count(self, obj):
        """Get the count of active fields in this line"""
        return obj.fields.filter(is_active=True).count()


class TemplateSectionSerializer(serializers.ModelSerializer):
    """Serializer for template sections"""
    lines = TemplateLineSerializer(many=True, read_only=True)
    line_count = serializers.SerializerMethodField()
    field_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TemplateSection
        fields = [
            'uuid', 'name', 'order', 'is_active', 'description',
            'lines', 'line_count', 'field_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_line_count(self, obj):
        """Get the count of active lines in this section"""
        return obj.lines.filter(is_active=True).count()

    def get_field_count(self, obj):
        """Get the total count of active fields across all lines in this section"""
        return TemplateSectionField.objects.filter(
            line__section=obj,
            line__is_active=True,
            is_active=True
        ).count()


class TemplateSerializer(serializers.ModelSerializer):
    """Serializer for templates with comprehensive details"""
    sections = TemplateSectionSerializer(many=True, read_only=True)
    created_by_name = serializers.SerializerMethodField()
    section_count = serializers.SerializerMethodField()
    line_count = serializers.SerializerMethodField()
    field_count = serializers.SerializerMethodField()
    average_rating = serializers.DecimalField(max_digits=3, decimal_places=2, read_only=True)
    rating_count = serializers.SerializerMethodField()
    is_in_user_library = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    
    class Meta:
        model = Template
        fields = [
            'uuid', 'name', 'is_active', 'is_deleted', 'is_global', 'is_shared',
            'category', 'tags', 'usage_count', 'average_rating', 'description',
            'sections', 'created_by_name', 'section_count', 'line_count', 'field_count',
            'rating_count', 'is_in_user_library', 'user_rating',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'usage_count', 'average_rating', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Get the full name of the creator"""
        return obj.created_by.get_full_name() if obj.created_by else None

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

    def get_field_count(self, obj):
        """Get the total count of active fields across all sections and lines"""
        return TemplateSectionField.objects.filter(
            line__section__template=obj,
            line__section__is_active=True,
            line__is_active=True,
            is_active=True
        ).count()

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
            'line_count', 'field_count', 'rating_count', 'is_in_user_library', 'user_rating',
            'created_at', 'updated_at'
        ]


class TemplateCreateSerializer(serializers.ModelSerializer):
    """
    Enhanced serializer for creating complete templates with sections, lines, and fields in one call
    """
    sections = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        write_only=True,
        help_text="List of sections with their lines and fields to create"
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
        
        for i, section in enumerate(value):
            # Validate section structure
            if not isinstance(section, dict):
                raise serializers.ValidationError(f"Section {i+1} must be an object")
            
            # Required fields for section
            if 'name' not in section:
                raise serializers.ValidationError(f"Section {i+1} must have a 'name' field")
            
            if len(section['name'].strip()) < 2:
                raise serializers.ValidationError(f"Section {i+1} name must be at least 2 characters long")
            
            # Validate lines if provided
            if 'lines' in section:
                if not isinstance(section['lines'], list):
                    raise serializers.ValidationError(f"Section {i+1} lines must be a list")
                
                if len(section['lines']) > 100:
                    raise serializers.ValidationError(f"Section {i+1} can have maximum 100 lines")
                
                for j, line in enumerate(section['lines']):
                    self._validate_line_structure(line, i+1, j+1)
        
        return value

    def _validate_line_structure(self, line, section_num, line_num):
        """Validate individual line structure"""
        if not isinstance(line, dict):
            raise serializers.ValidationError(f"Section {section_num}, Line {line_num} must be an object")
        
        # Validate fields if provided
        if 'fields' in line:
            if not isinstance(line['fields'], list):
                raise serializers.ValidationError(f"Section {section_num}, Line {line_num} fields must be a list")
            
            if len(line['fields']) > 10:
                raise serializers.ValidationError(f"Section {section_num}, Line {line_num} can have maximum 10 fields")
            
            total_width = 0
            for k, field in enumerate(line['fields']):
                self._validate_field_structure(field, section_num, line_num, k+1)
                # Check width percentage
                width = field.get('width_percentage', 25)
                total_width += width
            
            # Validate total width doesn't exceed 100%
            if total_width > 100:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num} total field widths ({total_width}%) exceed 100%"
                )

    def _validate_field_structure(self, field, section_num, line_num, field_num):
        """Validate individual field structure"""
        if not isinstance(field, dict):
            raise serializers.ValidationError(f"Section {section_num}, Line {line_num}, Field {field_num} must be an object")
        
        # Required field properties
        required_fields = ['label', 'field_type']
        for req_field in required_fields:
            if req_field not in field:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Field {field_num} must have '{req_field}' property"
                )
        
        # Validate field type
        valid_types = [choice[0] for choice in FIELD_TYPE_CHOICES]
        if field['field_type'] not in valid_types:
            raise serializers.ValidationError(
                f"Section {section_num}, Line {line_num}, Field {field_num} has invalid field_type. Must be one of: {valid_types}"
            )
        
        # Validate label
        if len(field['label'].strip()) < 1:
            raise serializers.ValidationError(
                f"Section {section_num}, Line {line_num}, Field {field_num} label cannot be empty"
            )
        
        # Validate width percentage
        width = field.get('width_percentage', 25)
        if not isinstance(width, int) or not 1 <= width <= 100:
            raise serializers.ValidationError(
                f"Section {section_num}, Line {line_num}, Field {field_num} width_percentage must be between 1 and 100"
            )
        
        # Validate custom component if field_type is custom
        if field['field_type'] == 'custom':
            if 'custom_component' not in field:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Field {field_num} of type 'custom' must specify 'custom_component'"
                )
            valid_components = [choice[0] for choice in CUSTOM_COMPONENT_CHOICES]
            if field['custom_component'] not in valid_components:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Field {field_num} has invalid custom_component. Must be one of: {valid_components}"
                )
        
        # Validate choice fields have options
        if field['field_type'] in ['select', 'multiselect', 'radio']:
            field_options = field.get('field_options', {})
            if not field_options.get('choices'):
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Field {field_num} of type '{field['field_type']}' must have 'choices' in field_options"
                )
            if not isinstance(field_options['choices'], list) or len(field_options['choices']) < 2:
                raise serializers.ValidationError(
                    f"Section {section_num}, Line {line_num}, Field {field_num} must have at least 2 choices"
                )

    def create(self, validated_data):
        sections_data = validated_data.pop('sections', [])
        user = self.context['request'].user
        
        # Create the template
        template = Template.objects.create(
            created_by=user,
            updated_by=user,
            **validated_data
        )
        
        # Create sections, lines, and fields if provided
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
                fields_data = line_data.pop('fields', [])
                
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
                
                # Create fields for this line
                for field_data in fields_data:
                    # Set default values for field
                    field_data.setdefault('order', 0)
                    field_data.setdefault('is_active', True)
                    field_data.setdefault('is_required', False)
                    field_data.setdefault('field_options', {})
                    field_data.setdefault('width_percentage', 25)
                    
                    TemplateSectionField.objects.create(
                        line=line,
                        created_by=user,
                        updated_by=user,
                        **field_data
                    )
        
        return template


class TemplateUsageSerializer(serializers.ModelSerializer):
    """Serializer for template usage tracking"""
    template_name = serializers.CharField(source='template.name', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = TemplateUsage
        fields = ['uuid', 'template_name', 'user_name', 'used_at', 'session_id']
        read_only_fields = ['uuid', 'used_at']


class TemplateRatingSerializer(serializers.ModelSerializer):
    """Serializer for template ratings"""
    template_name = serializers.CharField(source='template.name', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = TemplateRating
        fields = ['uuid', 'template_name', 'user_name', 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def validate_rating(self, value):
        """Validate rating is between 1 and 5"""
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value


class TemplateRatingCreateSerializer(TemplateRatingSerializer):
    """Serializer for creating/updating template ratings"""
    template_uuid = serializers.UUIDField(write_only=True)
    
    class Meta(TemplateRatingSerializer.Meta):
        fields = TemplateRatingSerializer.Meta.fields + ['template_uuid']

    def validate_template_uuid(self, value):
        """Validate template exists"""
        try:
            Template.objects.get(uuid=value, is_active=True, is_deleted=False)
            return value
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")

    def create(self, validated_data):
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
        """Check if template is already in user's library"""
        template_uuid = attrs['template_uuid']
        user = self.context['request'].user
        
        if TemplateLibrary.objects.filter(
            user=user,
            template__uuid=template_uuid
        ).exists():
            raise serializers.ValidationError("Template is already in your library")
        
        return attrs

    def create(self, validated_data):
        template_uuid = validated_data.pop('template_uuid')
        template = Template.objects.get(uuid=template_uuid)
        user = self.context['request'].user
        
        library_entry = TemplateLibrary.objects.create(
            user=user,
            template=template,
            **validated_data
        )
        return library_entry


class TemplateSubmissionSerializer(serializers.ModelSerializer):
    """Serializer for template submissions"""
    template_name = serializers.CharField(source='template.name', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = TemplateSubmission
        fields = [
            'uuid', 'template_name', 'user_name', 'submission_data',
            'patient_id', 'session_id', 'is_completed', 'completed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']


class TemplateSubmissionCreateSerializer(TemplateSubmissionSerializer):
    """Serializer for creating template submissions"""
    template_uuid = serializers.UUIDField(write_only=True)
    
    class Meta(TemplateSubmissionSerializer.Meta):
        fields = TemplateSubmissionSerializer.Meta.fields + ['template_uuid']

    def validate_template_uuid(self, value):
        """Validate template exists and is accessible"""
        try:
            template = Template.objects.get(uuid=value, is_active=True, is_deleted=False)
            user = self.context['request'].user
            
            # Check access permissions
            if not template.is_global and template.created_by != user:
                if not template.is_shared:
                    raise serializers.ValidationError("You don't have access to this template")
            
            return value
        except Template.DoesNotExist:
            raise serializers.ValidationError("Template not found")

    def create(self, validated_data):
        template_uuid = validated_data.pop('template_uuid')
        template = Template.objects.get(uuid=template_uuid)
        user = self.context['request'].user
        
        submission = TemplateSubmission.objects.create(
            template=template,
            user=user,
            **validated_data
        )
        
        # Create usage record
        TemplateUsage.objects.create(
            template=template,
            user=user,
            session_id=submission.session_id
        )
        
        return submission
