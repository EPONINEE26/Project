from django.db import models
from member.models import Member


class Growth(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    day = models.CharField(max_length=200, blank=True)
    feeding = models.CharField(max_length=200, blank=True)
    sleep = models.CharField(max_length=200, blank=True)
    diaper = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)


class Album(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    day = models.CharField(max_length=200, blank=True)
    title = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)


class Food(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    day = models.CharField(max_length=200, blank=True)
    food = models.CharField(max_length=200, blank=True)
    reaction = models.CharField(max_length=200, blank=True)


class Schedule(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    day = models.CharField(max_length=200, blank=True)
    title = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)


class Status(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    day = models.CharField(max_length=200, blank=True)
    sleep = models.CharField(max_length=200, blank=True)
    mood = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)


class Plan(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    feeding = models.CharField(max_length=200, blank=True)
    sleep = models.CharField(max_length=200, blank=True)
    diaper = models.CharField(max_length=200, blank=True)


class Inquiry(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, blank=True)
    body = models.CharField(max_length=200, blank=True)


class FamilyNote(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)

class Topic(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    body = models.TextField()

class Reply(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    body = models.TextField()
