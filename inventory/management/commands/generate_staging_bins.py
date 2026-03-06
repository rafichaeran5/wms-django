from django.core.management.base import BaseCommand
from inventory.services.staging_rack_generator import generate_staging_rack_bins


class Command(BaseCommand):

    help = "Generate staging rack bins (501–503)"

    def add_arguments(self, parser):

        parser.add_argument(
            "--rack",
            type=int,
            required=True,
            help="Rack code (501-503)"
        )

        parser.add_argument(
            "--columns",
            type=int,
            default=20,
            help="Number of columns"
        )

    def handle(self, *args, **options):

        rack = options["rack"]
        columns = options["columns"]

        created = generate_staging_rack_bins(
            rack_code=rack,
            columns=columns
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"{created} bins generated for rack {rack}"
            )
        )