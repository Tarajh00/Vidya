def sidebar_data(request):
    match = request.resolver_match
    name = match.url_name if match else ''
    sections = {'daily_growth': 'growth', '': 'index', 'topic': 'topics', 'newTopics': 'topics', 'editTopic': 'topics',
                'newEntry': 'journal', 'compose': 'journal', 'editEntry': 'journal'}
    return {'section': sections.get(name, name or 'index')}
