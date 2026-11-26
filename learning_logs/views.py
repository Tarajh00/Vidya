from datetime import date, timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model, login
from django.db import transaction
from .demo import DEMO_HISTORY, seed_demo

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EntryForm, GoalForm, TopicForm
from .lessons import topic_lesson, topic_search
from .study import BY_KEY, revision_summary
from .models import Entry, RevisionEvent, StudyGoal, Topic


def owned_topics(user):
    return Topic.objects.filter(owner=user)


def notes(user):
    return Entry.objects.filter(topic__owner=user).select_related('topic').order_by('-date_added', '-pk')


def activity(user, days=7, metric='entries'):
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = (notes(user).filter(date_added__date__range=(start, today)).order_by()
            .annotate(day=TruncDate('date_added')).values('day').annotate(total=Count('pk'), minutes=Sum('minutes')))
    totals = {row['day']: row['total'] for row in rows}
    minutes = {row['day']: row['minutes'] or 0 for row in rows}
    return chart_context(today, start, days, metric, totals, minutes)


def chart_context(today, start, days, metric, totals, minutes):
    chart_values = minutes if metric == 'minutes' else totals
    ceiling = max(1, max(chart_values.values(), default=0))
    bars = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        count = chart_values.get(day, 0)
        bars.append({'day': day, 'count': count, 'height': round(100 * count / ceiling),
                     'label': days == 7 or offset in (0, 7, 14, 21, 29)})
    return {'bars': bars, 'days': days, 'start': start, 'today': today,
            'metric': metric, 'total_minutes': sum(minutes.values()), 'period_total': sum(totals.values()), 'active_days': len(totals), 'ceiling': ceiling}


@require_POST
@transaction.atomic
def start_demo(request):
    if not request.user.is_authenticated:
        user = get_user_model().objects.create_user(username='demo_' + uuid4().hex, first_name='Demo learner')
        seed_demo(user)
        login(request, user)
    page = request.POST.get('page', 'index')
    if page not in ('topics', 'journal', 'growth', 'index'):
        page = 'index'
    return redirect('learning_logs:' + page)


def index(request):
    context = {}
    if request.user.is_authenticated:
        context = activity(request.user)
        context['recent'] = notes(request.user)[:3]
    else:
        today = timezone.localdate()
        totals = {}
        for records in DEMO_HISTORY.values():
            for offset, _ in records:
                if offset < 7:
                    day = today - timedelta(days=offset)
                    totals[day] = totals.get(day, 0) + 1
        context = chart_context(today, today - timedelta(days=6), 7, 'entries', totals, {})
    return render(request, 'learning_logs/index.html', context)


@login_required
def topics(request):
    query = request.GET.get('q', '').strip()
    items = owned_topics(request.user).filter(text__icontains=query).annotate(total=Count('entry')).order_by('text', 'pk')
    lanes = [{'code': code, 'label': label, 'items': []} for code, label in Topic.Stage.choices]
    by_stage = {lane['code']: lane['items'] for lane in lanes}
    for item in items:
        item.video = topic_lesson(item)
        item.video_search = topic_search(item)
        by_stage[item.stage].append(item)
    return render(request, 'learning_logs/topics.html', {'lanes': lanes, 'query': query, 'choices': Topic.Stage.choices})


@login_required
@require_POST
def move_topic(request, topic_id):
    item = get_object_or_404(owned_topics(request.user), pk=topic_id)
    stage = request.POST.get('stage')
    if stage in Topic.Stage.values:
        item.stage = stage
        item.save(update_fields=['stage'])
    return redirect('learning_logs:topics')


@login_required
def topic(request, topic_id):
    item = get_object_or_404(owned_topics(request.user), pk=topic_id)
    return render(request, 'learning_logs/topic.html', {'item': item, 'entries': notes(request.user).filter(topic=item),
                  'video': topic_lesson(item), 'video_search': topic_search(item)})


@login_required
def save_topic(request, topic_id=None):
    item = get_object_or_404(owned_topics(request.user), pk=topic_id) if topic_id else Topic(owner=request.user)
    form = TopicForm(request.POST if request.method == 'POST' else None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('learning_logs:topic', topic_id=item.pk)
    return render(request, 'learning_logs/form.html', {'form': form, 'heading': 'Edit topic' if topic_id else 'New topic'})


@login_required
def journal(request):
    items = owned_topics(request.user).order_by('text')
    selected = request.GET.get('topic', '')
    entries = notes(request.user)
    if selected:
        item = get_object_or_404(items, pk=selected) if selected.isdecimal() else None
        entries = entries.filter(topic=item)
    query = request.GET.get('q', '').strip()
    if query:
        entries = entries.filter(Q(text__icontains=query) | Q(topic__text__icontains=query))
    return render(request, 'learning_logs/journal.html', {
        'entries': entries, 'items': items, 'selected': selected, 'query': query,
    })


@login_required
def save_entry(request, topic_id=None, entry_id=None):
    entry = get_object_or_404(notes(request.user), pk=entry_id) if entry_id else Entry()
    fixed_topic = entry.topic if entry_id else None
    if topic_id:
        fixed_topic = get_object_or_404(owned_topics(request.user), pk=topic_id)
    form = EntryForm(request.POST if request.method == 'POST' else None, instance=entry)
    form.fields['topic'].queryset = owned_topics(request.user).order_by('text')
    if fixed_topic:
        form.initial['topic'] = fixed_topic.pk
        form.fields['topic'].disabled = True
    if request.method == 'POST' and form.is_valid():
        form.save()
        if fixed_topic:
            return redirect('learning_logs:topic', topic_id=fixed_topic.pk)
        return redirect('learning_logs:journal')
    return render(request, 'learning_logs/form.html', {'form': form, 'heading': 'Edit entry' if entry_id else 'New journal entry',
                  'needs_topic': not form.fields['topic'].queryset.exists()})


@login_required
def growth(request):
    days = 30 if request.GET.get('days') == '30' else 7
    context = activity(request.user, days, 'minutes' if request.GET.get('metric') == 'minutes' else 'entries')
    start, today = context['start'], context['today']
    previous = notes(request.user).filter(
        date_added__date__range=(start - timedelta(days=days), start - timedelta(days=1))
    ).aggregate(entries=Count('pk'), minutes=Sum('minutes'))
    context['entry_change'] = context['period_total'] - previous['entries']
    context['minute_change'] = context['total_minutes'] - (previous['minutes'] or 0)
    context['breakdown'] = (
        owned_topics(request.user).filter(entry__date_added__date__range=(start, today))
        .annotate(total=Count('entry'), minutes=Sum('entry__minutes'))
        .order_by('-minutes', '-total', 'text')
    )
    goal = StudyGoal.objects.filter(user=request.user).first()
    form = GoalForm(request.POST if request.method == 'POST' else None,
                    initial={'weekly_minutes': goal.weekly_minutes} if goal else None)
    if request.method == 'POST' and form.is_valid():
        StudyGoal.objects.update_or_create(user=request.user, defaults=form.cleaned_data)
        return redirect(request.get_full_path())
    week = context['total_minutes'] if days == 7 else (
        notes(request.user).filter(date_added__date__range=(today - timedelta(days=6), today))
        .aggregate(total=Sum('minutes'))['total'] or 0
    )
    context.update(goal_form=form, goal=goal, week_minutes=week,
                   subjects=revision_summary(request.user))
    return render(request, 'learning_logs/growth.html', context)


@login_required
@require_POST
def deletEntry(request, entry_id):
    entry = get_object_or_404(notes(request.user), pk=entry_id)
    topic_id = entry.topic_id
    entry.delete()
    return redirect('learning_logs:topic', topic_id=topic_id)


@login_required
@require_POST
def deleteTopic(request, topic_id):
    get_object_or_404(owned_topics(request.user), pk=topic_id).delete()
    return redirect('learning_logs:topics')


@login_required
def daily_growth(request):
    today = timezone.localdate()
    raw = request.GET.get('date')
    lower = date(1900, 1, 1)
    error = ''
    try:
        day = date.fromisoformat(raw) if raw else today
        if not lower <= day <= today:
            raise ValueError
    except ValueError:
        day = today
        error = 'Choose a past date or today. Showing today.'
    entries = list(notes(request.user).filter(date_added__date=day))
    revisions = []
    events = RevisionEvent.objects.filter(user=request.user, recorded_at__date=day).order_by('-recorded_at', '-pk')
    for event in events:
        item = BY_KEY.get(event.resource_key)
        if item:
            revisions.append({'title': item['title'], 'code': item['code'],
                              'time': event.recorded_at, 'status': event.get_status_display()})
    return render(request, 'learning_logs/day.html', {
        'day': day, 'today': today, 'previous': day - timedelta(days=1) if day > lower else None,
        'next': day + timedelta(days=1) if day < today else None, 'date_error': error,
        'entries': entries, 'minutes': sum(e.minutes or 0 for e in entries),
        'topics_count': len({e.topic_id for e in entries}), 'revisions': revisions,
    })
