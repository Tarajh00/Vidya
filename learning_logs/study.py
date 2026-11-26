"""Semester resource catalogue and per-learner revision progress."""
import json
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_safe

from django.db import transaction

from .lessons import BY_ID
from .models import ResourceProgress, RevisionEvent

SUBJECTS = {
    'ESC-301': 'Analog Electronic Circuits',
    'BSC-301': 'Calculus and Ordinary Differential Equations',
    'HSMC-01': 'Effective Technical Communication',
    'PCC-CS-301': 'Data Structures and Algorithms',
    'ESC-302': 'Digital Electronics',
}
RESOURCES = json.loads(Path(__file__).with_name('resources.json').read_text(encoding='utf-8'))
BY_KEY = {item['key']: item for item in RESOURCES}
NOTE_TYPES = ('Module notes', 'Handwritten notes', 'Textbook reading', 'Revision notes')
PAPER_TYPES = ('End Semester', 'Sessional 1', 'Sessional 2', 'Topic-wise PYQs')


def subject_url(code):
    slug = 'calculus-and-ordinary-differential-equations-bsc-301' if code == 'BSC-301' else code.lower()
    return f'https://unimob.in/i/ymca/{slug}'


def get_resource(key):
    try:
        return BY_KEY[key]
    except KeyError:
        raise Http404('Resource unavailable')


def revision_summary(user):
    done = Counter(BY_KEY[key]['code'] for key in ResourceProgress.objects.filter(
        user=user, status=ResourceProgress.Status.DONE
    ).values_list('resource_key', flat=True) if key in BY_KEY)
    totals = Counter(item['code'] for item in RESOURCES)
    return [{'code': code, 'name': name, 'done': done[code], 'total': totals[code]}
            for code, name in SUBJECTS.items()]


@require_safe
def catalogue(request, papers=False):
    kinds = PAPER_TYPES if papers else NOTE_TYPES
    code = request.GET.get('subject', '')
    kind = request.GET.get('kind', '')
    query = request.GET.get('q', '').strip()
    state = request.GET.get('status', '')
    if code not in SUBJECTS:
        code = ''
    if kind not in kinds:
        kind = ''
    statuses = {}
    if request.user.is_authenticated:
        statuses = dict(ResourceProgress.objects.filter(user=request.user).values_list('resource_key', 'status'))
    if not request.user.is_authenticated or state not in ('new', *ResourceProgress.Status.values):
        state = ''
    tab_items = [item for item in RESOURCES if item['kind'] in kinds]
    groups = []
    for subject, name in SUBJECTS.items():
        if code and subject != code:
            continue
        items = []
        for item in tab_items:
            if item['code'] != subject or (kind and item['kind'] != kind):
                continue
            status = statuses.get(item['key'], 'new')
            video = BY_ID.get(item.get('lesson'))
            terms = ' '.join((item['title'], name, subject, item['kind'], item['year'],
                              item.get('book', ''), video['topic'] if video else '')).casefold()
            if (state and state != status) or not all(word in terms for word in query.casefold().split()):
                continue
            items.append(dict(item, status=status, video=video))
        if papers:
            items.sort(key=lambda item: (PAPER_TYPES.index(item['kind']), -int(item['year'] or 0), item['title']))
        if items:
            groups.append({'code': subject, 'name': name, 'source': subject_url(subject), 'items': items})
    return render(request, 'learning_logs/catalogue.html', {
        'groups': groups, 'papers': papers, 'kinds': kinds, 'subjects': SUBJECTS.items(),
        'code': code, 'kind': kind, 'query': query, 'state': state, 'choices': ResourceProgress.Status.choices,
        'tab_count': len(tab_items), 'count': sum(len(g['items']) for g in groups),
        'has_notes': any(r['code'] == code and r['kind'] in NOTE_TYPES for r in RESOURCES),
    })


@require_safe
def resource_file(request, key, download=False):
    item = get_resource(key)
    path = settings.BASE_DIR / 'study_files' / (item.get('file_key', item['key']) + '.pdf')
    try:
        stream = path.open('rb')
    except FileNotFoundError:
        origin = 'https://vidya-journal-production.up.railway.app'
        if request.get_host().split(':')[0] == 'vidya-journal-production.up.railway.app':
            raise Http404('File unavailable')
        return redirect(origin + request.path)
    return FileResponse(stream, as_attachment=download, filename=path.name, content_type='application/pdf')


@login_required
@require_POST
@transaction.atomic
def set_progress(request, key):
    item = get_resource(key)
    state = request.POST.get('status')
    lookup = {'user': request.user, 'resource_key': key}
    if state not in ('new', *ResourceProgress.Status.values):
        return HttpResponseBadRequest('Unknown study status')
    changed = False
    if state == 'new':
        deleted, _ = ResourceProgress.objects.filter(**lookup).delete()
        changed = bool(deleted)
    else:
        record, created = ResourceProgress.objects.select_for_update().get_or_create(
            **lookup, defaults={'status': state})
        changed = created or record.status != state
        if changed and not created:
            record.status = state
            record.save(update_fields=['status'])
    if changed:
        RevisionEvent.objects.create(**lookup, status=state)
    name = 'study_material' if item['kind'] in NOTE_TYPES else 'pyqs'
    return redirect(reverse('learning_logs:' + name, query=request.GET) + '#results')

