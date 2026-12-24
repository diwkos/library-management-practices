from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from library_management.config.database import Base
from library_management.entity.models import Book
from library_management.repository.repositories import BookRepository

def test_book_repository_crud_and_case_insensitive_search():
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        repo=BookRepository(db)
        book=repo.save(Book(title='Война и мир',isbn='repo-001',available_copies=2))
        assert repo.get(book.id).title=='Война и мир'
        assert len(repo.search_title('ВОЙНА'))==1
        repo.delete(book)
        assert repo.get(book.id) is None
    Base.metadata.drop_all(engine); engine.dispose()

