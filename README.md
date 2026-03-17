# Turkey Used Car Price Intelligence API

API for tracking used car listings in Turkey with price history, trends, average prices, and undervalued listing detection.

## Tech Stack

- **Backend:** Python, FastAPI
- **Scraping:** Playwright
- **Database:** PostgreSQL (Supabase)
- **Billing:** Stripe

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Environment

Copy `.env.example` to `.env` and fill in:

- `SUPABASE_URL` - Supabase project URL
- `SUPABASE_SERVICE_KEY` - Supabase service role key
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_BASIC_PRICE_ID`, `STRIPE_PRO_PRICE_ID` (optional for MVP)

### 3. Database

Run `scripts/init_db.sql` in Supabase SQL Editor to create tables.

### 4. Run API

```bash
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- SEO pages: http://localhost:8000/ (index, bmw-320i-fiyatlari.html, etc.)

### 5. Run scraper

```bash
python scripts/run_scraper.py
```

## API Endpoints

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /price-history?listing_id=` | API Key | Price history for a listing |
| `GET /average-price?brand=&model=` | API Key | Avg/min/max price |
| `GET /price-drops` | API Key | Listings with recent price drops |
| `GET /undervalued` | API Key | Listings below avg × 0.85 |
| `GET /trending` | API Key | Most price-changed listings |
| `POST /auth/register` | - | Get free API key (email) |
| `GET /auth/usage` | API Key | Usage and limits |
| `POST /billing/checkout` | - | Stripe Checkout (upgrade) |
| `GET /billing/portal` | API Key | Stripe Customer Portal |

## Rate Limits

- **Free:** 100 requests/day
- **Basic:** 5,000 requests/month
- **Pro:** 20,000 requests/month

## Cron

Run scraper every 6 hours:

```bash
0 */6 * * * cd /path/to/used_car_api && python scripts/run_scraper.py
```

## Deployment

- **API:** Railway, Render, or Fly.io
- **DB:** Supabase
- **Cron:** Railway cron, GitHub Actions, or system cron
