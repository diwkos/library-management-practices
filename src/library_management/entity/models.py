from datetime import date, datetime, timezone
from enum import Enum
from sqlalchemy import String, Integer, Date, DateTime, ForeignKey, Enum as SAEnum, Text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from library_management.config.database import Base

class LoanStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"

class Author(Base):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    biography: Mapped[str | None] = mapped_column(Text, nullable=True)
    books: Mapped[list["Book"]] = relationship(back_populates="author")

class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    books: Mapped[list["Book"]] = relationship(back_populates="category")

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    loans: Mapped[list["Loan"]] = relationship(back_populates="user")

class Book(Base):
    __tablename__ = "books"
    __table_args__ = (CheckConstraint("available_copies >= 0", name="ck_books_available_copies_nonnegative"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    isbn: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    available_copies: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("authors.id"))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    author: Mapped[Author | None] = relationship(back_populates="books")
    category: Mapped[Category | None] = relationship(back_populates="books")
    loans: Mapped[list["Loan"]] = relationship(back_populates="book")
    @property
    def author_name(self):
        return f"{self.author.first_name} {self.author.last_name}" if self.author else None
    @property
    def category_name(self):
        return self.category.name if self.category else None

class Loan(Base):
    __tablename__ = "loans"
    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    loan_date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    due_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    return_date: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[LoanStatus] = mapped_column(SAEnum(LoanStatus), default=LoanStatus.ACTIVE, nullable=False)
    book: Mapped[Book] = relationship(back_populates="loans")
    user: Mapped[User] = relationship(back_populates="loans")
