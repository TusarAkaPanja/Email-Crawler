from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, Avg
from django.db import transaction
from utils.api_response import APIResponseBuilder
from authentication.permissions import HasRoles
from accounts.models import UserRoles
from .models import (
    Template, TemplateSection, TemplateLine, TemplateActionItem,
    TemplateUsage, TemplateRating, TemplateLibrary, TemplateSubmission
)
from .serializers import (
    TemplateSerializer, TemplateListSerializer, TemplateCreateSerializer,
    TemplateSectionSerializer, TemplateLineSerializer,
    TemplateActionItemSerializer,
    TemplateUsageSerializer, TemplateRatingSerializer, TemplateRatingCreateSerializer,
    TemplateLibrarySerializer, TemplateLibraryCreateSerializer,
    TemplateSubmissionSerializer, TemplateSubmissionCreateSerializer
)
from datetime import timedelta, datetime


class TemplateListView(APIView):
    """
    List templates with filtering and role-based access
    - All authenticated users can view global and shared templates
    - Users can view their own templates
    - Ordered by popularity (usage count and rating)
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get(self, request):
        try:
            user = request.user
            queryset = Template.objects.filter(is_active=True, is_deleted=False)

            # Role-based filtering
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can see all templates
                pass
            else:
                # Other roles see global templates, shared templates, and those in their library
                library_template_ids = TemplateLibrary.objects.filter(user=user).values_list('template_id', flat=True)
                
                queryset = queryset.filter(
                    Q(is_global=True) |
                    Q(is_shared=True) |
                    Q(created_by=user) |
                    Q(id__in=library_template_ids)
                )

            # Filter by category if provided
            category = request.query_params.get('category')
            if category:
                queryset = queryset.filter(category__icontains=category)

            # Filter by tags if provided
            tags = request.query_params.get('tags')
            if tags:
                tag_list = [tag.strip() for tag in tags.split(',')]
                for tag in tag_list:
                    queryset = queryset.filter(tags__icontains=tag)

            # Search by name if provided
            search = request.query_params.get('search')
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(description__icontains=search)
                )

            # Filter by scope
            scope = request.query_params.get('scope', 'all')  # all, global, shared, personal, library
            if scope == 'global':
                queryset = queryset.filter(is_global=True)
            elif scope == 'shared':
                queryset = queryset.filter(is_shared=True)
            elif scope == 'personal':
                queryset = queryset.filter(created_by=user)
            elif scope == 'library':
                library_template_ids = TemplateLibrary.objects.filter(user=user).values_list('template_id', flat=True)
                queryset = queryset.filter(id__in=library_template_ids)
            
            # Filter by favorite status
            is_favorite = request.query_params.get('is_favorite', 'false').lower() == 'true'
            if is_favorite:
                favorite_template_ids = TemplateLibrary.objects.filter(
                    user=user, 
                    is_favorite=True
                ).values_list('template_id', flat=True)
                queryset = queryset.filter(id__in=favorite_template_ids)

            # Ordering
            order_by = request.query_params.get('order_by', 'popularity')
            if order_by == 'popularity':
                queryset = queryset.order_by('-usage_count', '-average_rating', '-created_at')
            elif order_by == 'rating':
                queryset = queryset.order_by('-average_rating', '-usage_count', '-created_at')
            elif order_by == 'recent':
                queryset = queryset.order_by('-created_at')
            elif order_by == 'name':
                queryset = queryset.order_by('name')

            # Optimize queries
            queryset = queryset.select_related('created_by')
            
            # Get total count before pagination for accurate pagination info
            total_count = queryset.count()
            
            # Pagination
            page_size = min(int(request.query_params.get('page_size', 20)), 100)
            page = int(request.query_params.get('page', 1))
            start = (page - 1) * page_size
            end = start + page_size

            # Apply pagination
            paginated_queryset = queryset[start:end]
            
            # Now fetch the paginated templates with all prefetched relations
            template_ids = [t.id for t in paginated_queryset]
            if template_ids:
                templates = Template.objects.filter(
                    id__in=template_ids
                ).select_related('created_by').prefetch_related(
                    'sections__lines__action_items', 'ratings'
                ).order_by(
                    # Preserve the original ordering
                    '-usage_count', '-average_rating', '-created_at'
                )
            else:
                templates = []

            serializer = TemplateListSerializer(templates, many=True, context={'request': request})

            return APIResponseBuilder.success(
                message="Templates fetched successfully",
                data={
                    'templates': serializer.data,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total_count': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size,
                        'has_next': end < total_count,
                        'has_previous': page > 1
                    }
                }
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TemplateCreateView(APIView):
    """
    Create a new template
    - All authenticated users can create templates
    - Only superadmins can create global templates
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    @transaction.atomic
    def post(self, request):
        try:
            serializer = TemplateCreateSerializer(data=request.data, context={'request': request})
            
            if serializer.is_valid():
                template = serializer.save()
                
                # Return full template details
                response_serializer = TemplateSerializer(template, context={'request': request})
                
                return APIResponseBuilder.success(
                    message="Template created successfully",
                    data={'template': response_serializer.data},
                    status_code=status.HTTP_201_CREATED
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            # roll back all transactions
            transaction.rollback()
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TemplateDetailView(APIView):
    """
    Retrieve, update, or delete a template
    - Users can view accessible templates (global, shared, or own)
    - Users can only update/delete their own templates (+ superadmin can do all)
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get_template(self, uuid, user):
        """Get template with access control"""
        try:
            template = Template.objects.get(uuid=uuid, is_active=True, is_deleted=False)
            
            # Check access permissions
            if user.role.name == UserRoles.SUPERADMIN:
                return template
            
            # Check if template is global, shared, created by user, or in user's library
            if (template.is_global or 
                template.is_shared or 
                template.created_by == user or
                TemplateLibrary.objects.filter(user=user, template=template).exists()):
                return template
                
            return None
        except Template.DoesNotExist:
            return None

    def can_modify_template(self, template, user):
        """Check if user can modify template"""
        if user.role.name == UserRoles.SUPERADMIN:
            return True
        return template.created_by == user or TemplateLibrary.objects.filter(user=user, template=template).exists()

    def get(self, request, uuid):
        try:
            template = self.get_template(uuid, request.user)
            if not template:
                return APIResponseBuilder.error(
                    message="Template not found or access denied",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Get with sections, lines and action items in a single query
            template = Template.objects.filter(uuid=uuid).prefetch_related(
                'sections__lines__action_items'
            ).first()
            
            # The TemplateSerializer will handle proper sorting by order
            serializer = TemplateSerializer(template, context={'request': request})
            
            return APIResponseBuilder.success(
                message="Template fetched successfully",
                data={'template': serializer.data}
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def put(self, request, uuid):
        try:
            template = self.get_template(uuid, request.user)
            if not template:
                return APIResponseBuilder.error(
                    message="Template not found or access denied",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            if not self.can_modify_template(template, request.user):
                return APIResponseBuilder.error(
                    message="You don't have permission to modify this template",
                    status_code=status.HTTP_403_FORBIDDEN
                )

            # Use the same serializer as create for consistency
            # Use partial=True to allow partial updates
            serializer = TemplateCreateSerializer(
                template, 
                data=request.data, 
                partial=True,  # Allow partial updates
                context={'request': request}
            )
            
            if serializer.is_valid():
                template.updated_by = request.user
                updated_template = serializer.save()
                
                # Fetch the updated template with all its relations
                updated_template = Template.objects.filter(uuid=updated_template.uuid).prefetch_related(
                    'sections__lines__action_items'
                ).first()
                
                response_serializer = TemplateSerializer(updated_template, context={'request': request})
                
                return APIResponseBuilder.success(
                    message="Template updated successfully",
                    data={'template': response_serializer.data}
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def delete(self, request, uuid):
        try:
            template = self.get_template(uuid, request.user)
            if not template:
                return APIResponseBuilder.error(
                    message="Template not found or access denied",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            if not self.can_modify_template(template, request.user):
                return APIResponseBuilder.error(
                    message="You don't have permission to delete this template",
                    status_code=status.HTTP_403_FORBIDDEN
                )

            # Soft delete
            template.is_deleted = True
            template.updated_by = request.user
            template.save()
            
            return APIResponseBuilder.success(
                message="Template deleted successfully"
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )



class TemplateRatingView(APIView):
    """
    Rate a template or update existing rating
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    @transaction.atomic
    def post(self, request):
        try:
            serializer = TemplateRatingCreateSerializer(data=request.data, context={'request': request})
            
            if serializer.is_valid():
                rating = serializer.save()
                
                response_serializer = TemplateRatingSerializer(rating, context={'request': request})
                
                return APIResponseBuilder.success(
                    message="Template rated successfully",
                    data={'rating': response_serializer.data},
                    status_code=status.HTTP_201_CREATED
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    # REMOVE RATING BY ID
    def delete(self, request):
        """Remove a rating for a template"""
        try:
            rating = TemplateRating.objects.get(uuid=request.data.get('rating_uuid'), template__uuid=request.data.get('template_uuid'), user=request.user)
            rating.delete()
            return APIResponseBuilder.success(message="Template rating removed successfully")
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TemplateRatingByIdView(APIView):
    """
    Get all ratings for a template
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']
    
    def get(self, request, template_uuid):
        """Get all ratings for a template"""
        try:
            template = Template.objects.get(uuid=template_uuid, is_active=True, is_deleted=False)

            # check if template is in user's library or is global
            if not TemplateLibrary.objects.filter(user=request.user, template=template).exists() and template.is_global == False:
                return APIResponseBuilder.error(
                    message="You don't have permission to view this template's ratings",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            ratings = TemplateRating.objects.filter(template=template)
            serializer = TemplateRatingSerializer(ratings, many=True, context={'request': request})
            return APIResponseBuilder.success(message="Template ratings fetched successfully", data={'ratings': serializer.data})
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TemplateLibraryView(APIView):
    """
    Add or update a template in the user's library
    This endpoint will add a template to the library if it doesn't exist,
    or update its properties if it already exists.
    Notes:
        - if template is not in user's library, then it will be added to the library or updated if it already exists.
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']
    
    def post(self, request):
        """Add a template to the user's library from global templates"""
        try:
            serializer = TemplateLibraryCreateSerializer(data=request.data, context={'request': request})
            
            if serializer.is_valid():
                library_entry = serializer.save()

                response_serializer = TemplateLibrarySerializer(library_entry, context={'request': request})
                
                return APIResponseBuilder.success(
                    message="Template added to library successfully",
                    data={'library': response_serializer.data},
                    status_code=status.HTTP_201_CREATED
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
class TemplateLibraryRemoveView(APIView):
    """
    Remove a template from the user's library
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def delete(self, request, template_uuid):
        """Remove a template from the user's library"""
        try:
            template = Template.objects.get(uuid=template_uuid, is_active=True, is_deleted=False)
            library_entry = TemplateLibrary.objects.get(user=request.user, template=template)
            library_entry.delete()
            return APIResponseBuilder.success(message="Template removed from library successfully")
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TemplateStatsView(APIView):
    """
    Get template statistics for analytics
    if user role is superadmin, then return global stats
    else return stats for users library stats only
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get(self, request):
        try:
            user = request.user
            
            if user.role.name == UserRoles.SUPERADMIN:
                templates = Template.objects.filter(is_active=True, is_deleted=False)
                global_stats = {
                    'total_templates': templates.count(),
                    'total_global_templates': templates.filter(is_global=True).count(),
                    'total_submissions': TemplateSubmission.objects.count(),
                    'total_ratings': TemplateRating.objects.count(),
                    'average_template_rating': TemplateRating.objects.aggregate(avg=Avg('rating'))['avg'] or 0,
                    'total_usage_count': TemplateUsage.objects.count(),
                    'total_library_size': TemplateLibrary.objects.count(),
                    'creation_increase_rate': templates.filter(created_at__gte=timezone.now() - timedelta(days=30)).count(),
                    'total_templates_created_in_last_30_days': templates.filter(created_at__gte=timezone.now() - timedelta(days=30)).count(),
                }
                return APIResponseBuilder.success(message="Global stats fetched successfully", data={'global_stats': global_stats})
            else:
                # templates created by the user or is in their library
                templates = Template.objects.filter(is_active=True, is_deleted=False, created_by=user)
                library_templates = TemplateLibrary.objects.filter(user=user)
                user_stats = {
                    'total_templates': templates.count(),
                    'total_library_size': library_templates.count(),
                    'total_submissions': TemplateSubmission.objects.filter(user=user).count(),
                    'total_ratings_submitted': TemplateRating.objects.filter(user=user).count(),
                    'average_template_rating': TemplateRating.objects.filter(user=user).aggregate(avg=Avg('rating'))['avg'] or 0,
                    'total_usage_count': TemplateUsage.objects.filter(user=user).count(),
                    'creation_increase_rate': templates.filter(created_at__gte=timezone.now() - timedelta(days=30)).count(),
                    'total_templates_created_in_last_30_days': templates.filter(created_at__gte=timezone.now() - timedelta(days=30)).count()
                }
                return APIResponseBuilder.success(message="User stats fetched successfully", data={'user_stats': user_stats})
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TemplateLibraryShareView(APIView):
    """
    Share a template in global library
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'dentist']

    def post(self, request, template_uuid):
        """Share a template in global library"""
        try:
            try:
                template = Template.objects.get(uuid=template_uuid, is_active=True, is_deleted=False)
            except Template.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Template not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if template.created_by != request.user:
                return APIResponseBuilder.error(
                    message="You don't have permission to share this template",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            if template.is_global:
                return APIResponseBuilder.error(
                    message="Template is already global",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # share the template in global library
            library_entry = TemplateLibrary.objects.get(user=request.user, template=template)
            library_entry.is_shared = True
            library_entry.save()

            # update the template as shared and global
            template.is_shared = True
            template.is_global = True
            template.save()

            return APIResponseBuilder.success(message="Template shared successfully")
        except Exception as e:
            # roll back all transactions
            transaction.rollback()
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TemplateToggleFavoriteView(APIView):
    """
    Toggle favorite status of a template in user's library
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    @transaction.atomic
    def post(self, request, template_uuid):
        """Toggle favorite status of a template in user's library"""
        try:
            # Get the template
            template = get_object_or_404(
                Template,
                uuid=template_uuid,
                is_active=True,
                is_deleted=False
            )
            
            # Check if template exists in user's library
            library_entry, created = TemplateLibrary.objects.get_or_create(
                user=request.user,
                template=template,
                defaults={'is_favorite': True}  # If newly created, set as favorite
            )
            
            if not created:
                # Toggle favorite status
                library_entry.is_favorite = not library_entry.is_favorite
                library_entry.save()
            
            # Prepare response message
            message = f"Template {'added to' if created else 'removed from' if not library_entry.is_favorite else 'marked as'} favorites"
            
            # Return the updated library entry
            serializer = TemplateLibrarySerializer(library_entry, context={'request': request})
            
            return APIResponseBuilder.success(
                message=message,
                data={'library_entry': serializer.data}
            )
            
        except Template.DoesNotExist:
            return APIResponseBuilder.error(
                message="Template not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TemplateSubmissionView(APIView):
    """
    Create, update, and delete template submissions
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']
    
    @transaction.atomic
    def post(self, request):
        """Create a new template submission"""
        try:
            serializer = TemplateSubmissionCreateSerializer(
                data=request.data, 
                context={'request': request}
            )
            
            if serializer.is_valid():
                submission = serializer.create(serializer.validated_data)
                
                # Return the created submission
                response_serializer = TemplateSubmissionSerializer(
                    submission, 
                    context={'request': request}
                )
                
                return APIResponseBuilder.success(
                    message="Template submission created successfully",
                    data={'submission': response_serializer.data},
                    status_code=status.HTTP_201_CREATED
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        except Exception as e:
            # Roll back transaction on error
            transaction.rollback()
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @transaction.atomic
    def put(self, request, submission_uuid):
        """Update an existing template submission"""
        try:
            # Get the submission and verify ownership
            submission = get_object_or_404(
                TemplateSubmission,
                uuid=submission_uuid,
                user=request.user
            )
            
            # Add template_uuid to request data if not provided
            data = request.data.copy()
            if 'template_uuid' not in data:
                data['template_uuid'] = str(submission.template.uuid)
            
            # Initialize serializer with existing instance
            serializer = TemplateSubmissionCreateSerializer(
                data=data,
                context={'request': request}
            )
            
            if serializer.is_valid():
                # Update the submission
                updated_submission = serializer.update(submission, serializer.validated_data)
                
                # Return the updated submission
                response_serializer = TemplateSubmissionSerializer(
                    updated_submission, 
                    context={'request': request}
                )
                
                return APIResponseBuilder.success(
                    message="Template submission updated successfully",
                    data={'submission': response_serializer.data}
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        except TemplateSubmission.DoesNotExist:
            return APIResponseBuilder.error(
                message="Submission not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            # Roll back transaction on error
            transaction.rollback()
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @transaction.atomic
    def delete(self, request, submission_uuid):
        """Soft delete a template submission"""
        try:
            # Get the submission and verify ownership
            submission = get_object_or_404(
                TemplateSubmission,
                uuid=submission_uuid,
                user=request.user,
                is_active=True,
                is_deleted=False
            )
            
            # Soft delete the submission
            submission.is_active = False
            submission.is_deleted = True
            submission.save()
            
            return APIResponseBuilder.success(
                message="Template submission deleted successfully"
            )
            
        except TemplateSubmission.DoesNotExist:
            return APIResponseBuilder.error(
                message="Submission not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            # Roll back transaction on error
            transaction.rollback()
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    def get(self, request, submission_uuid=None):
        """
        Get template submissions:
        - If submission_uuid is provided, get specific submission
        - Otherwise get all user's submissions with optional filters
        - Params:
            - template_uuid: uuid of the template to filter submissions by
            - is_completed: bool (default: None)
            - generation_type: enum (auto, manual) (default: None)
            - page: int (default: 1)
            - page_size: int (default: 20)
            - search: str (default: None)
            - sort_by: enum (created_at, updated_at, label, template_name, template_category, template_tags) (default: None)
            - sort_order: enum (asc or desc) (default: None)
        """
        try:
            # If submission_uuid is provided, get specific submission
            if submission_uuid:
                submission = get_object_or_404(
                    TemplateSubmission,
                    uuid=submission_uuid,
                    user=request.user
                )
                
                serializer = TemplateSubmissionSerializer(
                    submission, 
                    context={'request': request}
                )
                
                return APIResponseBuilder.success(
                    message="Template submission fetched successfully",
                    data={'submission': serializer.data}
                )
            
            # Otherwise get all user's submissions
            submissions = TemplateSubmission.objects.filter(
                user=request.user,
                is_active=True,
                is_deleted=False
            ).select_related('template').order_by('-created_at')
            
            # Filter by template if provided
            template_uuid = request.query_params.get('template_uuid')
            if template_uuid:
                submissions = submissions.filter(template__uuid=template_uuid)
                
            # Filter by completion status
            completion_status = request.query_params.get('is_completed')
            if completion_status is not None:
                is_completed = completion_status.lower() == 'true'
                submissions = submissions.filter(is_completed=is_completed)
                
            # Filter by generation type
            generation_type = request.query_params.get('generation_type')
            if generation_type:
                submissions = submissions.filter(generation_type=generation_type)

            # Search by submission name, description, template name, template description, template tags, template category
            search = request.query_params.get('search')
            if search:
                submissions = submissions.filter(
                    Q(submission_data__label__icontains=search) |
                    Q(template__name__icontains=search) |
                    Q(template__tags__icontains=search) |
                    Q(template__category__icontains=search) |
                    Q(template__description__icontains=search)
                )

            # sort by filters
            sort_by = request.query_params.get('sort_by') # created_at, updated_at, label, template_name, template_category, template_tags
            sort_order = request.query_params.get('sort_order') # asc, desc
            if sort_by:
                if sort_by == 'created_at':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}created_at')
                elif sort_by == 'updated_at':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}updated_at')
                elif sort_by == 'label':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}label')
                elif sort_by == 'template_name':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}template__name')
                elif sort_by == 'template_category':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}template__category')
                elif sort_by == 'template_tags':
                    submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}template__tags')
            else:
                submissions = submissions.order_by(f'{"-" if sort_order == "desc" else ""}created_at')
                
            # Apply pagination
            page_size = min(int(request.query_params.get('page_size', 20)), 100)
            page = int(request.query_params.get('page', 1))
            start = (page - 1) * page_size
            end = start + page_size
            
            # Get total count before pagination
            total_count = submissions.count()
            paginated_submissions = submissions[start:end]
            
            serializer = TemplateSubmissionSerializer(
                paginated_submissions, 
                many=True,
                context={'request': request}
            )
            
            return APIResponseBuilder.success(
                message="Template submissions fetched successfully",
                data={
                    'submissions': serializer.data,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total_count': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size,
                        'has_next': end < total_count,
                        'has_previous': page > 1
                    }
                }
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


