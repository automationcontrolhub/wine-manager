from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('winery', '0007_ordine_pacco_spedito'),
    ]

    operations = [
        migrations.AddField(
            model_name='agente',
            name='codice',
            field=models.CharField(default='', help_text='Codice numerico, es. 001', max_length=10),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='agente',
            name='regione',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
        migrations.AddField(
            model_name='agente',
            name='provincia',
            field=models.CharField(blank=True, default='',
                                    help_text='Una o più province, separate da virgola', max_length=200),
        ),
        migrations.RemoveField(model_name='agente', name='nome'),
        migrations.RemoveField(model_name='agente', name='telefono'),
        migrations.RemoveField(model_name='agente', name='email'),
        migrations.RemoveField(model_name='agente', name='note'),
        migrations.AlterModelOptions(
            name='agente',
            options={'ordering': ['codice'], 'verbose_name_plural': 'Agenti'},
        ),
    ]
