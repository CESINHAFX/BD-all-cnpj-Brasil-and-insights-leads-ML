from django.shortcuts import render

from core.models import Company
from django.views import View
from django.core.paginator import Paginator


class maintence_View(View, ):
    http_method_names = ['GET', 'POST', 'DELETE']
    def as_view(cls, request, *args, **kwargs):
        cnpj = Model.objects.filter(cnpj__icontains=request.GET.get('cnpj', ''))
    
        company_list = Company.objects.filter(city__icontains=query)
        paginator = Paginator(company_list, 100)
        page_number = request.GET.get('page')
        companies = paginator.get_page(page_number)
        context = {
            'companies': companies
        }
        return cls.dispatch(request, args, kwargs)
# Create your views here.

class as_view (recebe o objeto como argumento):
	httpmethod_name = [GET,POST]
	def view (request,dic arg. keyargs):
		busca na url os args e key args
		context = { onde fica a req na tag do html}
		return cls.dispatch(request,arg,keywars)
	return view

