from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Entry, RevisionEvent, Topic
from .study import RESOURCES


class DailyStudyTests(TestCase):
    def setUp(self):
        self.me = get_user_model().objects.create_user('reader')
        self.client.force_login(self.me)

    def test_events_are_personal_and_only_record_transitions(self):
        key = RESOURCES[0]['key']
        path = reverse('learning_logs:set_progress', args=[key])
        for state in ('new', 'studying', 'studying', 'done', 'new', 'new'):
            self.client.post(path, {'status': state})
        self.assertEqual(RevisionEvent.objects.count(), 3)
        self.assertEqual(len(self.client.get('/growth/day/').context['revisions']), 3)
        self.client.force_login(get_user_model().objects.create_user('second'))
        self.assertFalse(self.client.get('/growth/day/').context['revisions'])

    def test_daily_sessions_and_legacy_topic_matching(self):
        topic = Topic.objects.create(owner=self.me, text='AVL rotations')
        entry = Entry.objects.create(topic=topic, text='Practised left-right rotation', minutes=35)
        yesterday = timezone.now() - timedelta(days=1)
        Entry.objects.filter(pk=entry.pk).update(date_added=yesterday)
        self.assertEqual(self.client.get('/growth/day/').context['minutes'], 0)
        day = self.client.get('/growth/day/', {'date':timezone.localdate(yesterday).isoformat()})
        self.assertEqual(day.context['minutes'], 35)
        self.assertContains(day, entry.text)
        self.assertContains(self.client.get('/topics/'), 'vEZ3-bdPdUQ')
        self.assertContains(self.client.get('/growth/day/?date=bad'), 'Showing today')
        self.assertContains(self.client.get('/growth/day/?date=2999-01-01'), 'Showing today')

    def test_lesson_selection_and_unknown_topic(self):
        topic = Topic.objects.create(owner=self.me, text='My personal project')
        url = reverse('learning_logs:topic', args=[topic.pk])
        self.assertContains(self.client.get(url), 'Search YouTube for this topic')
        self.client.post(reverse('learning_logs:editTopic', args=[topic.pk]),
                         {'text':topic.text, 'lesson_id':'W5q0xgxmRd8'})
        self.assertContains(self.client.get(url), 'youtube.com/watch?v=W5q0xgxmRd8')
