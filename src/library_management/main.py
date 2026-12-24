from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from library_management.config.database import Base, engine
from library_management.controller.api import router
from library_management import entity

Base.metadata.create_all(bind=engine)
app = FastAPI(
    title="Library Management API",
    version="1.1.0",
    description="Учебная система управления библиотекой. Практики 1-5.",
)
app.include_router(router)


@app.exception_handler(IntegrityError)
async def integrity_error_handler(_request: Request, _exc: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Нарушено ограничение целостности данных: проверьте уникальность и связанные записи"})

