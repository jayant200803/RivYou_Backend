"""
Management command to load products from a CSV file into the database.

Usage:
    python manage.py load_products --csv path/to/products_data.csv
"""
import csv
import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from products.models import Product


class Command(BaseCommand):
    help = 'Load products from a CSV file into the database.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv',
            type=str,
            default='products_data.csv',
            help='Path to the CSV file (default: products_data.csv)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing products before loading',
        )

    def handle(self, *args, **options):
        csv_path = options['csv']

        if not os.path.exists(csv_path):
            raise CommandError(f"File not found: {csv_path}")

        if options['clear']:
            count = Product.objects.count()
            Product.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Cleared {count} existing products."))

        products_to_create = []

        with open(csv_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=1):
                try:
                    product = Product(
                        id=int(row['id']),
                        product_name=row['product_name'].strip(),
                        product_description=row.get('product_description', '').strip(),
                        category=row['category'].strip(),
                        tags=row.get('tags', '').strip(),
                    )
                    products_to_create.append(product)
                except (KeyError, ValueError) as e:
                    self.stdout.write(self.style.ERROR(f"Row {i} skipped — {e}: {row}"))

        with transaction.atomic():
            Product.objects.bulk_create(products_to_create, ignore_conflicts=True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully loaded {len(products_to_create)} products."
            )
        )
