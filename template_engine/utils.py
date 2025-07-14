from django.db.models import Q, Avg, Count
from django.utils import timezone
from accounts.models import UserRoles
from .models import (
    Template, TemplateSection, TemplateSectionField,
    TemplateUsage, TemplateRating, TemplateLibrary, TemplateSubmission
)


class TemplateAccessUtils:
    """Utility class for template access control and permissions"""
    
    @staticmethod
    def can_access_template(user, template):
        """
        Check if user can access (view) a template
        
        Args:
            user: User instance
            template: Template instance
            
        Returns:
            bool: True if user can access template
        """
        # Superadmin can access any template
        if user.role.name == UserRoles.SUPERADMIN:
            return True
        
        # Check if template is global, shared, or owned by user
        return (
            template.is_global or 
            template.is_shared or 
            template.created_by == user
        )
    
    @staticmethod
    def can_modify_template(user, template):
        """
        Check if user can modify (edit/delete) a template
        
        Args:
            user: User instance
            template: Template instance
            
        Returns:
            bool: True if user can modify template
        """
        # Superadmin can modify any template
        if user.role.name == UserRoles.SUPERADMIN:
            return True
        
        # Users can only modify their own templates
        return template.created_by == user
    
    @staticmethod
    def get_accessible_templates(user, include_deleted=False):
        """
        Get templates that user can access
        
        Args:
            user: User instance
            include_deleted: bool, whether to include soft-deleted templates
            
        Returns:
            QuerySet: Templates accessible to user
        """
        queryset = Template.objects.filter(is_active=True)
        
        if not include_deleted:
            queryset = queryset.filter(is_deleted=False)
        
        if user.role.name == UserRoles.SUPERADMIN:
            return queryset
        
        # Filter for non-superadmin users
        return queryset.filter(
            Q(is_global=True) |
            Q(is_shared=True) |
            Q(created_by=user)
        )


class TemplateAnalyticsUtils:
    """Utility class for template analytics and statistics"""
    
    @staticmethod
    def update_template_rating(template):
        """
        Update template's average rating based on all ratings
        
        Args:
            template: Template instance
        """
        avg_rating = template.ratings.aggregate(avg=Avg('rating'))['avg']
        template.average_rating = round(avg_rating, 2) if avg_rating else 0.00
        template.save(update_fields=['average_rating'])
    
    @staticmethod
    def update_template_usage_count(template):
        """
        Update template's usage count based on usage records
        
        Args:
            template: Template instance
        """
        usage_count = template.usages.count()
        template.usage_count = usage_count
        template.save(update_fields=['usage_count'])
    
    @staticmethod
    def get_template_statistics(template):
        """
        Get comprehensive statistics for a template
        
        Args:
            template: Template instance
            
        Returns:
            dict: Template statistics
        """
        return {
            'usage_count': template.usage_count,
            'average_rating': float(template.average_rating),
            'rating_count': template.ratings.count(),
            'section_count': template.sections.filter(is_active=True).count(),
            'field_count': TemplateSectionField.objects.filter(
                section__template=template,
                section__is_active=True,
                is_active=True
            ).count(),
            'submission_count': template.submissions.count(),
            'completed_submission_count': template.submissions.filter(is_completed=True).count(),
            'library_count': template.library_entries.count(),
        }
    
    @staticmethod
    def get_user_template_statistics(user):
        """
        Get template-related statistics for a user
        
        Args:
            user: User instance
            
        Returns:
            dict: User template statistics
        """
        return {
            'templates_created': Template.objects.filter(
                created_by=user, 
                is_active=True, 
                is_deleted=False
            ).count(),
            'library_size': TemplateLibrary.objects.filter(user=user).count(),
            'favorite_templates': TemplateLibrary.objects.filter(
                user=user, 
                is_favorite=True
            ).count(),
            'submissions_made': TemplateSubmission.objects.filter(user=user).count(),
            'completed_submissions': TemplateSubmission.objects.filter(
                user=user, 
                is_completed=True
            ).count(),
            'ratings_given': TemplateRating.objects.filter(user=user).count(),
            'average_rating_given': TemplateRating.objects.filter(user=user).aggregate(
                avg=Avg('rating')
            )['avg'] or 0,
        }
    
    @staticmethod
    def get_popular_templates(limit=10, user=None):
        """
        Get popular templates ordered by usage and rating
        
        Args:
            limit: int, number of templates to return
            user: User instance for access filtering
            
        Returns:
            QuerySet: Popular templates
        """
        queryset = Template.objects.filter(is_active=True, is_deleted=False)
        
        if user:
            queryset = TemplateAccessUtils.get_accessible_templates(user)
        
        return queryset.order_by(
            '-usage_count', 
            '-average_rating', 
            '-created_at'
        )[:limit]


class TemplateValidationUtils:
    """Utility class for template validation and business rules"""
    
    @staticmethod
    def validate_template_structure(template):
        """
        Validate that template has proper structure (sections and fields)
        
        Args:
            template: Template instance
            
        Returns:
            dict: Validation result with status and messages
        """
        issues = []
        
        # Check if template has sections
        section_count = template.sections.filter(is_active=True).count()
        if section_count == 0:
            issues.append("Template must have at least one active section")
        
        # Check each section has fields
        sections_without_fields = []
        for section in template.sections.filter(is_active=True):
            field_count = section.fields.filter(is_active=True).count()
            if field_count == 0:
                sections_without_fields.append(section.name)
        
        if sections_without_fields:
            issues.append(
                f"Sections without fields: {', '.join(sections_without_fields)}"
            )
        
        # Check for duplicate field labels within sections
        for section in template.sections.filter(is_active=True):
            fields = section.fields.filter(is_active=True)
            labels = [field.label.lower().strip() for field in fields]
            duplicates = [label for label in set(labels) if labels.count(label) > 1]
            if duplicates:
                issues.append(
                    f"Duplicate field labels in section '{section.name}': {', '.join(duplicates)}"
                )
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues
        }
    
    @staticmethod
    def validate_field_options(field):
        """
        Validate field options based on field type
        
        Args:
            field: TemplateSectionField instance
            
        Returns:
            dict: Validation result
        """
        issues = []
        field_type = field.field_type
        options = field.field_options or {}
        
        # Validate select and multiselect options
        if field_type in ['select', 'multiselect', 'radio']:
            if not options.get('choices'):
                issues.append(f"Field '{field.label}' of type '{field_type}' must have choices")
            elif not isinstance(options['choices'], list):
                issues.append(f"Field '{field.label}' choices must be a list")
            elif len(options['choices']) < 2:
                issues.append(f"Field '{field.label}' must have at least 2 choices")
        
        # Validate custom components
        if field_type == 'custom' and not field.custom_component:
            issues.append(f"Field '{field.label}' of type 'custom' must specify a custom component")
        
        # Validate number field options
        if field_type == 'number':
            if 'min' in options and 'max' in options:
                try:
                    if float(options['min']) >= float(options['max']):
                        issues.append(f"Field '{field.label}' min value must be less than max value")
                except (ValueError, TypeError):
                    issues.append(f"Field '{field.label}' min/max values must be numbers")
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues
        }


class TemplateUsageTracker:
    """Utility class for tracking template usage"""
    
    @staticmethod
    def track_template_usage(template, user, session_id=None):
        """
        Track template usage
        
        Args:
            template: Template instance
            user: User instance
            session_id: Optional session identifier
            
        Returns:
            TemplateUsage: Created usage record
        """
        usage = TemplateUsage.objects.create(
            template=template,
            user=user,
            session_id=session_id
        )
        
        # Update template usage count
        TemplateAnalyticsUtils.update_template_usage_count(template)
        
        return usage
    
    @staticmethod
    def get_user_usage_history(user, template=None, limit=50):
        """
        Get user's template usage history
        
        Args:
            user: User instance
            template: Optional template to filter by
            limit: Number of records to return
            
        Returns:
            QuerySet: Usage records
        """
        queryset = TemplateUsage.objects.filter(user=user)
        
        if template:
            queryset = queryset.filter(template=template)
        
        return queryset.select_related('template').order_by('-used_at')[:limit]
    
    @staticmethod
    def get_template_usage_analytics(template, days=30):
        """
        Get usage analytics for a template over specified days
        
        Args:
            template: Template instance
            days: Number of days to analyze
            
        Returns:
            dict: Usage analytics
        """
        from datetime import timedelta
        
        start_date = timezone.now() - timedelta(days=days)
        
        recent_usages = template.usages.filter(used_at__gte=start_date)
        
        return {
            'total_usage': template.usages.count(),
            'recent_usage': recent_usages.count(),
            'unique_users': recent_usages.values('user').distinct().count(),
            'usage_by_day': list(
                recent_usages.extra(
                    select={'day': 'date(used_at)'}
                ).values('day').annotate(
                    count=Count('id')
                ).order_by('day')
            )
        }


class TemplateSearchUtils:
    """Utility class for template search and filtering"""
    
    @staticmethod
    def search_templates(query, user=None, filters=None):
        """
        Search templates with filters
        
        Args:
            query: Search query string
            user: User instance for access filtering
            filters: Dict of additional filters
            
        Returns:
            QuerySet: Filtered templates
        """
        queryset = Template.objects.filter(is_active=True, is_deleted=False)
        
        # Apply access control
        if user:
            queryset = TemplateAccessUtils.get_accessible_templates(user)
        
        # Apply search query
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(category__icontains=query)
            )
        
        # Apply filters
        if filters:
            if filters.get('category'):
                queryset = queryset.filter(category__icontains=filters['category'])
            
            if filters.get('tags'):
                for tag in filters['tags']:
                    queryset = queryset.filter(tags__icontains=tag)
            
            if filters.get('is_global') is not None:
                queryset = queryset.filter(is_global=filters['is_global'])
            
            if filters.get('created_by'):
                queryset = queryset.filter(created_by=filters['created_by'])
            
            if filters.get('min_rating'):
                queryset = queryset.filter(average_rating__gte=filters['min_rating'])
            
            if filters.get('min_usage'):
                queryset = queryset.filter(usage_count__gte=filters['min_usage'])
        
        return queryset
    
    @staticmethod
    def get_template_suggestions(user, limit=5):
        """
        Get template suggestions for user based on their activity
        
        Args:
            user: User instance
            limit: Number of suggestions to return
            
        Returns:
            QuerySet: Suggested templates
        """
        # Get templates not in user's library
        library_template_ids = TemplateLibrary.objects.filter(
            user=user
        ).values_list('template_id', flat=True)
        
        queryset = TemplateAccessUtils.get_accessible_templates(user).exclude(
            id__in=library_template_ids
        ).exclude(
            created_by=user
        )
        
        # Order by popularity and rating
        return queryset.order_by(
            '-usage_count',
            '-average_rating',
            '-created_at'
        )[:limit]
