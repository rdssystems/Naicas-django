from django.urls import reverse

from .forms import AlunoForm
from .models import Aluno
from .tests import BaseAlunosTestCase, gerar_cpf


class CPFPendenteTests(BaseAlunosTestCase):
    def dados(self, cpf):
        return {
            'escola': self.escola_a.pk, 'turno': 'MANHA', 'turma': 'A',
            'cpf': cpf, 'nome': 'Atendida sem documento', 'nome_mae': 'Mãe',
            'data_nascimento': '2015-05-10', 'sexo': 'F', 'naturalidade': 'Recife/PE',
            'nis': '', 'nome_escola': 'EM Teste', 'ano_escolar': 'EF5',
        }

    def test_ficha_legada_sem_cpf_e_visivel_mas_pendente(self):
        Aluno.objects.filter(pk=self.aluno_a.pk).update(cpf=None)
        self.aluno_a.refresh_from_db()
        self.aluno_a.full_clean()
        self.assertFalse(self.aluno_a.cadastro_completo)
        self.client.force_login(self.diretor)
        self.assertContains(self.client.get(reverse('alunos:detalhe', args=[self.aluno_a.pk])),
                            'CPF Pendente')
        self.assertContains(self.client.get(reverse('alunos:lista')), 'Pendente')

    def test_cadastro_comum_ainda_exige_cpf_e_rejeita_invalido(self):
        self.assertIn('cpf', AlunoForm(self.dados(''), user=self.diretor).errors)
        self.assertIn('cpf', AlunoForm(self.dados('12345678900'), user=self.diretor).errors)

    def test_edicao_pode_manter_pendencia_ou_informar_cpf_validado(self):
        Aluno.objects.filter(pk=self.aluno_a.pk).update(cpf=None)
        self.aluno_a.refresh_from_db()
        form = AlunoForm(self.dados(''), instance=self.aluno_a, user=self.diretor)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().cpf)
        form = AlunoForm(self.dados(self.aluno_b.cpf), instance=self.aluno_a, user=self.diretor)
        self.assertIn('cpf', form.errors)
        novo_cpf = gerar_cpf(300000009)
        form = AlunoForm(self.dados(novo_cpf), instance=self.aluno_a, user=self.diretor)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().cpf, novo_cpf)

    def test_varias_fichas_podem_ter_cpf_pendente(self):
        Aluno.objects.filter(pk__in=[self.aluno_a.pk, self.aluno_b.pk]).update(cpf=None)
        self.assertEqual(Aluno.objects.filter(cpf__isnull=True).count(), 2)
