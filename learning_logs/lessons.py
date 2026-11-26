import json
import re
from pathlib import Path
from urllib.parse import urlencode

LESSONS = json.loads(Path(__file__).with_name('lessons.json').read_text(encoding='utf-8'))
BY_ID = {lesson['id']: lesson for lesson in LESSONS}


def normalise(text):
    return ' ' + ' '.join(re.findall(r'[a-z0-9+]+', text.casefold())) + ' '


def topic_lesson(topic):
    if topic.lesson_id in BY_ID:
        return BY_ID[topic.lesson_id]
    title = normalise(topic.text)
    matches = [(len(alias), item) for item in LESSONS for alias in item['aliases']
               if normalise(alias) in title]
    if matches:
        return max(matches, key=lambda match: match[0])[1]
    return None


def topic_search(topic):
    return 'https://www.youtube.com/results?' + urlencode({'search_query': topic.text + ' tutorial Hindi English'})
