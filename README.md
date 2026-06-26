# Rivyou Product Search API

Django REST Framework backend with JWT authentication, three-tier relevance-ranked product search, async analytics via Celery, and Swagger API documentation.

---

## Prerequisites

- Python 3.10+
- PostgreSQL 14+ (or Neon cloud PostgreSQL)

---

## Setup

### 1. Clone the project
```bash
git clone <repo-url> && cd rivyou
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment variables
```bash
cp .env.example .env
# Edit .env and fill in your DB credentials
```

Your `.env` should look like:
```
SECRET_KEY=some-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=neondb
DB_USER=neondb_owner
DB_PASSWORD=your_password
DB_HOST=ep-xxxx.us-east-1.aws.neon.tech
DB_PORT=5432
DB_SSLMODE=require
```

### 4. Run migrations
```bash
python manage.py migrate
```

### 5. Load the 1,000 products from CSV
```bash
python manage.py load_products --csv products_data.csv
# Add --clear to wipe and reload
python manage.py load_products --csv products_data.csv --clear
```

### 6. (Optional) Create a superuser for /admin
```bash
python manage.py createsuperuser
```

### 7. Start the server
```bash
python manage.py runserver
```

### 8. (Optional) Start Celery worker for async task processing
```bash
# Requires Redis running on localhost:6379
# Set CELERY_ALWAYS_EAGER=False in .env to enable
celery -A config worker --loglevel=info
```

---

## API Documentation

Interactive API docs are available at:
- **Swagger UI:** `http://localhost:8000/swagger/`
- **ReDoc:** `http://localhost:8000/redoc/`

---

## API Endpoints

### Auth

| Method | Endpoint | Auth Required | Description |
|--------|----------|--------------|-------------|
| POST | `/api/auth/register` | No | Register a new user |
| POST | `/api/auth/login` | No | Login and get JWT token |
| POST | `/api/auth/logout` | Yes | Logout (blacklist token) |
| GET  | `/api/auth/me` | Yes | Get current user info |

**Register:**
```json
POST /api/auth/register
{ "username": "jayant", "email": "jayant@example.com", "password": "securepass123" }

→ { "id": 1, "username": "jayant", "token": "<jwt>" }
```

**Login:**
```json
POST /api/auth/login
{ "username": "jayant", "password": "securepass123" }

→ { "token": "<access_jwt>", "refresh": "<refresh_jwt>", "user": { "id": 1, "username": "jayant" } }
```

**Logout:**
```json
POST /api/auth/logout
Authorization: Bearer <access_token>
{ "refresh": "<refresh_token>" }

→ { "message": "Logged out successfully." }
```

---

### Products (all require `Authorization: Bearer <token>`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/search?q=<query>` | Ranked search |
| GET | `/api/products/<id>` | Get product by ID |
| GET | `/api/products/category/<name>` | List all in a category |
| GET | `/api/products/` | List all products (paginated) |
| POST | `/api/products/create` | Create product (admin only) |

**Search parameters:**
- `q` (required) — search term
- `limit` (optional, default=20, max=100) — results per page
- `page` (optional, default=1) — page number
- `category_filter` (optional) — `Smartphones`, `Chargers`, or `Back Covers`

**Example search:**
```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/products/search?q=smartphone&limit=5"
```

```json
{
  "query": "smartphone",
  "total_results": 430,
  "page": 1,
  "limit": 5,
  "total_pages": 86,
  "results": [
    {
      "id": 1,
      "product_name": "Pixel 8 Pro Variant 0",
      "category": "Smartphones",
      "tags": ["camera", "5g", "fast-charging"],
      "relevance_score": 0.7,
      "rank_reason": "Category match"
    },
    {
      "id": 450,
      "product_name": "USB-C Fast Charger Model 1",
      "category": "Chargers",
      "tags": ["fast-charging", "portable", "smartphone"],
      "relevance_score": 0.569,
      "rank_reason": "Tag match (smartphone)"
    }
  ]
}
```

---

### Analytics (all require `Authorization: Bearer <token>`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/search-history` | Current user's search history |
| GET | `/api/analytics/popular-searches` | Top searched queries across all users |
| GET | `/api/analytics/stats` | Overall search statistics |

Search queries are logged asynchronously via Celery tasks. In eager mode (default), tasks run synchronously without requiring Redis.

---

## Relevance Ranking

| Tier | Score Range | Condition | Sub-sort |
|------|-------------|-----------|----------|
| 1 | 0.70 – 1.00 | Category name contains query | By matching tag count |
| 2 | 0.40 – 0.69 | Tags contain query (category doesn't match) | Exact tag > partial match |
| 3 | 0.10 – 0.39 | Product name or description contains query | Name match > description match |

Tier 1 always appears before Tier 2, which always appears before Tier 3. Non-overlapping score ranges guarantee this ordering.

---

## Async Architecture

- **Celery** is configured as the async task queue
- **Redis** is the message broker (configurable via `CELERY_BROKER_URL` env var)
- **django-celery-results** stores task results in PostgreSQL
- **Eager mode** (`CELERY_ALWAYS_EAGER=True`) is enabled by default so the app works without Redis
- Set `CELERY_ALWAYS_EAGER=False` and start a Celery worker for true async processing

---

## Running Tests

```bash
python manage.py test products -v 2
```

24 tests covering:
- Tier 1/2/3 scoring correctness
- Tier ordering guarantees (Tier 1 > Tier 2 > Tier 3)
- Case-insensitive and partial matching
- Auth register/login/logout flows
- Search API responses, pagination, category filter
- Empty results handling

---

## Tech Stack

- **Framework:** Django 4.2 + Django REST Framework
- **Database:** PostgreSQL (Neon cloud)
- **Authentication:** JWT via `djangorestframework-simplejwt` (7-day expiry)
- **Async:** Celery + Redis
- **API Docs:** Swagger (drf-yasg)
- **Task Results:** django-celery-results

---

## Project Structure

```
rivyou/
├── config/
│   ├── settings.py          # All config, reads from .env
│   ├── celery.py            # Celery app configuration
│   └── urls.py              # Root URLs + Swagger
├── users/
│   ├── models.py            # Custom User model
│   ├── serializers.py       # Register + User serializers
│   ├── views.py             # Register, Login, Logout, Me
│   └── urls.py
├── products/
│   ├── models.py            # Product model with DB indexes
│   ├── ranking.py           # Three-tier relevance engine
│   ├── serializers.py
│   ├── views.py             # Search, Detail, Category, Create, List
│   ├── urls.py
│   ├── tests.py             # 24 unit + integration tests
│   └── management/commands/load_products.py
├── analytics/
│   ├── models.py            # SearchLog model
│   ├── tasks.py             # Celery async tasks
│   ├── views.py             # History, Popular, Stats
│   ├── serializers.py
│   └── urls.py
├── products_data.csv
├── requirements.txt
├── .env.example
└── README.md
```
