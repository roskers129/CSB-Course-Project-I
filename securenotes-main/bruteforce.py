import requests

session = requests.Session()

session.get('http://127.0.0.1:8000/login/')
csrftoken = session.cookies['csrftoken']

for i in range(20):
    r = session.post('http://127.0.0.1:8000/login/', 
                     data={
                         'username': 'alice',
                         'password': f'guess{i}',
                         'csrfmiddlewaretoken': csrftoken
                     },
                     headers={'Referer': 'http://127.0.0.1:8000/login/'})
    print(f"Attempt {i}: {r.status_code}")