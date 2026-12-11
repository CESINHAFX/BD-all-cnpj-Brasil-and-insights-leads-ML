
import io
import zipfile
from django.core.management.base import BaseCommand
from core.models import Company , CNAE
import csv
from decimal import Decimal
from django.db import transaction
from django.conf import settings


class Command(BaseCommand):
    def handle(self, *args, **options):
        companies = []
        total = 0
        cnpj_dir = settings.BASE_DIR / "data" / "cnpj" / "2026-01"
        cnae_map = dict(CNAE.objects.values_list('code', 'id'))
        for archive_path in sorted(cnpj_dir.glob("Estabelecimentos*.zip")):
            with zipfile.ZipFile(archive_path) as rb:
                for row in rb.namelist():
                    with rb.open(row) as csvfile:
                        text_file = io.TextIOWrapper(
                            csvfile,
                            encoding='latin-1'
                        )
                        reader = csv.reader(text_file, delimiter=';')
                        for row in reader:
                            company = Company(
                                cnpj=row[0]+row[1]+row[2],
                                legal_name="",
                                trade_name=row[4],
                                date_opened=row[10] if row[10] else None,
                                registration_status=row[5],
                                capital_social=Decimal(row['capital_social'].replace(',', '.')) if row['capital_social'] else None,
                                legal_nature_code=row['codigo_natureza_juridica'],
                                address = " ".join(
                                    part.strip() 
                                    for part in [row[13], row[14], row[15], row[16], row[17]] 
                                    if part.strip()),
                                city=row[20],
                                state=row[19],
                                zip_code=row[18],
                                phone_number=row[21]+row[22] if row[21]+row[22] else None,
                                email=row[27] if row[27] else None,
                                website=row['site'] if row['site'] else None,
                                cnae_main_id=cnae_map.get(row[11])
                            )
                            companies.append(company)
                            if len(companies) == 5000:
                                with transaction.atomic():
                                    Company.objects.bulk_create(companies)
                                    total += len(companies)
                                    companies = []
                                    print(total)
                
                if len(companies) > 0:
                    with transaction.atomic():
                        Company.objects.bulk_create(companies)
                        total += len(companies)
                        companies = []
                        print(total)
                        
        establishment_dir = settings.BASE_DIR / "data" / "Estabelecimentos"
        for archive_path in sorted(establishment_dir.glob("Estabelecimentos*.zip")):
            with zipfile.ZipFile(archive_path) as rb:
                for row in rb.namelist():
                    with rb.open(row) as csvfile:
                        text_file = io.TextIOWrapper(
                            csvfile,
                            encoding='latin-1'
                        )
                        reader = csv.reader(text_file, delimiter=';')
                        for row in reader:
                            # Process establishment data here
                            pass


