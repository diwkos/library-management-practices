def register_and_login(client):
    r=client.post('/api/auth/register',json={'email':'reader@example.com','password':'password123','first_name':'Иван','last_name':'Иванов'})
    assert r.status_code==201
    token=client.post('/api/auth/login',json={'email':'reader@example.com','password':'password123'}).json()['access_token']
    return {'Authorization':f'Bearer {token}'}

def test_auth_protection(client):
    assert client.get('/api/books').status_code==401
    headers=register_and_login(client)
    assert client.get('/api/auth/me',headers=headers).json()['email']=='reader@example.com'

def test_book_crud_and_search(client):
    h=register_and_login(client)
    author=client.post('/api/authors',headers=h,json={'first_name':'Лев','last_name':'Толстой'}).json()
    category=client.post('/api/categories',headers=h,json={'name':'Роман'}).json()
    payload={'title':'Война и мир','isbn':'978-5-17-000001-1','available_copies':3,'author_id':author['id'],'category_id':category['id']}
    created=client.post('/api/books',headers=h,json=payload)
    assert created.status_code==201 and created.json()['author_name']=='Лев Толстой'
    assert len(client.get('/api/books/search?title=война',headers=h).json())==1
    assert client.put('/api/books/1',headers=h,json={**payload,'title':'Война и мир. Том 1'}).status_code==200
    assert client.delete('/api/books/1',headers=h).status_code==204

def test_loan_lifecycle_updates_inventory(client):
    h=register_and_login(client)
    author=client.post('/api/authors',headers=h,json={'first_name':'А','last_name':'Б'}).json()
    cat=client.post('/api/categories',headers=h,json={'name':'История'}).json()
    book=client.post('/api/books',headers=h,json={'title':'Книга','isbn':'ISBN-0001','available_copies':1,'author_id':author['id'],'category_id':cat['id']}).json()
    user_id=client.get('/api/users/1',headers=h).json()['id']
    loan=client.post('/api/loans',headers=h,json={'book_id':book['id'],'user_id':user_id,'due_date':'2030-01-01T00:00:00'}).json()
    assert client.get('/api/books/1',headers=h).json()['available_copies']==0
    assert client.post(f"/api/loans/{loan['id']}/return",headers=h).status_code==200
    assert client.get('/api/books/1',headers=h).json()['available_copies']==1

def test_bad_password_is_rejected(client):
    client.post('/api/auth/register',json={'email':'a@b.com','password':'password123','first_name':'A','last_name':'B'})
    assert client.post('/api/auth/login',json={'email':'a@b.com','password':'wrongwrong'}).status_code==401

def test_user_and_loan_update_operations(client):
    h=register_and_login(client)
    updated=client.put('/api/users/1',headers=h,json={'email':'new-reader@example.com','first_name':'Пётр','last_name':'Петров'})
    assert updated.status_code==200 and updated.json()['email']=='new-reader@example.com'
    author=client.post('/api/authors',headers=h,json={'first_name':'Автор','last_name':'Тест'}).json()
    category=client.post('/api/categories',headers=h,json={'name':'Тестовая'}).json()
    book=client.post('/api/books',headers=h,json={'title':'Тест','isbn':'TEST-LOAN-1','available_copies':1,'author_id':author['id'],'category_id':category['id']}).json()
    loan=client.post('/api/loans',headers=h,json={'book_id':book['id'],'user_id':1,'due_date':'2030-01-01T00:00:00'}).json()
    revised=client.put(f"/api/loans/{loan['id']}",headers=h,json={'due_date':'2030-02-01T00:00:00'})
    assert revised.status_code==200 and revised.json()['due_date'].startswith('2030-02-01')
    assert client.delete('/api/users/1',headers=h).status_code==409

def create_book_and_loan(client, headers, copies=1):
    author = client.post('/api/authors', headers=headers, json={'first_name': 'Тест', 'last_name': 'Автор'}).json()
    category = client.post('/api/categories', headers=headers, json={'name': 'Тестовая категория'}).json()
    book = client.post('/api/books', headers=headers, json={
        'title': 'Книга для проверки', 'isbn': 'TEST-EDGE-001',
        'available_copies': copies, 'author_id': author['id'], 'category_id': category['id'],
    }).json()
    loan = client.post('/api/loans', headers=headers, json={
        'book_id': book['id'], 'user_id': 1, 'due_date': '2035-01-01T00:00:00Z',
    }).json()
    return author, category, book, loan


def test_return_endpoint_requires_authentication(client):
    assert client.post('/api/loans/1/return').status_code == 401


def test_double_return_does_not_increase_inventory_twice(client):
    headers = register_and_login(client)
    _, _, book, loan = create_book_and_loan(client, headers)
    assert client.post(f"/api/loans/{loan['id']}/return", headers=headers).status_code == 200
    second = client.post(f"/api/loans/{loan['id']}/return", headers=headers)
    assert second.status_code == 409
    assert client.get(f"/api/books/{book['id']}", headers=headers).json()['available_copies'] == 1


def test_delete_active_loan_restores_inventory_once(client):
    headers = register_and_login(client)
    _, _, book, loan = create_book_and_loan(client, headers)
    assert client.delete(f"/api/loans/{loan['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/books/{book['id']}", headers=headers).json()['available_copies'] == 1


def test_reject_inventory_change_and_referenced_deletes(client):
    headers = register_and_login(client)
    author, category, book, loan = create_book_and_loan(client, headers, copies=2)
    payload = {'title': book['title'], 'isbn': book['isbn'], 'available_copies': 0,
               'author_id': author['id'], 'category_id': category['id']}
    assert client.put(f"/api/books/{book['id']}", headers=headers, json=payload).status_code == 409
    assert client.delete(f"/api/books/{book['id']}", headers=headers).status_code == 409
    assert client.delete(f"/api/authors/{author['id']}", headers=headers).status_code == 409
    assert client.delete(f"/api/categories/{category['id']}", headers=headers).status_code == 409


def test_duplicate_isbn_returns_conflict_instead_of_server_error(client):
    headers = register_and_login(client)
    payload = {'title': 'Первая', 'isbn': 'DUPLICATE-1', 'available_copies': 1}
    assert client.post('/api/books', headers=headers, json=payload).status_code == 201
    payload['title'] = 'Вторая'
    assert client.post('/api/books', headers=headers, json=payload).status_code == 409


def test_past_due_date_is_rejected(client):
    headers = register_and_login(client)
    author = client.post('/api/authors', headers=headers, json={'first_name': 'A', 'last_name': 'B'}).json()
    book = client.post('/api/books', headers=headers, json={
        'title': 'Дата', 'isbn': 'DATE-001', 'available_copies': 1, 'author_id': author['id']
    }).json()
    response = client.post('/api/loans', headers=headers, json={
        'book_id': book['id'], 'user_id': 1, 'due_date': '2020-01-01T00:00:00Z'
    })
    assert response.status_code == 409
    assert client.get(f"/api/books/{book['id']}", headers=headers).json()['available_copies'] == 1


def test_returned_loan_can_be_deleted_without_changing_inventory(client):
    headers = register_and_login(client)
    _, _, book, loan = create_book_and_loan(client, headers)
    assert client.post(f"/api/loans/{loan['id']}/return", headers=headers).status_code == 200
    assert client.delete(f"/api/loans/{loan['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/books/{book['id']}", headers=headers).json()['available_copies'] == 1


def test_duplicate_email_is_case_insensitive_and_invalid_bearer_is_rejected(client):
    first = client.post('/api/auth/register', json={
        'email': 'Reader@Example.com', 'password': 'password123',
        'first_name': 'Иван', 'last_name': 'Иванов'
    })
    assert first.status_code == 201
    second = client.post('/api/auth/register', json={
        'email': 'reader@example.com', 'password': 'password123',
        'first_name': 'Пётр', 'last_name': 'Петров'
    })
    assert second.status_code == 409
    assert client.get('/api/books', headers={'Authorization': 'Basic invalid'}).status_code == 401


def test_logout_invalidates_bearer_token(client):
    headers = register_and_login(client)
    assert client.post('/api/auth/logout', headers=headers).status_code == 200
    assert client.get('/api/auth/me', headers=headers).status_code == 401
