import email
import io
import csv
import zipfile
from datetime import datetime

from isort import code
from core.models import CNAE, Establishment, CNAE_SECONDARY, Company
from django.core.management.base import BaseCommand
from django.db import transaction
from django.conf import settings
import list
#ta faltando a logica env














def parse_date(value):
    if not value or value == "00000000":
        return None
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        return None
	
def process_and_persist_batch(rows, batch_size=5000):
	"""Processa e persiste um lote de estabelecimentos no banco de dados."""
	cnpjs_in_batch = {row[0] for row in rows}
	main_cnae_codes_in_batch = {row[11] for row in rows}

	secondary_cnae_codes_in_batch = {
		code.strip()
		for row in rows
		for code in row[12].split(",")
		if code.strip()
	}

	company_map = dict(
		Company.objects.filter(cnpj__in=cnpjs_in_batch).values_list(
			'cnpj',
			'id'
            )
        )

	cnae_main_map = dict(
		CNAE.objects.filter(code__in=main_cnae_codes_in_batch).values_list(
			'code',
			'id'
		)
	)
	
	cnae_secondary_map = dict(
		CNAE_SECONDARY.objects.filter(code__in=secondary_cnae_codes_in_batch).values_list(
			'code',
			'id'
		)
	)

	establishments_to_create = []
	secondary_relations = set()

	for row in rows:
		company_id = company_map.get(row[0])
		if company_id is None:
			continue

		complete_cnpj = row[0]+row[1]+row[2]
		main_cnae_id = cnae_main_map.get(row[11])
		cnae_secondary_id = cnae_secondary_map.get(row[12].strip())

		establishments_to_create.append(
            Establishment.objects.create(
                company_id=company_id,
                complete_cnpj=complete_cnpj,
                cnae_main_id=main_cnae_id,
                cnae_secondary_id= cnae_secondary_id,
                cnpj= complete_cnpj,
                establish_type=row[3],
                trade_name=row[4],
                registration_status=row[15],
                address=row[13]+row[14]+row[15]+row[16]+row[17],
                city=row[20],
                state=row[19],
				zip_code=row[18],
				phone_number=None,
				data_opened= parse_date(row[10]),
				email=None,
				website=None,
            )
        )

		for secondary_code in row[12].split(","):
			secondary_id = cnae_secondary_map.get(secondary_code.strip())
			if cnae_secondary_id is not None:
				secondary_relations.add((complete_cnpj, secondary_id))

	with transaction.atomic():
			complete_cnpjs = {
				establishments.cnpj for establishments in establishments_to_create
			}
			existing_cnpjs = set(
				Establishment.objects.filter(
					cnpj__in=complete_cnpjs
				).values_list('cnpj', flat=True)
			)
			Establishment.objects.bulk_create(
				establishments_to_create,
				batch_size=batch_size,
				ignore_conflicts=True
			)

			persisted_establishments = Establishment.objects.filter(
				cnpj__in=complete_cnpjs
				)
			persisted_by_cnpj = dict(
				persisted_establishments.values_list('cnpj', 'id')
			)

			existing_relations = set(
				CNAE_SECONDARY.objects.filter(
					establishments_id__in = persisted_by_cnpj.values()
			).values_list('establishments_id', 'cnae_id')
			)
			secundary_objects = [
				CNAE_SECONDARY(
					establishments_id=establishments_id,
					cnpj_id=cnpj_id,
					cnae_id=cnae_id
				)
				for cnpj_id, cnae_id in secondary_relations
				if (establishments_id := persisted_by_cnpj.get(complete_cnpj))
				and (establishments_id, cnae_id) not in existing_relations
			]
			CNAE_SECONDARY.objects.bulk_create(
				secundary_objects,
				batch_size=batch_size,
				ignore_conflicts=True
			)
			persisted_establishments = len(persisted_establishments - existing_cnpjs)

	return persisted_establishments

class Command(BaseCommand):
	def add_arguments(self, parser):
		parser.add_argument("-cnpj--month", default="2026-01")

	def handle(self, *args, **options):
		batch_size = 5000
		total_imported = 0
		establishments_rows = []
		cnpj_dir = settings.BASE_DIR / "2026-01"

		for archive_path in sorted(cnpj_dir.glob("Estabelecimentos*.zip")):
			with zipfile.ZipFile(archive_path) as rb:
				for row in rb.namelist():
					with rb.open(row) as csvfile:
						text_file = io.TextIOWrapper(
							csvfile,
							encoding='latin-1'
						)

						reader = csv.reader(text_file, delimiter=";")
						for row in reader:
							if len(row) != 30:
								continue
							
							establishments_rows.append(
								[values.replace("\x00", "") for values in row]#confirmar se pode coloca função em lista pq argumento sei que pode mas func lembro um dia de ter lido na ia ou em doc que n pode
							)
							if len(establishments_rows) == batch_size:
								total_imported += process_and_persist_batch(
									establishments_rows,
									batch_size=batch_size
								)
								establishments_rows.clear()
								print(total_imported)

		if len(establishments_rows) > 0 and total_imported < batch_size:
					total_imported += process_and_persist_batch(
						establishments_rows,
						batch_size=batch_size
					)
					establishments_rows.clear()
					print(total_imported)

if __name__ == "__main__":
	pass
