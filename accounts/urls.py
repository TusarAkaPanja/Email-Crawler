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
    path('organizations/<uuid:uuid>/members/', views.OrganizationMembersView.as_view(), name='organization-members'), # get all members of an organization
    
    # Organization member management
    path('organizations/<uuid:uuid>/invite/', views.InviteUserToOrganizationView.as_view(), name='invite-user'), # invite a user to an organization
    path('organizations/<uuid:uuid>/members/<uuid:member_uuid>/role/', views.UpdateMemberRoleView.as_view(), name='update-member-role'), # update a member's role
    path('organizations/<uuid:uuid>/members/<uuid:member_uuid>/remove/', views.RemoveOrganizationMemberView.as_view(), name='remove-member'), # remove a member from an organization
    path('organizations/<uuid:uuid>/set-primary/', views.SetPrimaryOrganizationView.as_view(), name='set-primary-organization'), # set a member as primary
    
    # Membership management
    path('memberships/<uuid:uuid>/accept/', views.AcceptOrganizationInvitationView.as_view(), name='accept-invitation'), # accept an organization invitation
    
    # Dentist creation
    path('create-dentist/', views.CreateDentistAccountView.as_view(), name='create-dentist'),
] 