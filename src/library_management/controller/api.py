from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from library_management.config.database import get_db
from library_management.dto.schemas import (
    AuthorIn, AuthorOut, BookIn, BookOut, CategoryIn, CategoryOut,
    LoanIn, LoanOut, LoanUpdate, LoginIn, TokenOut, UserCreate,
    UserOut, UserUpdate,
)
from library_management.entity.models import Author, Book, Category, Loan, LoanStatus, User
from library_management.repository.repositories import (
    BookRepository, AuthorRepository, CategoryRepository, UserRepository, LoanRepository,
)
from library_management.service.library import LibraryService
from library_management.service.security import AuthService

router = APIRouter(prefix="/api")
auth_sessions: dict[str, tuple[int, datetime]] = {}
SESSION_LIFETIME = timedelta(hours=8)


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization:
        raise HTTPException(401, "Требуется аутентификация")
    scheme, separator, token = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(401, "Некорректный заголовок Authorization")
    token = token.strip()
    session = auth_sessions.get(token)
    if not session:
        raise HTTPException(401, "Недействительный или завершённый сеанс")
    if session[1] <= datetime.now(timezone.utc):
        auth_sessions.pop(token, None)
        raise HTTPException(401, "Срок действия сеанса истёк")
    user = UserRepository(db).get(session[0])
    if not user:
        auth_sessions.pop(token, None)
        raise HTTPException(401, "Пользователь сеанса не найден")
    return user


def _crud(path, model, schema, out_schema, repo_cls):
    r = APIRouter(prefix=f"/{path}", tags=[path], dependencies=[Depends(current_user)])

    @r.get("", response_model=list[out_schema])
    def all_items(db: Session = Depends(get_db)):
        return repo_cls(db).all()

    @r.get("/{item_id}", response_model=out_schema)
    def get_item(item_id: int, db: Session = Depends(get_db)):
        obj = repo_cls(db).get(item_id)
        if not obj:
            raise HTTPException(404, "Объект не найден")
        return obj

    @r.post("", response_model=out_schema, status_code=201)
    def create(data: schema, db: Session = Depends(get_db)):
        return repo_cls(db).save(model(**data.model_dump()))

    @r.put("/{item_id}", response_model=out_schema)
    def update(item_id: int, data: schema, db: Session = Depends(get_db)):
        repo = repo_cls(db)
        obj = repo.get(item_id)
        if not obj:
            raise HTTPException(404, "Объект не найден")
        values = data.model_dump()
        if model is Book:
            active_loans = db.scalar(
                select(func.count()).select_from(Loan).where(
                    Loan.book_id == item_id, Loan.status != LoanStatus.RETURNED
                )
            )
            if active_loans and values["available_copies"] != obj.available_copies:
                raise HTTPException(409, "Нельзя вручную менять остаток, пока есть невозвращённые выдачи")
        for key, value in values.items():
            setattr(obj, key, value)
        return repo.save(obj)

    @r.delete("/{item_id}", status_code=204)
    def delete(item_id: int, db: Session = Depends(get_db)):
        repo = repo_cls(db)
        obj = repo.get(item_id)
        if not obj:
            raise HTTPException(404, "Объект не найден")
        if model is Book and obj.loans:
            raise HTTPException(409, "Нельзя удалить книгу с историей выдач")
        if model is Author and obj.books:
            raise HTTPException(409, "Нельзя удалить автора, пока с ним связаны книги")
        if model is Category and obj.books:
            raise HTTPException(409, "Нельзя удалить категорию, пока с ней связаны книги")
        repo.delete(obj)

    return r


@router.post("/auth/register", response_model=UserOut, status_code=201, tags=["auth"])
def register(data: UserCreate, db: Session = Depends(get_db)):
    try:
        return AuthService(db).register(**data.model_dump())
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.post("/auth/login", response_model=TokenOut, tags=["auth"])
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = AuthService(db).authenticate(data.email, data.password)
    if not user:
        raise HTTPException(401, "Неверный email или пароль")
    now = datetime.now(timezone.utc)
    for old_token, (_, expires_at) in list(auth_sessions.items()):
        if expires_at <= now:
            auth_sessions.pop(old_token, None)
    token = secrets.token_urlsafe(32)
    auth_sessions[token] = (user.id, now + SESSION_LIFETIME)
    return {"access_token": token, "token_type": "bearer"}


@router.post("/auth/logout", tags=["auth"])
def logout(authorization: str | None = Header(default=None), _user: User = Depends(current_user)):
    _, _, token = authorization.partition(" ")
    auth_sessions.pop(token.strip(), None)
    return {"message": "Сеанс завершён"}


@router.get("/auth/me", response_model=UserOut, tags=["auth"])
def me(user: User = Depends(current_user)):
    return user


@router.get("/books/search", response_model=list[BookOut], tags=["books"], dependencies=[Depends(current_user)])
def search_books(title: str, db: Session = Depends(get_db)):
    return BookRepository(db).search_title(title)


router.include_router(_crud("authors", Author, AuthorIn, AuthorOut, AuthorRepository))
router.include_router(_crud("categories", Category, CategoryIn, CategoryOut, CategoryRepository))
router.include_router(_crud("books", Book, BookIn, BookOut, BookRepository))


@router.get("/users", response_model=list[UserOut], dependencies=[Depends(current_user)], tags=["users"])
def list_users(db: Session = Depends(get_db)):
    return UserRepository(db).all()


@router.get("/users/{item_id}", response_model=UserOut, dependencies=[Depends(current_user)], tags=["users"])
def get_user(item_id: int, db: Session = Depends(get_db)):
    obj = UserRepository(db).get(item_id)
    if not obj:
        raise HTTPException(404, "Пользователь не найден")
    return obj


@router.put("/users/{item_id}", response_model=UserOut, dependencies=[Depends(current_user)], tags=["users"])
def update_user(item_id: int, data: UserUpdate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    obj = repo.get(item_id)
    if not obj:
        raise HTTPException(404, "Пользователь не найден")
    other = repo.by_email(data.email)
    if other and other.id != obj.id:
        raise HTTPException(409, "Email уже используется")
    obj.email = data.email.strip().lower()
    obj.first_name, obj.last_name = data.first_name.strip(), data.last_name.strip()
    return repo.save(obj)


@router.delete("/users/{item_id}", status_code=204, dependencies=[Depends(current_user)], tags=["users"])
def delete_user(item_id: int, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    obj = repo.get(item_id)
    if not obj:
        raise HTTPException(404, "Пользователь не найден")
    if obj.loans:
        raise HTTPException(409, "Нельзя удалить пользователя с историей выдач")
    repo.delete(obj)


@router.get("/loans", response_model=list[LoanOut], dependencies=[Depends(current_user)], tags=["loans"])
def list_loans(db: Session = Depends(get_db)):
    return LoanRepository(db).all()


@router.get("/loans/{item_id}", response_model=LoanOut, dependencies=[Depends(current_user)], tags=["loans"])
def get_loan(item_id: int, db: Session = Depends(get_db)):
    obj = LoanRepository(db).get(item_id)
    if not obj:
        raise HTTPException(404, "Выдача не найдена")
    return obj


@router.put("/loans/{item_id}", response_model=LoanOut, dependencies=[Depends(current_user)], tags=["loans"])
def update_loan(item_id: int, data: LoanUpdate, db: Session = Depends(get_db)):
    repo = LoanRepository(db)
    obj = repo.get(item_id)
    if not obj:
        raise HTTPException(404, "Выдача не найдена")
    if obj.status == LoanStatus.RETURNED:
        raise HTTPException(409, "Изменять можно только невозвращённую выдачу")
    due_date = data.due_date
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)
    if due_date <= datetime.now(timezone.utc):
        raise HTTPException(422, "Срок возврата должен быть в будущем")
    obj.due_date = due_date
    obj.status = LoanStatus.ACTIVE
    return repo.save(obj)


@router.post("/loans", response_model=LoanOut, status_code=201, dependencies=[Depends(current_user)], tags=["loans"])
def create_loan(data: LoanIn, db: Session = Depends(get_db)):
    try:
        return LibraryService(db).create_loan(data.book_id, data.user_id, data.due_date)
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.post("/loans/{loan_id}/return", response_model=LoanOut, dependencies=[Depends(current_user)], tags=["loans"])
def return_book(loan_id: int, db: Session = Depends(get_db)):
    try:
        return LibraryService(db).return_loan(loan_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc))
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.delete("/loans/{item_id}", status_code=204, dependencies=[Depends(current_user)], tags=["loans"])
def delete_loan(item_id: int, db: Session = Depends(get_db)):
    repo = LoanRepository(db)
    loan = repo.get(item_id)
    if not loan:
        raise HTTPException(404, "Выдача не найдена")
    if loan.status != LoanStatus.RETURNED:
        loan.book.available_copies += 1
    repo.delete(loan)
