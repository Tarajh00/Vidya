from django.db import models
from django.contrib.auth.models import User


# Create your models here.
class Topic(models.Model):
    '''A topic the user is learning about.'''
    class Stage(models.TextChoices):
        PLANNED = 'planned', 'To study'
        STUDYING = 'studying', 'In progress'
        REVIEW = 'review', 'Ready to revise'

    stage = models.CharField(max_length=12, choices=Stage.choices, default=Stage.STUDYING)
    lesson_id = models.CharField(max_length=11, blank=True)
    text = models.CharField(max_length=200)
    date_added = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(User,on_delete=models.CASCADE)

    def __str__(self):
        '''Return a string representation of the model'''
        return self.text
    
#Creating Entry class for storing entries regarding topics
class Entry(models.Model):
    '''A entry where user can write about topic'''
    topic = models.ForeignKey(Topic,on_delete=models.CASCADE)
    minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = 'entries'

    def __str__(self):
        '''Diplaying the text of topic'''
        return self.text[:50] + "..."


class ResourceProgress(models.Model):
    class Status(models.TextChoices):
        STUDYING = 'studying', 'In progress'
        DONE = 'done', 'Completed'

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resource_key = models.SlugField(max_length=180)
    status = models.CharField(max_length=12, choices=Status.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'resource_key'], name='unique_learner_resource')
        ]


class StudyGoal(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    weekly_minutes = models.PositiveSmallIntegerField()


class RevisionEvent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resource_key = models.SlugField(max_length=180)
    status = models.CharField(max_length=12, choices=[('new', 'Not started'), *ResourceProgress.Status.choices])
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['user', 'recorded_at'])]
