import io
import csv
import zipfile
from datetime import datetime
from core.models import CNAE, Establishment, CNAE_SECONDARY, Company
from django.core.management.base import BaseCommand
from django.db import transaction
from django.conf import settings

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
class Command(BaseCommand):
	def handle(self, *args, **options):
		bach_size=5000 # definir tamanho lote 5000
		total_imported=0 #iniciar tamanho impoortado com 0
		establishments_lote = []
		cnpj_dir=settings.BASE_DIR /  "2026-01"# criar base dir
		for arquive_path in sorted(cnpj_dir.glob("Estabelecimentos*.zip")):#para cada arquivo dentro de cnpj_dir filtrar estabelecimentos*.zip:
			with zipfile.ZipFile(arquive_path) as rb:#abrir zip
				for row in rb.namelist():#para cada linhas dntro de rb retorna uma lista por nome de arquivo
					with rb.open(row) as csvfile:#abrir with para cada em  csv.file:
						text_file= io.TextIOWrapper(
							csvfile,
							encoding='latin-1'
							)
						reader = csv.reader(text_file, delimiter = ";")#reader= ler csvfile(recebe text, delimitador ;)
						
						for row in reader:#para cada linha lida de reader:
							if len(row) != 30:#coluna é igual a indice da linha então ao buscar o tamanho da linha temos o numero de colunas
								continue
							establishments_lote.append(row) #adicione a linha  lote establishments
							if len(establishments_lote) == bach_size:#quando establishments for igual a bach_size
								with transaction.atomic():
									Establishment.objects.bulk_create(establishments_lote, ignore_conflicts=True)
									total_imported+=len(establishments_lote)#adicionar o tamanho de establishments_lote em imported
									establishments_lote = []
									print(total_imported)
						if len(establishments_lote) > 0:
							with transaction.atomic():
								Establishment.objects.bulk_create(establishments_lote, ignore_conflicts=True)
								total_imported+= len(establishments_lote)
								establishments_lote = []
								print(total_imported)
		def process_and_persisten_bach(self, establishments_lote):#extrai
			cnpjs_in_batch = {}
			main_cnaes_codes_in_batch = {}
			secondary_cnaes_codes_in_batch = {}
		
			for row in rows:
				cnpjs_in_batch.append(row[0])
				main_cnaes_codes_in_batch.append(row[11])
			
				secondary_codes = row[12].split(",")
				for secondary_code in secondary_codes:
					secondary_code.strip()
					if len(secondary_code) != 0:
						secondary_cnaes_codes_in_batch.append(secondary_code)
			//////////////////////////////////////////////////////////////////////////////////////////////////////////////////
						
							cnpj_map = establishments_lote.append(row[0]+row[1]+row[2])#  extrai cnpj de establishments_lote e guarda em cnpj_map
							cnae_main_map = establishments_lote.append(row[11]) #extrai cnae de establishments_lote e guarda em cnpj_map
							cnae_secondary_map = establishments_lote.append([12])  #extrai cnae_secondary de establishments_lote e guarda em cnpj_map
						Establishment.objects.create(establishments_lote, ignore_conflicts=True)#transformar rows esblishments_lote em objetos do modelo Establishment
						Establishment.objects.bulk_create(establishments_lote
						total+=total_importado# atualiza a contagem 
						
						establish_lote=[]#limpa lista
						print(total)
							///////////////////////////////////////////////////////////////////////////////////////////
							inicia transaction.atomic
								bulk_create(cnpj_lote, ignore_conflicts=True)
								total += len(cnpj_lote)
								cnpj_lote=[]
								print(total)
			
					if len(company_map) > 0:
						inicia transaction.atomic
							bulk_create(company_map, ignore_conflicts=True)
							total += len(company_map)
							company_map=[]
							print(total)
					cnae_map= atualiza cnae map apartir da pesquisa objects de company
			
if __name__ == "__main__":
    # código para executar o script diretamente, se necessário
    pass