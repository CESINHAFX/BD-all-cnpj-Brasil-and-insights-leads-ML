
import io
import zipfile
from django.core.management.base import BaseCommand
from core.models import Company , CNAE, Establishment
import csv
from decimal import Decimal
from django.db import transaction
from django.conf import settings


class Command(BaseCommand):
    def handle(self, *args, **options):
        companies = []
        establishments = []
        total_establishments = 0
        total = 0
        cnpj_dir = settings.BASE_DIR / "data" / "cnpj" / "2026-01"
        for archive_path in sorted(cnpj_dir.glob("Empresas*.zip")):
            with zipfile.ZipFile(archive_path) as rb:
                for row in rb.namelist():
                    with rb.open(row) as csvfile:
                        text_file = io.TextIOWrapper(
                            csvfile,
                            encoding='latin-1'
                        )
                        reader = csv.reader(text_file, delimiter=';')
                        for row in reader:
                            if len(row) != 7:
                                continue
                            company = Company(
                                cnpj=row[0],
                                legal_name=row[1],
                                capital_social=Decimal(row[4].replace(',', '.')) if row[4] else None,
                                legal_nature_code=row[2],
                            )
                            companies.append(company)
                            if len(companies) == 5000:
                                with transaction.atomic():
                                    Company.objects.bulk_create(companies, ignore_conflicts=True)
                                    total += len(companies)
                                    companies = []
                                    print(total)

        if len(companies) > 0:
            with transaction.atomic():
                Company.objects.bulk_create(companies, ignore_conflicts=True)
                total += len(companies)
                companies = []
                print(total)
        company_map = dict(Company.objects.values_list('cnpj', 'id'))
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
                            if len(row) != 30:
                                continue
                            company_id = company_map.get(row[0])
                            cnae_id = cnae_map.get(row[11])
                            if company_id:
                                # Assuming you have a model for Establishment with fields company_id and cnae_id
                                establishment = Establishment(
                                    company_id=company_id,
                                    cnae_main_id=cnae_map.get(row[11]),
                                    
                                    cnpj=row[0] + row[1] + row[2],
                                    establishment_type=row[3],
                                    trade_name=row[4],
                                    date_opened=row[10],
                                    registration_status=row[5],
                                    address=" ".join((row[13].strip(), row[14].strip(), row[15].strip(), row[16].strip(), row[17].strip())),
                                    city=row[20],
                                    zip_code=row[18],
                                    phone_number=row[21] + row[22],
                                    email=row[27],
                                    state=row[19],
                                    website=None,

                                    # Add other fields as necessary
                                )
                                establishments.append(establishment)
                                if len(establishments) == 5000:
                                    with transaction.atomic():
                                        Establishment.objects.bulk_create(establishments, ignore_conflicts=True)
                                        total_establishments += len(establishments)
                                        establishments = []
                                        print(total_establishments)
        if len(establishments) > 0:
            with transaction.atomic():
                Establishment.objects.bulk_create(establishments, ignore_conflicts=True)
                total_establishments += len(establishments)
                establishments = []
                print(total_establishments)

                        

