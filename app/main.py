from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from app.api.v1.router import router
from app.core.middleware import authentication_middleware

app = FastAPI(title="Vending Machine API", description="Backend API for a vending machine.", version="0.1.0")

app.middleware("http")(authentication_middleware)

app.include_router(router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail), "details": {}}
    return JSONResponse(status_code=exc.status_code, content={"error": detail}, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = [{"location": e["loc"], "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content=jsonable_encoder({"error": {"code": "VALIDATION_ERROR", "message": "Invalid request", "details": {"errors": errors}}}))


@app.exception_handler(OperationalError)
async def database_error(request: Request, exc: OperationalError):
    return JSONResponse(status_code=503, content={"error": {"code": "TEMPORARY_DATABASE_FAILURE", "message": "Database operation failed", "details": {}}})
