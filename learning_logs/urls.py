from django.urls import path
from . import study, views

app_name = 'learning_logs'
urlpatterns = [
    path('growth/day/', views.daily_growth, name='daily_growth'),
    path('study-material/', study.catalogue, name='study_material'),
    path('pyqs/', study.catalogue, {'papers': True}, name='pyqs'),
    path('resources/<slug:key>/view/', study.resource_file, name='resource_view'),
    path('resources/<slug:key>/download/', study.resource_file, {'download': True}, name='resource_download'),
    path('resources/<slug:key>/progress/', study.set_progress, name='set_progress'),

    path('', views.index),
    path('Home/', views.index, name='index'),
    path('topic/<int:topic_id>/move/', views.move_topic, name='move_topic'),
    path('demo/', views.start_demo, name='start_demo'),
    path('topics/', views.topics, name='topics'),
    path('topic/<int:topic_id>/', views.topic, name='topic'),
    path('newTopics/', views.save_topic, name='newTopics'),
    path('topic/<int:topic_id>/edit/', views.save_topic, name='editTopic'),
    path('journal/', views.journal, name='journal'),
    path('journal/new/', views.save_entry, name='compose'),
    path('newEntry/<int:topic_id>', views.save_entry, name='newEntry'),
    path('editEntry/<int:entry_id>', views.save_entry, name='editEntry'),
    path('deleteEntry/<int:entry_id>', views.deletEntry, name='deletEntry'),
    path('deleteTopic/<int:topic_id>', views.deleteTopic, name='deleteTopic'),
    path('growth/', views.growth, name='growth'),
]
