from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Entry, ResourceProgress, StudyGoal, Topic
from .study import RESOURCES


class SemesterWorkspaceTests(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user('student')
        self.other = get_user_model().objects.create_user('classmate')
        self.key = RESOURCES[0]['key']
        self.change = reverse('learning_logs:set_progress', args=[self.key])

    def test_public_library_and_filtering(self):
        self.assertContains(self.client.get('/pyqs/'), 'class="resource"', count=23)
        self.assertContains(self.client.get('/study-material/'), 'class="resource"', count=sum(r['kind'] in ('Module notes','Handwritten notes','Revision notes','Textbook reading') for r in RESOURCES))
        self.assertContains(self.client.get('/study-material/?subject=ESC-302'), 'Karnaugh maps')
        self.assertContains(self.client.get('/pyqs/?subject=ESC-301&kind=Sessional+2'), 'class="resource"', count=3)
        self.assertContains(self.client.get('/study-material/?q=MOSFET'), 'class="resource"', count=2)
        self.assertEqual(self.client.post(self.change, {'status':'done'}).status_code, 302)
        self.assertFalse(ResourceProgress.objects.exists())

    def test_progress_survives_reload_and_is_personal(self):
        self.client.force_login(self.student)
        self.client.post(self.change, {'status': 'studying'})
        self.client.post(self.change, {'status': 'done'})
        self.assertContains(self.client.get('/study-material/?status=done'), 'class="resource"', count=1)
        self.assertEqual(self.client.get('/growth/').context['subjects'][1]['done'], 1)
        self.client.force_login(self.other)
        self.assertContains(self.client.get('/study-material/?status=done'), 'No matching resources')
        self.assertEqual(self.client.get('/growth/').context['subjects'][1]['done'], 0)
        self.client.force_login(self.student)
        self.client.post(self.change, {'status': 'new'})
        self.assertFalse(ResourceProgress.objects.exists())

    def test_goals_journal_search_and_missing_minutes(self):
        topic = Topic.objects.create(owner=self.student, text='Trees')
        Entry.objects.create(topic=topic, text='Rotation practice', minutes=25)
        Entry.objects.create(topic=topic, text='Traversal')
        self.client.force_login(self.student)
        self.client.post('/growth/?days=30', {'weekly_minutes': 60})
        ctx = self.client.get('/growth/?days=30').context
        self.assertEqual((ctx['week_minutes'], ctx['goal'].weekly_minutes), (25, 60))
        self.assertEqual((ctx['minute_change'], ctx['entry_change']), (25, 2))
        self.client.post('/growth/', {'weekly_minutes': 0})
        self.assertEqual(StudyGoal.objects.get().weekly_minutes, 60)
        page = self.client.get('/journal/?q=rotation')
        self.assertContains(page, 'Rotation practice')
        self.assertNotContains(page, 'Traversal')
        self.client.force_login(self.other)
        self.assertIsNone(self.client.get('/growth/').context['goal'])
