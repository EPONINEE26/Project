from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Member",
            fields=[
                ("id", models.CharField(max_length=30, primary_key=True, serialize=False)),
                ("pw", models.CharField(max_length=100)),
                ("nickname", models.CharField(max_length=60)),
            ],
        ),
    ]
