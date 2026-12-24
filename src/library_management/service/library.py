from datetime import datetime, timezone
from sqlalchemy import update
from sqlalchemy.orm import Session
from library_management.entity.models import Book, Loan, LoanStatus
from library_management.repository.repositories import BookRepository, UserRepository, LoanRepository

class LibraryService:
    def __init__(self, db: Session):
        self.db = db
        self.books = BookRepository(db)
        self.users = UserRepository(db)
        self.loans = LoanRepository(db)

    def create_loan(self, book_id: int, user_id: int, due_date: datetime):
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)
        if due_date <= datetime.now(timezone.utc):
            raise ValueError("Срок возврата должен быть в будущем")
        if not self.users.get(user_id):
            raise ValueError("Пользователь не найден")
        result = self.db.execute(
            update(Book).where(Book.id == book_id, Book.available_copies > 0)
            .values(available_copies=Book.available_copies - 1)
        )
        if result.rowcount != 1:
            self.db.rollback()
            if not self.books.get(book_id):
                raise ValueError("Книга не найдена")
            raise ValueError("Нет доступных экземпляров книги")
        loan = Loan(book_id=book_id, user_id=user_id, due_date=due_date,
                    status=LoanStatus.ACTIVE)
        self.db.add(loan)
        try:
            self.db.commit()
            self.db.refresh(loan)
            return loan
        except Exception:
            self.db.rollback()
            raise

    def return_loan(self, loan_id: int):
        loan = self.loans.get(loan_id)
        if not loan:
            raise LookupError("Выдача не найдена")
        if loan.status == LoanStatus.RETURNED:
            raise ValueError("Книга уже возвращена")
        now = datetime.now(timezone.utc)
        result = self.db.execute(
            update(Loan).where(Loan.id == loan_id, Loan.status != LoanStatus.RETURNED)
            .values(status=LoanStatus.RETURNED, return_date=now)
        )
        if result.rowcount != 1:
            self.db.rollback()
            raise ValueError("Книга уже возвращена")
        self.db.execute(update(Book).where(Book.id == loan.book_id)
                        .values(available_copies=Book.available_copies + 1))
        try:
            self.db.commit()
            self.db.refresh(loan)
            return loan
        except Exception:
            self.db.rollback()
            raise
