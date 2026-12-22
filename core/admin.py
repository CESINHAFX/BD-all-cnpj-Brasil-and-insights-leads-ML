from django.contrib import admin
from core.models import CNAE, CNAE_SECONDARY, Company, Establishment, Partner

# Register your models here.
class CompanyInline(admin.TabularInline):
    model = Company
    extra = 0

class CompanyAdmin(admin.ModelAdmin):
    model = Company
  
    fieldsets = [
        ("Identification", {"fields": ["cnpj", "legal_name"]}),
        ("Characteristics", {"fields": ["capital_social", "legal_nature_code"]})
    ]

class EstablishmentAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Address", {"fields": ["address", "city", "state", "zip_code"]}),
        ("Identification", {"fields": ["cnpj", "cnae_main", "cnae_secondary","trade_name"]}),
        ("Contact", {"fields": ["email", "phone_number", "website"]})
    ]
    autocomplete_fields = ["cnae_main", "cnae_secondary"]
class CNAEAdmin(admin.ModelAdmin):
    model = CNAE
    list_display = ('code', 'description')
    search_fields = ('code', 'description')

class CNAE_SECONDARYAdmin(admin.ModelAdmin):
    model = CNAE_SECONDARY
    list_display = ('establishment', 'cnae')
    search_fields = ('establishment', 'cnae')

class PartnerAdmin(admin.ModelAdmin):
    fields = [
        "name",
        "company",
        "qualification_code"
    ]


admin.site.register(Company, CompanyAdmin)
admin.site.register(Establishment, EstablishmentAdmin)
admin.site.register(CNAE, CNAEAdmin)
admin.site.register(CNAE_SECONDARY, CNAE_SECONDARYAdmin)
admin.site.register(Partner, PartnerAdmin)