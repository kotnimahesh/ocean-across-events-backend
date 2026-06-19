# Migration to add reminder_sent field to Enrollment

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0002_enrollment'),
    ]

    operations = [
        migrations.AddField(
            model_name='enrollment',
            name='reminder_sent',
            field=models.BooleanField(default=False),
        ),
    ]
