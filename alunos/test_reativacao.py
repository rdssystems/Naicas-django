from django.test import Client
from django.urls import reverse
from django.utils import timezone

from escolas.foco import CHAVE_SESSAO
from frequencia.models import ChamadaGeral
from .models import Aluno, Ocorrencia
from .tests import BaseAlunosTestCase


class ReativacaoTests(BaseAlunosTestCase):
    def setUp(self):
        Aluno.objects.filter(pk=self.aluno_a.pk).update(status=Aluno.Status.INATIVO)
        self.url = reverse('alunos:reativar', args=[self.aluno_a.pk])
        self.ficha = reverse('alunos:detalhe', args=[self.aluno_a.pk])

    def test_diretor_reativa_preserva_dados_e_repeticao(self):
        ocorrencia = Ocorrencia.objects.create(aluno=self.aluno_a, autor=self.diretor, descricao='Preservar')
        chamada = ChamadaGeral.objects.create(aluno=self.aluno_a, escola=self.escola_a,
            data=timezone.localdate(), status_presenca='P')
        antes = Aluno.objects.values().get(pk=self.aluno_a.pk)
        self.client.force_login(self.diretor)
        self.assertContains(self.client.get(self.ficha), 'Reativar atendido')
        self.assertRedirects(self.client.post(self.url), self.ficha)
        depois = Aluno.objects.values().get(pk=self.aluno_a.pk)
        self.assertEqual(depois['status'], Aluno.Status.ATIVO)
        for campo in antes.keys() - {'status', 'atualizado_em'}:
            self.assertEqual(antes[campo], depois[campo], campo)
        self.assertTrue(Ocorrencia.objects.filter(pk=ocorrencia.pk).exists())
        self.assertEqual(ChamadaGeral.objects.get(pk=chamada.pk).status_presenca, 'P')
        self.assertEqual(self.aluno_a.endereco.cidade, 'Recife')
        self.assertNotContains(self.client.get(self.ficha), 'Reativar atendido')
        self.client.post(self.url)
        self.assertEqual(Aluno.objects.values().get(pk=self.aluno_a.pk), depois)
        self.assertTrue(Aluno.objects.ativos().filter(pk=self.aluno_a.pk).exists())

    def test_coordenadores_monitor_e_anonimo_nao_reativam(self):
        self.assertEqual(self.client.post(self.url).status_code, 302)
        for user in (self.coord_a, self.coord_b, self.monitor):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.url).status_code, 403)
        self.client.force_login(self.coord_a)
        self.assertNotContains(self.client.get(self.ficha), 'Reativar atendido')
        self.aluno_a.refresh_from_db()
        self.assertEqual(self.aluno_a.status, Aluno.Status.INATIVO)

    def test_foco_do_diretor_restringe_reativacao(self):
        self.client.force_login(self.diretor)
        sessao = self.client.session
        sessao[CHAVE_SESSAO] = self.escola_b.pk
        sessao.save()
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.aluno_a.refresh_from_db()
        self.assertEqual(self.aluno_a.status, Aluno.Status.INATIVO)
        sessao[CHAVE_SESSAO] = self.escola_a.pk
        sessao.save()
        self.assertRedirects(self.client.post(self.url), self.ficha)

    def test_exige_post_e_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.diretor)
        self.assertEqual(cliente.get(self.url).status_code, 405)
        self.assertEqual(cliente.post(self.url).status_code, 403)
        self.aluno_a.refresh_from_db()
        self.assertEqual(self.aluno_a.status, Aluno.Status.INATIVO)
        cliente.get(self.ficha)
        token = cliente.cookies['csrftoken'].value
        self.assertEqual(cliente.post(self.url, {'csrfmiddlewaretoken': token}).status_code, 302)
