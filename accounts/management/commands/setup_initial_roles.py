from django.core.management.base import BaseCommand
from accounts.models import UserRoles, UserPermission


class Command(BaseCommand):
    help = 'Setup initial roles and permissions for the dental practice management system'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Setting up initial roles and permissions...')
        )

        # Create basic permissions that can be assigned manually
        permissions_data = [
            {
                'name': 'Can manage users',
                'description': 'Permission to create, update, and manage user accounts'
            },
            {
                'name': 'Can view all users',
                'description': 'Permission to view all user information'
            },
            {
                'name': 'Can delete users',
                'description': 'Permission to delete user accounts'
            },
            {
                'name': 'Can access admin panel',
                'description': 'Permission to access administrative functions'
            },
            {
                'name': 'Can manage organizations',
                'description': 'Permission to create and manage organizations'
            },
            {
                'name': 'Can invite users to organization',
                'description': 'Permission to invite new users to join organization'
            },
            {
                'name': 'Can manage organization members',
                'description': 'Permission to manage organization membership'
            },
            {
                'name': 'Can view organization reports',
                'description': 'Permission to view organizational reports and analytics'
            },
            {
                'name': 'Can manage patient records',
                'description': 'Permission to create and manage patient records'
            },
            {
                'name': 'Can view patient records',
                'description': 'Permission to view patient information'
            },
            {
                'name': 'Can manage appointments',
                'description': 'Permission to schedule and manage appointments'
            },
            {
                'name': 'Can manage treatments',
                'description': 'Permission to create and manage treatment plans'
            },
            {
                'name': 'Can manage billing',
                'description': 'Permission to handle billing and payments'
            },
            {
                'name': 'Can manage inventory',
                'description': 'Permission to manage practice inventory'
            },
            {
                'name': 'Can export data',
                'description': 'Permission to export system data'
            },
            {
                'name': 'Can view security logs',
                'description': 'Permission to view security and audit logs'
            },
        ]

        # Create permissions
        created_permissions = 0
        for perm_data in permissions_data:
            permission, created = UserPermission.objects.get_or_create(
                name=perm_data['name'],
                defaults={
                    'description': perm_data['description']
                }
            )
            if created:
                created_permissions += 1
                self.stdout.write(f"Created permission: {permission.name}")

        self.stdout.write(
            self.style.SUCCESS(f'Created {created_permissions} permissions')
        )

        # Define roles
        roles_data = [
            {
                'name': UserRoles.SUPERADMIN,
                'display_name': 'Super Administrator',
                'description': 'Full system access with all permissions. Can manage users, settings, and system configuration.',
            },
            {
                'name': UserRoles.PRACTICE_MANAGER,
                'display_name': 'Practice Manager',
                'description': 'Default role for new registrations. Can create organizations and manage practice operations.',
            },
            {
                'name': UserRoles.DENTIST,
                'display_name': 'Dentist',
                'description': 'Dental professional with access to patient records, treatment planning, and clinical features.',
            }
        ]

        # Create roles
        created_roles = 0
        for role_data in roles_data:
            role, created = UserRoles.objects.get_or_create(
                name=role_data['name'],
                defaults={
                    'display_name': role_data['display_name'],
                    'description': role_data['description'],
                    'is_active': True
                }
            )
            if created:
                created_roles += 1
                self.stdout.write(f"Created role: {role.display_name}")
            else:
                # Update existing role if needed
                role.display_name = role_data['display_name']
                role.description = role_data['description']
                role.is_active = True
                role.save()
                self.stdout.write(f"Updated role: {role.display_name}")

        self.stdout.write(
            self.style.SUCCESS(f'Created/Updated {len(roles_data)} roles')
        )

        # Success message
        self.stdout.write(
            self.style.SUCCESS(
                '\n✅ Successfully set up initial roles and permissions!\n'
                '\nRoles created:'
                '\n- Super Administrator: Full system access'
                '\n- Practice Manager: Default role for new registrations'
                '\n- Dentist: Clinical and patient care access'
                '\n\nPermissions are now available for manual assignment via policies.'
                '\nUsers will register as Practice Managers by default.'
            )
        ) 