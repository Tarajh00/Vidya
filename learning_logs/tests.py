from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Entry, Topic


class WorkspaceTests(TestCase):
    def setUp(self):
        self.learner = get_user_model().objects.create_user('learner')
        self.client.force_login(self.learner)
        self.topic = Topic.objects.create(owner=self.learner, text='Data Structures')

    def test_presentation_flow(self):
        for url in ('/Home/', '/topics/', '/journal/', '/growth/', '/journal/new/'):
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post('/journal/new/', {'topic': self.topic.pk, 'text': 'Inorder visits the left subtree first.'})
        self.assertContains(self.client.get('/journal/'), 'left subtree')
        graph = self.client.get('/growth/')
        self.assertEqual(graph.context['bars'][-1]['count'], 1)
        entry = Entry.objects.get()
        Entry.objects.filter(pk=entry.pk).update(date_added=timezone.now()-timedelta(days=15))
        self.assertEqual(self.client.get('/growth/').context['period_total'], 0)
        self.assertEqual(self.client.get('/growth/?days=30').context['period_total'], 1)
        self.client.post(reverse('learning_logs:editEntry', args=[entry.pk]), {'text': 'Revised'})
        entry.refresh_from_db()
        self.assertEqual(entry.text, 'Revised')
        self.client.post(reverse('learning_logs:editTopic', args=[self.topic.pk]), {'text': 'Trees'})
        self.assertContains(self.client.get('/topics/?q=tree'), 'Trees')
        self.client.post(reverse('learning_logs:deletEntry', args=[entry.pk]))
        self.assertFalse(Entry.objects.exists())

    def test_entries_stay_with_owner(self):
        other = get_user_model().objects.create_user('other')
        private = Topic.objects.create(owner=other, text='Private')
        entry = Entry.objects.create(topic=private, text='Private entry')
        for name, pk in [('deleteTopic', private.pk), ('newEntry', private.pk), ('deletEntry', entry.pk)]:
            self.assertEqual(self.client.post(reverse('learning_logs:'+name, args=[pk])).status_code, 404)
        self.client.post('/journal/new/', {'topic': private.pk, 'text': 'new'})
        self.assertEqual(Entry.objects.count(), 1)
        self.assertNotContains(self.client.get('/journal/'), 'Private entry')
        self.assertEqual(self.client.get('/growth/').context['period_total'], 0)
