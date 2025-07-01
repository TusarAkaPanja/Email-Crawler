import os
import shutil
import datetime
from io import StringIO
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.conf import settings
from django.apps import apps

class Command(BaseCommand):
    help = 'Create migrations with a timestamp in the filename for a specified app'

    def add_arguments(self, parser):
        parser.add_argument(
            'app_name',
            type=str,
            help='The name of the app to create migrations for'
        )

    def handle(self, *args, **kwargs):
        app_name = kwargs['app_name']

        if not apps.is_installed(app_name):
            self.stdout.write(self.style.ERROR(f'App "{app_name}" is not installed.'))
            return
    
        out = StringIO()
        err = StringIO()
        call_command('makemigrations', app_name, stdout=out, stderr=err)

        command_output = out.getvalue()
        error_output = err.getvalue()

        # Check for 'No changes detected' in the output
        if 'No changes detected' in command_output:
            self.stdout.write(self.style.WARNING('No changes detected.'))
            return

        migration_dir = os.path.join(settings.BASE_DIR, app_name, 'migrations')
        
        if not os.path.exists(migration_dir):
            self.stdout.write(self.style.ERROR(f'Migration directory not found for app "{app_name}".'))
            return

        migration_files = [f for f in os.listdir(migration_dir) if f.endswith('.py') and f != '__init__.py']

        if not migration_files:
            self.stdout.write(self.style.WARNING('No new migration files found.'))
            return

        latest_file = max(migration_files, key=lambda x: os.path.getctime(os.path.join(migration_dir, x)))

        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        new_filename = f'{timestamp}_{latest_file}'

        old_file_path = os.path.join(migration_dir, latest_file)
        new_file_path = os.path.join(migration_dir, new_filename)
        shutil.move(old_file_path, new_file_path)

        self.stdout.write(self.style.SUCCESS(f'Migration file created: {new_filename}'))