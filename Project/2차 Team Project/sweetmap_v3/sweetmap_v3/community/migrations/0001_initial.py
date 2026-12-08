from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='Post',fields=[('id',models.AutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('category',models.CharField(max_length=30)),('title',models.CharField(max_length=150)),('content',models.TextField()),('created',models.DateTimeField(auto_now_add=True)),('author',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),migrations.CreateModel(name='Comment',fields=[('id',models.AutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('content',models.TextField()),('created',models.DateTimeField(auto_now_add=True)),('author',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('post',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='community.post'))])]
