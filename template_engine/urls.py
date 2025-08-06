from django.urls import path
from . import views

app_name = 'template_engine'

urlpatterns = [
    # Main Template Workflow
    path('create/', views.TemplateCreateView.as_view(), name='template-create'),
    path('', views.TemplateListView.as_view(), name='template-list'),
    path('<uuid:uuid>/', views.TemplateDetailView.as_view(), name='template-detail'),
    
    # # Template Library & User Actions
    # path('library/', views.TemplateLibraryView.as_view(), name='library-list'),
    # path('library/add/', views.TemplateLibraryView.as_view(), name='library-add'),
    # path('library/remove/<uuid:template_uuid>/', views.TemplateLibraryView.as_view(), name='library-remove'),
    
    # # Template Usage & Analytics
    # path('submissions/', views.TemplateSubmissionView.as_view(), name='submission-list'),
    # path('submissions/create/', views.TemplateSubmissionView.as_view(), name='submission-create'),
    # path('submissions/<uuid:submission_uuid>/', views.TemplateSubmissionView.as_view(), name='submission-detail'),
    # path('rate/', views.TemplateRatingView.as_view(), name='rating-create'),
    # path('stats/', views.TemplateStatsView.as_view(), name='template-stats'),
]
