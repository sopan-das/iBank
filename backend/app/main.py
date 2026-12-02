import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import AppError
from app.routers import (account, admin, authentication, customer, deposit, invoice, report,
                         transaction, transfer, withdrawal)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("ibank")

app = FastAPI(title=settings.app_name, version="1.0.0",
              description="Educational banking system. NOT for real money.")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    # Same shape as FastAPI's own errors: {"detail": "..."}
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception("Unexpected error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for module in (authentication, customer, account, deposit, withdrawal, transfer,
               transaction, invoice, report, admin):
    app.include_router(module.router, prefix="/api/v1")


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok"}
