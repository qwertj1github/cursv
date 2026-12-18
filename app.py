import base64
import io
from PIL import Image
from pydantic import field_validator
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr

app = FastAPI(title='MasterClass API', version='1.0.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

@contextmanager
def db():
    with sqlite3.connect(os.getenv('DB_PATH', 'masterclasses.db')) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        conn.executescript('''CREATE TABLE IF NOT EXISTS masterclasses(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL, date TEXT NOT NULL, price INTEGER NOT NULL, capacity INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, masterclass_id INTEGER NOT NULL REFERENCES masterclasses(id) ON DELETE CASCADE, name TEXT NOT NULL, email TEXT NOT NULL, UNIQUE(masterclass_id,email));''')
        if not any(row[1] == 'cover' for row in conn.execute('PRAGMA table_info(masterclasses)')):
            conn.execute('BEGIN IMMEDIATE')
            if not any(row[1] == 'cover' for row in conn.execute('PRAGMA table_info(masterclasses)')):
                conn.execute('ALTER TABLE masterclasses ADD COLUMN cover TEXT')
            conn.commit()
        yield conn
    conn.close()

class Workshop(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=2000)
    category: str = Field(min_length=1, max_length=80)
    date: datetime
    price: int = Field(ge=0)
    capacity: int = Field(gt=0, le=10000)

    cover: str | None = Field(default=None, max_length=1000000)

    @field_validator('cover')
    @classmethod
    def validate_cover(cls, value):
        if value is None or value in ('0','1','2','3'):
            return value
        prefix = 'data:image/jpeg;base64,'
        if not value.startswith(prefix):
            raise ValueError('Недопустимая обложка')
        try:
            raw = base64.b64decode(value[len(prefix):], validate=True)
            with Image.open(io.BytesIO(raw), formats=['JPEG']) as image:
                if max(image.size) > 1600:
                    raise ValueError('Изображение слишком большое')
                image.load()
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise ValueError('Некорректный JPEG') from exc
        return value

class Booking(BaseModel):
    masterclass_id: int
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr

SELECT = '''SELECT m.*, m.capacity - (SELECT COUNT(*) FROM bookings b WHERE b.masterclass_id=m.id) AS available FROM masterclasses m'''

def get_workshop(c, id):
    row = c.execute(SELECT+' WHERE m.id=?', (id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Мастер-класс не найден')
    return dict(row)

def future(date):
    return date > datetime.now(date.tzinfo)

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.get('/masterclasses')
def workshops():
    with db() as c:
        return [dict(r) for r in c.execute(SELECT+' ORDER BY date')]

@app.get('/masterclasses/{id}')
def workshop(id: int):
    with db() as c:
        return get_workshop(c, id)

@app.post('/masterclasses', status_code=201)
def create_workshop(w: Workshop):
    if not future(w.date):
        raise HTTPException(400, 'Дата должна быть в будущем')
    with db() as c:
        id = c.execute('INSERT INTO masterclasses(title,description,category,date,price,capacity,cover) VALUES(?,?,?,?,?,?,?)', (w.title,w.description,w.category,w.date.isoformat(),w.price,w.capacity,w.cover)).lastrowid
        return get_workshop(c,id)

@app.put('/masterclasses/{id}')
def update_workshop(id: int, w: Workshop):
    if not future(w.date):
        raise HTTPException(400, 'Дата должна быть в будущем')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        old = get_workshop(c,id)
        if w.capacity < old['capacity']-old['available']:
            raise HTTPException(409, 'Уже записано больше участников')
        c.execute('UPDATE masterclasses SET title=?,description=?,category=?,date=?,price=?,capacity=?,cover=? WHERE id=?',(w.title,w.description,w.category,w.date.isoformat(),w.price,w.capacity,w.cover if 'cover' in w.model_fields_set else old['cover'],id))
        return get_workshop(c,id)

@app.delete('/masterclasses/{id}', status_code=204)
def delete_workshop(id: int):
    with db() as c:
        get_workshop(c,id)
        c.execute('DELETE FROM masterclasses WHERE id=?',(id,))

@app.get('/bookings')
def bookings():
    with db() as c:
        return [dict(r) for r in c.execute('SELECT b.*,m.title FROM bookings b JOIN masterclasses m ON m.id=b.masterclass_id ORDER BY b.id')]

@app.post('/bookings', status_code=201)
def book(b: Booking):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        w = get_workshop(c,b.masterclass_id)
        if not future(datetime.fromisoformat(w['date'])):
            raise HTTPException(409,'Мастер-класс уже прошёл')
        email = str(b.email).lower()
        if c.execute('SELECT 1 FROM bookings WHERE masterclass_id=? AND email=?',(b.masterclass_id,email)).fetchone():
            raise HTTPException(409,'Вы уже записаны')
        if w['available'] <= 0:
            raise HTTPException(409,'Нет свободных мест')
        id = c.execute('INSERT INTO bookings(masterclass_id,name,email) VALUES(?,?,?)',(b.masterclass_id,b.name,email)).lastrowid
        return {'id':id, 'masterclass_id':b.masterclass_id,'name':b.name,'email':email}

@app.delete('/bookings/{id}', status_code=204)
def cancel(id: int):
    with db() as c:
        if not c.execute('DELETE FROM bookings WHERE id=?',(id,)).rowcount:
            raise HTTPException(404,'Запись не найдена')
