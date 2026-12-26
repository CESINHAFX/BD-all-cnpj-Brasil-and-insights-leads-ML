import models de core usados no script
import libarys usadas no script datetime, django.db transaction,zipfile,,io,csv
import settings django.conf

def parser_date(value)
    """serve como argumento que recebe a data(dia) nome do arquivo da receita federal"""
    se n tiver valor ou se for valor == "0000000"
        retorna none
    try: é ativadfo quando tiver valor e n for "0000000"
    tratar excessao ValueError:
        retorna none

def process_and_persist_bach(data, bach_size=5000):
    dentro de um conj de linhas(é o lote) extrai o indice 0 de cada linha que representa o cnpj basico
    dentro de um conj de linhas(é o lote) extrai o indice 11 de cada linha que representa o cnae principal
    secondary_cnaes_code_in_bach = {
        remove espaçoes vazios nas estremidades de code
        para cada linha in rows
        para cada code in row separa a lista de códigos por vírgula
        condição verifica se code esta normalizado sem espaços nas extremidades
    }#limpar o data

    #cria um dicionario company_map e atribui chave valor com os objetos cnpj e id do models company com filtro cnpj__in
    #cria um dicionario cnae_map e atribui chave valor com os objetos code e id do models cnae com filtro code__in

    # cria lista vazia paraq armazenar estabelecimentos a serem criados no banco de dados
    # cria um conjunto vazio para armazenar relações secundárias entre cnpjs e cnaes secundários

    #itera sobre cada linha do lote de dados
        # obtem o id correspondente ao cnpj da linha atual com get map
        #se não encontrar o id correspondente ao cnpj pra prox linha do loop

        #extrai o cnpj completo composto por cnpj base[row[0]], filialrow[row[1]] e dígito verificador[row[2]]
        # obtem o id correspondente ao cnae principal da linha atual com get([]) 

        # atribui objetos do model  Establishment para a lista com os dados da linha atual e adiciona à lista establishments_to_create
        # itera sobre cada código cnae secundário da linha atual separando por virgula
        # obtem o id correspondente ao cnae secundário da linha atual com get([]) e limpa espaços das extremidades
        # se o id não for none, adiciona à relação secundária
            adiciona scondary_relations cnpj completo e id secondario

    # inicia uma transação atômica para garantir que todas as operações de banco de dados sejam executadas de forma consistente
        # obtém todos os cnpjs completos das linhas a serem criadas
        # obtém todos os cnpjs que já existem no banco de dados atribui à variável existing_cnpjs que forma conj direto de valores com values_list(flat=True)
        # cria um lote de estabelecimentos que ainda não existem no banco de dados, ignorando conflitos
        ////////////////linha 108//////////////////////
```text
CLASS Command(BaseCommand):
    METHOD handle(*args, **options):
        BATCH_SIZE = 5000
        total_imported = 0
        establishment_rows = []
        cnpj_dir = BASE_DIR / "2026-01"

        FOR EACH archive_path matching "Estabelecimentos*.zip" in cnpj_dir:
            OPEN archive_path as zip_file

            FOR EACH member_name inside zip_file:
                OPEN member_name as csv_file
                text_file = wrap csv_file as text using Latin-1 encoding
                reader = read text_file as CSV with delimiter ";"

                FOR EACH row in reader:
                    IF row does not have 30 columns:
                        CONTINUE

                    APPEND row to establishment_rows

                    IF LENGTH(establishment_rows) == BATCH_SIZE:
                        PROCESS_AND_PERSIST_BATCH(establishment_rows)
                        total_imported += number of valid Establishments persisted
                        CLEAR establishment_rows
                        PRINT total_imported

        AFTER all files are read:
            IF establishment_rows is not empty:
                PROCESS_AND_PERSIST_BATCH(establishment_rows)
                total_imported += number of valid Establishments persisted
                CLEAR establishment_rows
                PRINT total_imported

FUNCTION PROCESS_AND_PERSIST_BATCH(rows):
    cnpjs_in_batch = empty set
    main_cnae_codes_in_batch = empty set
    secondary_cnae_codes_in_batch = empty set

    FOR EACH row in rows:
        ADD row[0] to cnpjs_in_batch
        ADD row[11] to main_cnae_codes_in_batch

        secondary_codes = SPLIT row[12] by comma
        FOR EACH secondary_code in secondary_codes:
            CLEAN whitespace from secondary_code
            IF secondary_code is not empty:
                ADD secondary_code to secondary_cnae_codes_in_batch

    company_query = Company rows where cnpj is in cnpjs_in_batch
    company_map = dictionary created from pairs (cnpj, id)

    cnae_codes_in_batch =
        UNION(main_cnae_codes_in_batch, secondary_cnae_codes_in_batch)

    cnae_query = CNAE rows where code is in cnae_codes_in_batch
    cnae_map = dictionary created from pairs (code, id)

    establishments_to_create = empty list
    secondary_relations = empty list

    FOR EACH row in rows:
        company_id = company_map.get(row[0])

        IF company_id does not exist:
            RECORD or SKIP this row
            CONTINUE

        complete_cnpj = row[0] + row[1] + row[2]
        main_cnae_id = cnae_map.get(row[11])

        establishment = Establishment(
            company_id = company_id
            cnae_main_id = main_cnae_id
            cnpj = complete_cnpj
            establishment_type = row[3]
            trade_name = row[4] or None
            registration_status = row[5]
            date_opened = parse row[10] as date or None
            address = join row[13] through row[17]
            zip_code = row[18]
            state = row[19]
            city = row[20]
            phone_number = row[21] + row[22] or None
            email = row[27] or None
            website = None
        )

        APPEND establishment to establishments_to_create

        FOR EACH secondary_code in SPLIT row[12] by comma:
            secondary_cnae_id = cnae_map.get(cleaned secondary_code)

            IF secondary_cnae_id exists:
                REMEMBER association:
                    complete_cnpj
                    secondary_cnae_id

                APPEND association to secondary_relations

    OPEN transaction.atomic:
        bulk_create establishments_to_create, ignoring duplicate conflicts

        complete_cnpjs = all complete_cnpj values in establishments_to_create
        persisted_establishments = Establishment rows where cnpj is in complete_cnpjs
        persisted_by_cnpj = dictionary of (cnpj, establishment_id)

        secondary_objects = empty list

        FOR EACH association in secondary_relations:
            establishment_id = persisted_by_cnpj.get(association.complete_cnpj)
            IF establishment_id exists:
                APPEND CNAE_SECONDARY(
                    establishment_id = establishment_id
                    cnae_id = association.secondary_cnae_id
                    cnpj = association.complete_cnpj
                ) to secondary_objects

        bulk_create secondary_objects, ignoring duplicate conflicts

    RETURN LENGTH(establishments_to_create)


IMPORTANT RULES:
    - Do not bulk_create company_map or cnae_map.
    - They are read-only dictionaries used only to resolve IDs.
    - Do not call objects.create for every row.
    - bulk_create receives model objects, not raw CSV rows.
    - Do not assign cnae_secondary_id during Establishment creation.
    - CNAE secondary relations are persisted after Establishment IDs exist.
    - Clear all maps and lists after each successful batch.
    - Keep only one batch in memory at a time.
```
