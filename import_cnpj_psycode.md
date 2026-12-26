FUNÇÃO parse_date(valor):
    se valor não tiver 8 caracteres ou for "00000000":
        retornar None
    tentar:
        converter valor com formato %Y%m%d
        retornar somente a data
    em caso de data inválida:
        retornar None


FUNÇÃO persistir_lote(batch, model, total):
    se batch estiver vazio:
        retornar total

    abrir transação:
        model.bulk_create(batch, ignorando conflitos)
        total = total + quantidade(batch)

    limpar batch
    retornar total


FUNÇÃO associar_cnaes_secundarios(cnpjs_do_lote, secondary_by_cnpj):
    persisted_rows = buscar Establishment cujo cnpj esteja em cnpjs_do_lote

    persisted_by_cnpj = dicionário onde:
        chave = objeto.cnpj
        valor = objeto

    para cada cnpj, ids_secundarios em secondary_by_cnpj:
        objeto = persisted_by_cnpj.get(cnpj)
        se objeto existir:
            objeto.cnae_secondary.set(ids_secundarios)


COMANDO import_cnpj:
    companies = lista vazia
    establishments = lista vazia
    secondary_by_cnpj = dicionário vazio
    total_companies = 0
    total_establishments = 0
    cnpj_dir = BASE_DIR/data/cnpj/2026-01

    ETAPA 1 — EMPRESAS

    para cada arquivo Empresas*.zip em cnpj_dir, em ordem:
        abrir ZIP
        para cada membro do ZIP:
            abrir como texto Latin-1
            ler linhas CSV com delimitador ;
            para cada row:
                se row não tiver 7 colunas:
                    continuar

                se CNPJ básico não tiver 8 caracteres:
                    continuar

                normalizar capital_social:
                    se vazio:
                        None
                    senão:
                        trocar vírgula por ponto
                        converter para Decimal

                company = Company(
                    cnpj = row[0]
                    legal_name = row[1]
                    legal_nature_code = row[2]
                    capital_social = valor normalizado
                )

                adicionar company a companies

                se quantidade(companies) == 5000:
                    total_companies = persistir_lote(
                        companies,
                        Company,
                        total_companies
                    )
                    informar progresso

    após todos os arquivos:
        total_companies = persistir_lote(
            companies,
            Company,
            total_companies
        )


    ETAPA 2 — MAPAS RELACIONAIS

    company_map = dicionário Company:
        CNPJ básico → ID

    cnae_map = dicionário CNAE:
        código CNAE → ID


    ETAPA 3 — ESTABELECIMENTOS

    para cada arquivo Estabelecimentos*.zip em cnpj_dir, em ordem:
        abrir ZIP
        para cada membro do ZIP:
            abrir como texto Latin-1
            ler linhas CSV com delimitador ;
            para cada row:
                se row não tiver 30 colunas:
                    continuar

                company_id = company_map.get(row[0])
                se company_id não existir:
                    continuar

                cnpj_completo = row[0] + row[1] + row[2]
                se tamanho(cnpj_completo) != 14:
                    continuar

                secondary_codes = [
                    código limpo
                    para código em row[12].split(",")
                    se código limpo não for vazio
                ]

                secondary_ids = [
                    cnae_map[código]
                    para código em secondary_codes
                    se código existir no cnae_map
                ]

                establishment = Establishment(
                    company_id = company_id
                    cnae_main_id = cnae_map.get(row[11])
                    cnpj = cnpj_completo
                    establishment_type = row[3]
                    trade_name = row[4] ou None
                    date_opened = parse_date(row[10])
                    registration_status = row[5]
                    address = união limpa de row[13] até row[17]
                    city = row[20]
                    state = row[19]
                    zip_code = row[18]
                    phone_number = DDD + telefone ou None
                    email = row[27] ou None
                    website = None
                )

                secondary_by_cnpj[cnpj_completo] = secondary_ids
                adicionar establishment a establishments

                se quantidade(establishments) == 5000:
                    cnpjs_do_lote = [
                        objeto.cnpj
                        para objeto em establishments
                    ]

                    total_establishments = persistir_lote(
                        establishments,
                        Establishment,
                        total_establishments
                    )

                    associar_cnaes_secundarios(
                        cnpjs_do_lote,
                        secondary_by_cnpj
                    )

                    limpar secondary_by_cnpj
                    informar progresso


    ETAPA 4 — SOBRA FINAL

    se establishments não estiver vazio:
        cnpjs_do_lote = [
            objeto.cnpj
            para objeto em establishments
        ]

        total_establishments = persistir_lote(
            establishments,
            Establishment,
            total_establishments
        )

        associar_cnaes_secundarios(
            cnpjs_do_lote,
            secondary_by_cnpj
        )

        limpar secondary_by_cnpj
        informar progresso


    ETAPA 5 — RESULTADO

    informar total_companies
    informar total_establishments
