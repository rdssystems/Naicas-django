from django.contrib.staticfiles.storage import staticfiles_storage
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.generic import TemplateView

from . import acesso
from .mixins import PerfilRequiredMixin


class HomeView(PerfilRequiredMixin, TemplateView):
    """
    Painel inicial: só atalhos por papel (via context processor `papel`).
    Não consulta models de outros apps, para o core não depender deles.
    """

    template_name = 'core/home.html'

    def get(self, request, *args, **kwargs):
        if acesso.is_diretor(request.user) or acesso.is_coordenador(request.user):
            return redirect('dashboard:painel')
        return super().get(request, *args, **kwargs)


def erro_403(request, exception=None):
    return render(request, 'core/403.html', status=403)


def favicon(request):
    """/favicon.ico pedido direto pelo navegador (admin, PDFs abertos no navegador etc.)."""
    # 302, não 301: em produção a URL tem hash e muda se o ícone mudar.
    return redirect(staticfiles_storage.url('core/favicon.ico'))


def service_worker(request):
    """Service worker de rede apenas, para instalar sem guardar telas/dados pessoais."""
    response = HttpResponse(
        "self.addEventListener('fetch', (event) => {"
        " if (event.request.method !== 'GET') return;"
        " const url = new URL(event.request.url);"
        " if (url.origin === self.location.origin) {"
        " event.respondWith(fetch(event.request));"
        " }"
        "});",
        content_type='application/javascript; charset=utf-8',
    )
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache'
    return response
