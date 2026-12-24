from sqlalchemy import func, select
from sqlalchemy.orm import Session
from library_management.entity.models import Author, Book, Category, Loan, User

class Repository:
    def __init__(self, db: Session, model):
        self.db, self.model = db, model

    def all(self):
        return list(self.db.scalars(select(self.model)).all())

    def get(self, item_id: int):
        return self.db.get(self.model, item_id)

    def save(self, obj):
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj):
        self.db.delete(obj)
        self.db.commit()

class BookRepository(Repository):
    def __init__(self, db): super().__init__(db, Book)
    def search_title(self, title: str):
        needle = title.casefold()
        return [book for book in self.all() if needle in book.title.casefold()]
class AuthorRepository(Repository):
    def __init__(self, db): super().__init__(db, Author)
class CategoryRepository(Repository):
    def __init__(self, db): super().__init__(db, Category)
class UserRepository(Repository):
    def __init__(self, db): super().__init__(db, User)
    def by_email(self, email: str):
        return self.db.scalar(select(User).where(func.lower(User.email) == email.strip().lower()))
class LoanRepository(Repository):
    def __init__(self, db): super().__init__(db, Loan)
