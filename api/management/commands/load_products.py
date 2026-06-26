import csv
from django.core.management.base import BaseCommand
from api.models import Product


class Command(BaseCommand):
    help = 'Loads product datasets from products_data.csv'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the csv file')

    def handle(self, *args, **options):
        file_path = options['csv_file']
        with open(file_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            products = []
            for row in reader:
                tags_raw = row.get('tags', '')
                tags_list = [t.strip().lower() for t in tags_raw.split(',') if t.strip()] if tags_raw else []
                
                products.append(Product(
                    id=int(row['id']),
                    product_name=row['product_name'],
                    product_description=row['product_description'],
                    category=row['category'],
                    tags=tags_list
                ))
            
            Product.objects.bulk_create(products, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS('Successfully loaded products dataset.'))