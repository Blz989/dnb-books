from django.core.management.base import BaseCommand

from core.upload_links import clean_expired


class Command(BaseCommand):
    help = "Delete files held by upload links whose preview expired without being confirmed."

    def handle(self, *args, **options):
        self.stdout.write(f"Upload cleanup: {clean_expired()} held file(s) removed.")
