from django.db import models


class Member(models.Model):
    id = models.CharField(max_length=30, primary_key=True)
    pw = models.CharField(max_length=100)
    nickname = models.CharField(max_length=60)
