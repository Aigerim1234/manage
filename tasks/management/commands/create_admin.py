from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Create admin user for testing'

    def handle(self, *args, **options):
        username = 'admin'
        password = 'AdminPass123'
        email = 'admin@example.com'
        if User.objects.filter(username=username).exists():
            self.stdout.write('exists')
            return
        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write('created')
