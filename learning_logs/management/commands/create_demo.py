import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from learning_logs.demo import seed_demo


class Command(BaseCommand):
    help = 'Create a separate sample account with dated computer engineering study notes.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='vidya_demo')

    @transaction.atomic
    def handle(self, *args, **options):
        username = options['username']
        users = get_user_model().objects
        if users.filter(username=username).exists():
            raise CommandError('That username already exists. Sign in with its password or choose another --username.')
        password = secrets.token_urlsafe(12)
        user = users.create_user(username=username, password=password)
        seed_demo(user)
        self.stdout.write(f'Demo username: {username}\nDemo password: {password}')
