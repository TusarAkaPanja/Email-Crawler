from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import User, UserRoles


class Command(BaseCommand):
    help = 'Create a superadmin user with predefined credentials'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            default='superadmin@baseel.com',
            help='Email address for the superadmin user'
        )
        parser.add_argument(
            '--password',
            type=str,
            default='Password@123',
            help='Password for the superadmin user'
        )
        parser.add_argument(
            '--first-name',
            type=str,
            default='Super',
            help='First name for the superadmin user'
        )
        parser.add_argument(
            '--last-name',
            type=str,
            default='Admin',
            help='Last name for the superadmin user'
        )
        parser.add_argument(
            '--update-existing',
            action='store_true',
            help='Update existing user if email already exists'
        )

    def handle(self, *args, **options):
        email = options['email']
        password = options['password']
        first_name = options['first_name']
        last_name = options['last_name']
        update_existing = options['update_existing']

        self.stdout.write(
            self.style.SUCCESS(f'Creating superadmin user: {email}')
        )

        try:
            with transaction.atomic():
                # Get or create superadmin role
                superadmin_role, role_created = UserRoles.objects.get_or_create(
                    name=UserRoles.SUPERADMIN,
                    defaults={
                        'display_name': 'Super Administrator',
                        'description': 'Full system access with all permissions. Can manage users, settings, and system configuration.',
                        'is_active': True
                    }
                )

                if role_created:
                    self.stdout.write(
                        self.style.SUCCESS('Created superadmin role')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('Superadmin role already exists')
                    )

                # Check if user already exists
                try:
                    user = User.objects.get(email=email)
                    
                    if update_existing:
                        # Update existing user
                        user.first_name = first_name
                        user.last_name = last_name
                        user.role = superadmin_role
                        user.is_superuser = True
                        user.is_active = True
                        user.is_email_verified = True
                        user.set_password(password)  # This will handle hashing and salting
                        user.save()
                        
                        self.stdout.write(
                            self.style.SUCCESS(f'✅ Updated existing superadmin user: {email}')
                        )
                    else:
                        self.stdout.write(
                            self.style.ERROR(
                                f'❌ User with email {email} already exists. '
                                'Use --update-existing flag to update the existing user.'
                            )
                        )
                        return

                except User.DoesNotExist:
                    # Create new user
                    user = User.objects.create_user(
                        email=email,
                        password=password,  # This will be properly hashed by our custom create_user method
                        first_name=first_name,
                        last_name=last_name,
                        role=superadmin_role
                    )
                    
                    # Set superuser flags
                    user.is_superuser = True
                    user.is_active = True
                    user.is_email_verified = True
                    user.save()

                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Created new superadmin user: {email}')
                    )

                # Display user information
                self.stdout.write('\n' + '='*50)
                self.stdout.write(self.style.SUCCESS('SUPERADMIN USER CREATED/UPDATED'))
                self.stdout.write('='*50)
                self.stdout.write(f'Email: {user.email}')
                self.stdout.write(f'Name: {user.first_name} {user.last_name}')
                self.stdout.write(f'Role: {user.role.display_name}')
                self.stdout.write(f'Is Superuser: {user.is_superuser}')
                self.stdout.write(f'Is Active: {user.is_active}')
                self.stdout.write(f'Email Verified: {user.is_email_verified}')
                self.stdout.write(f'User UUID: {user.uuid}')
                self.stdout.write('='*50)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        '\n🎉 Superadmin user setup completed successfully!\n'
                        'You can now login with:'
                        f'\nEmail: {email}'
                        f'\nPassword: {password}'
                        '\n\n⚠️  IMPORTANT: Change the default password after first login!'
                    )
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error creating superadmin user: {str(e)}')
            )
            raise 