import urllib.request, json
data = json.loads(urllib.request.urlopen('http://127.0.0.1:5000/api/calendar-events').read())['events']
print([e['status'] for e in data[:10]])
