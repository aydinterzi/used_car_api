"""FastAPI application - Turkey Used Car Price Intelligence API."""

from pathlib import Path

from dotenv import load_dotenv
load_dotenv()


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import (
    price_history,
    average_price,
    price_drops,
    undervalued,
    trending,
    auth,
    stripe_webhook,
    billing,
)

app = FastAPI(
    title="Turkey Used Car Price Intelligence API",
    description="Price history, trends, average prices, undervalued listings for Turkish used car market.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(price_history.router)
app.include_router(average_price.router)
app.include_router(price_drops.router)
app.include_router(undervalued.router)
app.include_router(trending.router)
app.include_router(auth.router)
app.include_router(stripe_webhook.router)
app.include_router(billing.router)

# SEO frontend at /seo (API routes stay at root)
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/seo", StaticFiles(directory=str(frontend_path), html=True), name="frontend")


@app.get("/")
def root():
    """API info."""
    return {
        "name": "Turkey Used Car Price Intelligence API",
        "version": "0.1.0",
        "docs": "/docs",
        "seo": "/seo/",
        "endpoints": [
            "GET /price-history?listing_id=",
            "GET /average-price?brand=&model=",
            "GET /price-drops",
            "GET /undervalued",
            "GET /trending",
            "POST /auth/register",
            "GET /auth/usage",
        ],
    }


@app.get("/health")
def health():
    """Health check."""
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    """Check database connectivity."""
    try:
        from app.database import get_db
        db = get_db()
        db.table("api_keys").select("id").limit(1).execute()
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": str(e)},
        )
