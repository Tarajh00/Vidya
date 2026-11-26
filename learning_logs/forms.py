from django import forms
from .models import Entry, Topic


class GoalForm(forms.Form):
    weekly_minutes = forms.IntegerField(min_value=1, max_value=10080, label="Weekly target in minutes")


from .lessons import LESSONS


class TopicForm(forms.ModelForm):
    lesson_id = forms.ChoiceField(
        label='YouTube lesson', required=False,
        choices=[('', 'Match automatically')] + [
            (v['id'], v['topic'] + ' · ' + v['language']) for v in sorted(LESSONS, key=lambda v: v['topic'])
        ],
    )

    class Meta:
        model = Topic
        fields = ['text', 'lesson_id']
        labels = {'text': 'Topic name'}
        widgets = {'text': forms.TextInput(attrs={'placeholder': 'e.g. Data Structures'})}


class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ['topic', 'text', 'minutes']
        labels = {'text': 'What did you learn?', 'minutes': 'Study time in minutes (optional)'}
        widgets = {'text': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Record a concept, a question, or something you solved today.'})}
