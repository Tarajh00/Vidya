from datetime import timedelta
from django.utils import timezone
from .models import Entry, ResourceProgress, StudyGoal, Topic
from .study import NOTE_TYPES, RESOURCES


DEMO_HISTORY = {
    'Data Structures': [(12, 'Compared stacks and queues.'), (6, 'Traced an inorder traversal on paper.'),
                            (3, 'Practised deleting a BST node with two children.'), (1, 'Solved an AVL left-right rotation.')],
    'Analog Electronics': [(5, 'Drew the inverting amplifier circuit.'), (3, 'Calculated gain from the resistor ratio.'),
                              (0, 'Sketched the output of an op-amp integrator.')],
    'Engineering Mathematics': [(9, 'Reviewed definite integrals.'), (1, 'Checked my integration by parts solution.')]
}



def seed_demo(user):
    now = timezone.now()
    for idx, (title, records) in enumerate(DEMO_HISTORY.items()):
        topic = Topic.objects.create(owner=user, text=title, stage=(Topic.Stage.STUDYING, Topic.Stage.REVIEW, Topic.Stage.STUDYING)[idx])
        Topic.objects.filter(pk=topic.pk).update(date_added=now-timedelta(days=max(day for day, _ in records)))
        for days, note in records:
            entry = Entry.objects.create(topic=topic, text=note, minutes=20 + days % 4 * 10)
            Entry.objects.filter(pk=entry.pk).update(date_added=now-timedelta(days=days))

    StudyGoal.objects.create(user=user, weekly_minutes=240)
    # Give the class demo a few examples on both shelves.
    sample = []
    for code in ('ESC-301', 'BSC-301', 'PCC-CS-301'):
        items = [item for item in RESOURCES if item['code'] == code]
        first_paper = next(item for item in items if item['kind'] not in NOTE_TYPES)
        sample.append(ResourceProgress(user=user, resource_key=first_paper['key'],
                                       status=ResourceProgress.Status.STUDYING))
        for item in [r for r in items if r['kind'] == 'Module notes'][:2]:
            sample.append(ResourceProgress(user=user, resource_key=item['key'],
                                           status=ResourceProgress.Status.DONE))
    ResourceProgress.objects.bulk_create(sample)
