from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field

_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)

class AuthorIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    birth_date: date | None = None
    biography: str | None = None
class AuthorOut(AuthorIn, ORMModel):
    id: int

class CategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
class CategoryOut(CategoryIn, ORMModel):
    id: int

class BookIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=255)
    isbn: str = Field(min_length=3, max_length=32)
    publication_date: date | None = None
    available_copies: int = Field(ge=0)
    author_id: int | None = None
    category_id: int | None = None
class BookOut(BookIn, ORMModel):
    id: int
    author_name: str | None = None
    category_name: str | None = None

class UserCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=255, pattern=_EMAIL_PATTERN)
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
class UserOut(ORMModel):
    id: int
    email: str
    first_name: str
    last_name: str
    created_at: datetime

class LoanIn(BaseModel):
    book_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    due_date: datetime
class LoanOut(ORMModel):
    id: int
    book_id: int
    user_id: int
    loan_date: datetime
    due_date: datetime
    return_date: datetime | None
    status: str

class LoginIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=255, pattern=_EMAIL_PATTERN)
    password: str = Field(min_length=1, max_length=128)
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=5, max_length=255, pattern=_EMAIL_PATTERN)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
class LoanUpdate(BaseModel):
    due_date: datetime
