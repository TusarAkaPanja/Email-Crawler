from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # User management
    path('users', views.UserListView.as_view(), name='user-list'),
    path('users/<uuid:uuid>', views.UserDetailView.as_view(), name='user-detail'),
    path('profile', views.UserProfileView.as_view(), name='user-profile'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change-password'),
    path('create-user/', views.UserCreateView.as_view(), name='create-user'),
    
    # Organization management
    path('organizations/', views.OrganizationListView.as_view(), name='organization-list'), # list all organizations
    path('organizations/create/', views.OrganizationCreateView.as_view(), name='organization-create'), # create a new organization
    path('organizations/<uuid:uuid>/', views.OrganizationDetailView.as_view(), name='organization-detail'), # get, update or delete an organization
    
    # Organization member management
    path('organizations/members/', views.OrganizationMembersView.as_view(), name='organization-members'), # get all members of an organization (query param: organization_uuid for superadmin)
    path('organizations/members/<uuid:member_uuid>/remove/', views.RemoveOrganizationMemberView.as_view(), name='remove-member'), # remove a member from an organization (query param: organization_uuid)
] 