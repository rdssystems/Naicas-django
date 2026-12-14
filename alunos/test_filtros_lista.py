from datetime import date
from unittest.mock import patch

from django.urls import reverse

from escolas.foco import CHAVE_SESSAO

from .models import Aluno
from .tests import BaseAlunosTestCase, criar_aluno, formatar


class FiltrosListaTests(BaseAlunosTestCase):
    def setUp(self):
        self.url = reverse('alunos:lista')
        Aluno.objects.filter(pk=self.aluno_a.pk).update(data_nascimento=date(2010, 5, 10), sexo='F')
        Aluno.objects.filter(pk=self.aluno_b.pk).update(data_nascimento=date(2010, 5, 10), sexo='M')
        self.client.force_login(self.diretor)

    @patch('alunos.views.timezone.localdate', return_value=date(2026, 5, 10))
    def test_combina_pesquisa_com_filtros_do_painel(self, hoje):
        resposta = self.client.get(self.url, {
            'q': 'Ana', 'idade_operador': 'eq', 'idade': 16,
            'mes_aniversario': 5, 'sexo': 'F', 'turno': 'MANHA', 'status': 'ATIVO',
        })
        self.assertEqual(list(resposta.context['alunos']), [self.aluno_a])
        self.assertContains(resposta, 'name="idade_operador"')
        self.assertContains(resposta, 'name="mes_aniversario"')
        resposta = self.client.get(self.url, {'q': 'Ana', 'idade_operador': 'lt', 'idade': 16})
        self.assertEqual(list(resposta.context['alunos']), [])

    def test_filtros_invalidos_mostram_erro_sem_resultados(self):
        for params in ({'idade': 'abc'}, {'sexo': 'X'}, {'mes_aniversario': '13'}, {'escola': 'abc'}):
            with self.subTest(params=params):
                resposta = self.client.get(self.url, params)
                self.assertContains(resposta, 'Revise os filtros indicados')
                self.assertEqual(list(resposta.context['alunos']), [])

    def test_busca_nome_e_cpf_apenas_do_atendido(self):
        alice = criar_aluno(self.escola_a, 101000001, 'Alice Silva')
        Aluno.objects.filter(pk=self.aluno_b.pk).update(nome_mae='Alice')
        resposta = self.client.get(self.url, {'q': 'alice'})
        self.assertEqual(list(resposta.context['alunos']), [alice])
        self.assertContains(resposta, 'Nome ou CPF do atendido')
        self.assertEqual(list(self.client.get(self.url, {'q': formatar(alice.cpf)}).context['alunos']), [alice])
        self.assertEqual(list(self.client.get(self.url, {'q': f'Alice {alice.cpf[:3]}'}).context['alunos']), [])

    def test_formulario_identifica_campos_e_associa_erros(self):
        resposta = self.client.get(self.url, {'q': 'Ana', 'idade': 'abc', 'classificacao': 'pendente'})
        for campo in ('busca-atendido', 'id_escola', 'filtro-turno', 'filtro-turma',
                      'filtro-status', 'id_sexo', 'id_idade_operador', 'id_idade', 'id_mes_aniversario'):
            self.assertContains(resposta, f'<label for="{campo}"')
        self.assertContains(resposta, 'aria-describedby="id_idade_error"')
        self.assertContains(resposta, 'id="id_idade_error"')
        self.assertContains(resposta, 'value="Ana"')
        self.assertContains(resposta, 'Filtro ativo: classificação pendente.')

        self.client.force_login(self.coord_a)
        resposta = self.client.get(self.url)
        self.assertNotContains(resposta, '<label for="id_escola"')

    def test_escopo_e_unidade_em_foco_nao_sao_ampliados(self):
        self.client.force_login(self.coord_a)
        resposta = self.client.get(self.url, {'escola': self.escola_b.pk, 'sexo': 'M'})
        self.assertEqual(list(resposta.context['alunos']), [])
        self.client.force_login(self.diretor)
        sessao = self.client.session
        sessao[CHAVE_SESSAO] = self.escola_a.pk
        sessao.save()
        resposta = self.client.get(self.url, {'escola': self.escola_b.pk, 'sexo': 'M'})
        self.assertEqual(list(resposta.context['alunos']), [])

    def test_paginacao_preserva_filtros_combinados(self):
        for i in range(25):
            criar_aluno(self.escola_a, 101000000 + i, f'Ana {i:02}')
        resposta = self.client.get(self.url, {'q': 'Ana', 'sexo': 'F', 'mes_aniversario': 5, 'page': 2})
        self.assertEqual(resposta.context['page_obj'].paginator.count, 26)
        self.assertContains(resposta, 'q=Ana&amp;sexo=F&amp;mes_aniversario=5&amp;page=1')

    def test_monitor_nao_acessa_lista(self):
        self.client.force_login(self.monitor)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_painel_permite_abrir_pesquisa_com_mesmos_filtros(self):
        resposta = self.client.get(reverse('dashboard:painel'), {'sexo': 'F', 'mes_aniversario': 5})
        self.assertContains(resposta, '/alunos/?sexo=F&amp;mes_aniversario=5&amp;status=ATIVO')
