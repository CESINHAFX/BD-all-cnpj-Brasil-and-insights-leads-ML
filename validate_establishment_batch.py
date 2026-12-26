import csv
import io
import os
import sys
import zipfile
from datetime import datetime
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "scrapping_ML.settings")# define qual modulo de configuração django deve carregar

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))# adiciona a raiz do projeto ao caminho de busca python

import django #importa framwork django para acessar config e arquivos

django.setup()# carrega aplicações e modelos

from django.conf import settings  # noqa: E402 # importa configuracoes do django
from django.core.management.base import BaseCommand  # noqa: E402 permite criar uma classe compativel com comandos django
from django.db import transaction  # noqa: E402 # importa suporte a transações do django

from core.models import CNAE, CNAE_SECONDARY, Company, Establishment  # noqa: E402 #importa os modelos django declarados em models.py do app core 


def parse_date(value):
    if not value or value == "00000000":# retorna none de n tiver valor ou se for valor = 00000000
        return None
    try:# é ativado quando n for not value e de value diferente de "00000000"
        return datetime.strptime(value, "%Y%m%d").date() # converte a string no formato YYYYMMDD para um objeto date do Python
    except ValueError:# se reportar erro de valor corresponde que n é o valor esperado retorna none
        return None


def process_and_persist_batch(rows, batch_size=5000):
    """Processa e persiste um lote de estabelecimentos no banco de dados."""
    cnpjs_in_batch = {row[0] for row in rows}# dentro de um conj de linhas(é o lote) extrai o indice 0 de cada linha que representa o cnpj basico
    main_cnae_codes_in_batch = {row[11] for row in rows}# dentro de um conj de linhas(é o lote) extrai o indice 11 de cada linha que representa o cnae principal
    secondary_cnae_codes_in_batch = {
        code.strip()#remove espaçoes vazios nas estremidades de code
        for row in rows
        for code in row[12].split(",")#seára a lista de códigos por vírgula
        if code.strip()# se code n tiver espações vazios na extremidade, inclui no conjunto
    }# limpa o data

    company_map = dict(
        Company.objects.filter(cnpj__in=cnpjs_in_batch).values_list(
            "cnpj",
            "id",
        )
    )#cria um dicionario company_map e atribui cahave valor com os objetos cnpj e id do models company
    cnae_codes_in_batch = (
        main_cnae_codes_in_batch | secondary_cnae_codes_in_batch
    )
    cnae_map = dict(
        CNAE.objects.filter(code__in=cnae_codes_in_batch).values_list(
            "code",
            "id",
        )
    )#cria um dicionario cnae_map e atribui chave valor com os objetos code e id do models cnae

    establishments_to_create = [] # cria lista vazia paraq armazenar estabelecimentos a serem criados no banco de dados
    secondary_relations = set() # cria um conjunto vazio para armazenar relações secundárias entre cnpjs e cnaes secundários

    for row in rows: #itera sobre cada linha do lote de dados 
        company_id = company_map.get(row[0])# obtem o id correspondente ao cnpj da linha atual
        if company_id is None:# se não encontrar o id correspondente ao cnpj, pula para a próxima linha
            continue

        complete_cnpj = row[0] + row[1] + row[2] #extrai o cnpj completo composto por cnpj base[row[0]], filialrow[row[1]] e dígito verificador[row[2]]
        main_cnae_id = cnae_map.get(row[11])# obtem o id correspondente ao cnae principal da linha atual

        establishments_to_create.append(
            Establishment(
                company_id=company_id,
                cnae_main_id=main_cnae_id,
                cnpj=complete_cnpj,
                establishment_type=row[3],
                trade_name=row[4] or None,
                registration_status=row[5],
                date_opened=parse_date(row[10]),
                address=" ".join(value.strip() for value in row[13:18]),
                zip_code=row[18],
                state=row[19],
                city=row[20],
                phone_number=(row[21] + row[22]) or None,
                email=row[27] or None,
                website=None,
            )# atribui objeto Establishment com os dados da linha atual e adiciona à lista establishments_to_create
        )

        for secondary_code in row[12].split(","): # itera sobre cada código cnae secundário da linha atual separando por virgula
            secondary_cnae_id = cnae_map.get(secondary_code.strip())# obtem o id correspondente ao cnae secundário da linha atual
            if secondary_cnae_id is not None:# se o id não for none, adiciona à relação secundária
                secondary_relations.add((complete_cnpj, secondary_cnae_id))

    with transaction.atomic():# inicia uma transação atômica para garantir que todas as operações de banco de dados sejam executadas de forma consistente
        complete_cnpjs = {# obtém todos os cnpjs completos das linhas a serem criadas
            establishment.cnpj for establishment in establishments_to_create
        }
        existing_cnpjs = set(
            Establishment.objects.filter(
                cnpj__in=complete_cnpjs
            ).values_list("cnpj", flat=True)# obtém todos os cnpjs que já existem no banco de dados atribui à variável existing_cnpjs que forma conj direto de valores com values_list(flat=True)
        )
        Establishment.objects.bulk_create(
            establishments_to_create,
            batch_size=batch_size,
            ignore_conflicts=True,
        )# cria um lote de estabelecimentos que ainda não existem no banco de dados, ignorando conflitos

        persisted_establishments = Establishment.objects.filter(
            cnpj__in=complete_cnpjs
        )# obtém todos os estabelecimentos persistidos no banco de dados com os cnpjs completos das linhas a serem criadas
        persisted_by_cnpj = dict(
            persisted_establishments.values_list("cnpj", "id")
        )# cria um dicionário mapeando cnpjs para seus respectivos ids de estabelecimentos persistidos

        existing_relations = set(
            CNAE_SECONDARY.objects.filter(
                establishment_id__in=persisted_by_cnpj.values()
            ).values_list("establishment_id", "cnae_id")
        )# mapeia as relaçṍes existentes entre estabelecimentos e seus cnae main apartir dos ids em relação aos cnpjs persistidos
        secondary_objects = [
            CNAE_SECONDARY(
                establishment_id=establishment_id,
                cnae_id=cnae_id,
                cnpj=complete_cnpj,
            )# cria uma lista de objetos CNAE_SECONDARY para serem inseridos no banco de dados
            for complete_cnpj, cnae_id in secondary_relations
            if (establishment_id := persisted_by_cnpj.get(complete_cnpj))
            and (establishment_id, cnae_id) not in existing_relations
        ]# busca todos complete_cnpj em peesisted by cnpj e os ids de establishment_id/cnae_id e retorna none := se não encontrar o cnpj no dicionário persisted_by_cnpj
        CNAE_SECONDARY.objects.bulk_create(
            secondary_objects,
            batch_size=batch_size,
            ignore_conflicts=True,
        )# insere os objetos CNAE_SECONDARY no banco de dados em lote, ignorando conflitos se n tiver iserido ainda por causa do secondary objetos(lista como argumento)
        establishments_persisted = len(complete_cnpjs - existing_cnpjs)# calcula o número de estabelecimentos que foram persistidos no banco de dados, subtraindo os cnpjs existentes dos cnpjs completos

    return establishments_persisted

class Command(BaseCommand):
    def add_arguments(self, parser):# adiciona argumentos de linha de comando para o comando
        parser.add_argument("--cnpj-month", default="2026-01")# argumento para especificar o mês dos arquivos de cnpj a serem processados, com valor padrão "2026-01"

    def handle(self, *args, **options):# determina o comportamento do comando durante a execução, processando os arquivos de cnpj e importando os estabelecimentos em lote
        batch_size = 5000 #determina o tamanho do lote para processamento e inserção em massa no banco de dados
        total_imported = 0 #contabiliza o total importado
        establishment_rows = []# armazena temporariamente as linhas de estabelecimentos lidas dos arquivos CSV antes de processá-las em lote
        cnpj_dir = settings.BASE_DIR / options["cnpj_month"]# recebe o argumento adicionado na função add_argumentos pra definir o diretório dos arquivos de CNPJ a serem processados

        for archive_path in sorted(cnpj_dir.glob("Estabelecimentos*.zip")):#para cada arquivo no base dir com nome Estabelecimentos em ordem crescente de acordo com *
            with zipfile.ZipFile(archive_path) as zip_file:# abre o arquivo zip para leitura
                for member_name in zip_file.namelist():# para cada member_name atribuido com name_list(atribui nome para cada row no arquivo zip)
                    with zip_file.open(member_name) as csv_file:#abre o zip com o nome de cada row em modo leitura csv
                        text_file = io.TextIOWrapper(
                            csv_file,
                            encoding="latin-1",
                        )# lista de argumentos para o TextIOWrapper, incluindo o arquivo CSV e a codificação
                        reader = csv.reader(text_file, delimiter=";") # le o arquivo csv com os argumentos de text_file e o delimitador definido como ";"

                        for row in reader:# para cada linha em reader (arquivo CSV)
                            if len(row) != 30:# se a linha não tiver 30 colunas, continue para proxima indentação
                                continue

                            establishment_rows.append(
                                [value.replace("\x00", "") for value in row]
                            )# substitue com replace os caracteres nulos (\x00) por string vazia em cada valor da linha
                            if len(establishment_rows) == batch_size:
                                total_imported += process_and_persist_batch(
                                    establishment_rows,
                                    batch_size,
                                )# se o tamanho de establishments_rows atingir o batch_size, processa e persiste o batch recebendo como primeiro argumento establishment_rows
                                establishment_rows.clear()# limpa a lista de establishment_rows após processar e persistir o batch
                                print(total_imported)# imprime o total de registros importados até o momento

        if len(establishment_rows) > 0 and len(establishment_rows) < batch_size:# se ainda houver linhas restantes em establishment_rows, processa e persiste o batch
            total_imported += process_and_persist_batch(
                establishment_rows,
                batch_size,
            )
            establishment_rows.clear()
            print(total_imported)

if __name__ == "__main__":
    command = Command()
    parser = command.create_parser("validate_establishment_batch.py", "")# cria o parser de argumentos para o comando validate_establishment_batch.py
    command.execute(**vars(parser.parse_args()))# executa o comando com os argumentos fornecidos pelo parser
