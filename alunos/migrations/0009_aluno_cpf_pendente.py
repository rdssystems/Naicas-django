from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):
    dependencies = [('alunos', '0008_atendidos_e_inativacao')]

    operations = [
        migrations.AlterField(
            model_name='aluno', name='cpf',
            field=models.CharField('CPF', max_length=11, unique=True, null=True,
                                   blank=True, validators=[core.validators.validar_cpf]),
        ),
    ]
