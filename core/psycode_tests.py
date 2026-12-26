from core.models import CNAE, Company, Establishment, CNAE_SECONDARY
from django.test import TestCase, override_settings

# Testes para importação de estabelecimentos e relações CNAE secundárias
class ImportEstablishmentsTests(TestCase):
    def test_import_establishments(self):
        # Aqui você pode adicionar testes para a importação de estabelecimentos
        #simular argumentos problematicos para testar restrições
            #nulls
            #valores inválidos
            #value == "00000000"
            #batch_size maior que 5000
            #batch_size==0
            #cnpj duplicado
            #cnae principal inexistente
            #cnae secundário inexistente
            #estabelecimento com cnpj inexistente
            #row != 30
        pass

    def test_import_secondary_cnae_relations(self):
        # Aqui você pode adicionar testes para a importação de relações CNAE secundárias
        pass