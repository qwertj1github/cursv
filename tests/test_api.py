from datetime import datetime, timedelta
import pytest
from fastapi.testclient import TestClient
from app import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'test.db'))
    return TestClient(app)

@pytest.fixture
def data():
    return dict(title='Гончарное дело',description='Лепка',category='Творчество',date=(datetime.now()+timedelta(days=2)).isoformat(),price=1000,capacity=1)

def test_crud(client,data):
    r=client.post('/masterclasses',json=data); assert r.status_code==201
    id=r.json()['id']; assert client.get('/masterclasses').json()[0]['id']==id
    assert client.put(f'/masterclasses/{id}',json={**data,'title':'Новое'}).json()['title']=='Новое'
    assert client.delete(f'/masterclasses/{id}').status_code==204
    assert client.get(f'/masterclasses/{id}').status_code==404

def test_booking(client,data):
    id=client.post('/masterclasses',json=data).json()['id']
    b=dict(masterclass_id=id,name='Test',email='test@example.com')
    r=client.post('/bookings',json=b); assert r.status_code==201
    assert client.get(f'/masterclasses/{id}').json()['available']==0
    assert client.post('/bookings',json=b).status_code==409
    assert client.post('/bookings',json={**b,'email':'other@example.com'}).status_code==409
    assert client.delete('/bookings/'+str(r.json()['id'])).status_code==204
    assert client.get(f'/masterclasses/{id}').json()['available']==1

def test_validation(client,data):
    assert client.post('/masterclasses',json={**data,'price':-1}).status_code==422
    assert client.post('/masterclasses',json={**data,'date':'2000-01-01T12:00:00'}).status_code==400
    assert client.post('/bookings',json=dict(masterclass_id=999,name='A',email='a@example.com')).status_code==404

def test_capacity_and_cascade(client,data):
    id=client.post('/masterclasses',json={**data,'capacity':2}).json()['id']
    for i in range(2):
        assert client.post('/bookings',json=dict(masterclass_id=id,name='A',email=f'a{i}@example.com')).status_code==201
    assert client.put(f'/masterclasses/{id}',json=data).status_code==409
    assert client.delete(f'/masterclasses/{id}').status_code==204
    assert client.get('/bookings').json()==[]

def test_covers(client, data):
    from PIL import Image
    import base64, io
    buffer = io.BytesIO()
    Image.new('RGB',(20,10),'red').save(buffer,format='JPEG')
    photo = 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode()
    item = client.post('/masterclasses',json={**data,'cover':photo}).json()
    url = '/masterclasses/' + str(item['id'])
    assert client.get(url).json()['cover'] == photo
    assert client.put(url,json=data).json()['cover'] == photo
    for index in '0123':
        assert client.put(url,json={**data,'cover':index}).json()['cover'] == index
    for bad in ['4','data:image/jpeg;base64,YWJj']:
        assert client.put(url,json={**data,'cover':bad}).status_code == 422
    assert client.get(url).json()['cover'] == '3'

def test_old_db(client):
    import sqlite3, os
    with sqlite3.connect(os.environ['DB_PATH']) as conn:
        conn.execute('CREATE TABLE masterclasses(id INTEGER PRIMARY KEY,title TEXT,description TEXT,category TEXT,date TEXT,price INTEGER,capacity INTEGER)')
        conn.execute("INSERT INTO masterclasses VALUES(1,'Лепка','Описание','Глина','2099-01-01',500,5)")
    item = client.get('/masterclasses/1').json()
    assert item['cover'] is None and item['title'] == 'Лепка'
def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
