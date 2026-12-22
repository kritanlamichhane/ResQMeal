# ResQMeal × ShelfLife AI: Predictive Food Waste Prevention & Rescue Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js 14](https://img.shields.io/badge/Frontend-Next.js%2014-black.svg?logo=next.js)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/AI%20Agents-LangGraph%20%2B%20XGBoost-06C167.svg)](https://langchain-ai.github.io/langgraph/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python)](https://www.python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.4-blue.svg?logo=typescript)](https://www.typescriptlang.org)

**ResQMeal** (upgraded with the **ShelfLife AI Engine**) is a two-stage predictive food waste prevention and surplus rescue platform connecting **Food Providers** (restaurants, bakeries, grocery stores), **Consumers** seeking discounted Flash Specials, and **NGOs/Community Shelters** rescuing FSSAI-verified food donations.

- **Phase 1 — Preventive Phase (48h before expiry):** XGBoost forecasts batch spoilage risk and unsold units, queries a Recipe & Allergen RAG knowledge base (ChromaDB), and uses a LangGraph agent to generate margin-safe **Flash Specials**.
- **Phase 2 — Rescue Phase (6–12h before expiry):** Automatically escalates unsold Flash Specials or critically expiring batches, validates FSSAI cold-chain & safety rules via RAG, and publishes ResQMeal **DONATION** listings matched to nearby NGOs.

---

## 1. Problem Statement

Commercial kitchens, bakeries, and food grocers routinely face unpredictable end-of-day demand swings. Despite being completely safe to consume, millions of tons of edible food end up in landfills daily, emitting potent methane greenhouse gases.

**ResQMeal provides the solution by:**
- Enabling food businesses to recover revenue on surplus batches instead of discarding them.
- Providing budget-conscious consumers with delicious meals at up to **70% discount**.
- Directing high-volume surplus donations into verified NGO shelters through a multi-factor matching engine.

---

## 2. System Architecture

```mermaid
graph TD
    subgraph "Client Layer (Next.js 14 + React + TypeScript + Tailwind CSS)"
        ConsumerUI["Consumer App (Nearby Map, Radius Slider, Cart, Impact)"]
        ProviderUI["Provider Portal (Inventory, Dynamic Pricing, AI Predictor)"]
        NGOUI["NGO Relief Portal (Donation Claim Center, Multi-Factor Scoring)"]
        AdminUI["Platform Admin (Health Observability, User Registry)"]
    end

    subgraph "API & Domain Services Layer (FastAPI + Pydantic v2)"
        AuthService["Auth & RBAC (JWT + Refresh Rotation + BCrypt)"]
        ListingService["Geospatial Discovery (PostGIS / Haversine Indexing)"]
        ReservationService["Concurrency-Safe Atomic Reservation Engine"]
        MLService["Scikit-Learn Surplus Predictor (RandomForest)"]
        PricingService["Algorithmic Dynamic Pricing (Time-Decay Model)"]
        MatchingService["Multi-Factor NGO Matcher"]
        NotificationService["Notification & Event Dispatcher"]
        ExpirationWorker["Periodic Async Background Reservation Cleaner"]
    end

    subgraph "Persistence & Caching Layer"
        DB[(PostgreSQL / ACID Engine with Row-Level Isolation)]
        Cache[(Redis Distributed Cache / Sliding-Window Rate Limiter)]
    end

    ConsumerUI --> AuthService
    ConsumerUI --> ListingService
    ConsumerUI --> ReservationService
    ProviderUI --> ListingService
    ProviderUI --> MLService
    ProviderUI --> PricingService
    NGOUI --> MatchingService
    AdminUI --> AuthService

    ReservationService --> DB
    ReservationService --> Cache
    ListingService --> DB
    ListingService --> Cache
    ExpirationWorker --> DB
```

---

## 3. Technology Stack

| Layer | Technologies | Key Responsibilities |
|---|---|---|
| **Frontend** | Next.js 14, React 18, TypeScript, Tailwind CSS, Lucide Icons | Editorial UI, Dark/Light Theme, Spoilage Radar, Lifecycle Pipeline, Role Dashboards |
| **Backend** | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0 | High-performance async REST API, `/api/v1/shelflife/*`, background escalation worker |
| **AI Engine (`ai_engine/`)** | XGBoost, Scikit-learn, ChromaDB, LangGraph | Spoilage risk & unsold-units ML, metadata-filtered RAG KB, 3-node agent orchestration |
| **Database** | PostgreSQL / SQLite (zero-docker fallback) | ACID transactions, `inventory_batches`, `flash_specials`, `rescue_escalations`, `food_listings` |
| **Caching & Concurrency** | In-memory thread-safe cache & mutex locks | Distributed lock simulation, sliding-window rate limiting, proximity query caching |
| **Testing & CI** | Pytest, Vitest, React Testing Library, GitHub Actions | Phased AI/API tests (`test/`), concurrency tests (`backend/tests/`), UI tests (`frontend/`) |

---

## 4. Concurrency & Inventory Protection Strategy

### The Core Invariant
> If a listing has `remaining_quantity = 10`, and 50 simultaneous users attempt to reserve it concurrently, the system must **NEVER** allow more than 10 successful reservations. The final inventory must **NEVER** become negative.

### Implementation Architecture
ResQMeal prevents over-allocation at the database engine level via **atomic conditional SQL execution**:

```python
# Atomic Execution:
stmt = (
    update(FoodListing)
    .where(FoodListing.id == listing_id)
    .where(FoodListing.remaining_quantity >= quantity)
    .where(FoodListing.status == ListingStatus.ACTIVE)
    .values(
        remaining_quantity=FoodListing.remaining_quantity - quantity,
        status=case(
            (FoodListing.remaining_quantity - quantity == 0, ListingStatus.SOLD_OUT),
            else_=ListingStatus.ACTIVE
        )
    )
)
result = db.execute(stmt)

if result.rowcount == 0:
    # Inventory was exhausted by a concurrent transaction
    raise HTTPException(status_code=409, detail="INSUFFICIENT_INVENTORY")
```

### Concurrency Stress Test Proof
ResQMeal includes an automated multi-threaded test (`backend/tests/test_concurrency_reservation.py`) that fires 50 concurrent worker threads against a single inventory of 10 items:
- **Total Requests**: 50
- **Successful Bookings**: Exactly 10
- **Rejected with 409 Conflict**: Exactly 40
- **Final Inventory**: Exactly 0 (No negative oversell)

---

## 5. In-Memory Caching & Rate Limiting (Zero-Redis Architecture)

To ensure the project runs seamlessly out-of-the-box in local environments without requiring an external Redis daemon or Docker container, ResQMeal employs an **in-memory thread-safe caching and locking service**:

1. **Nearby Listings Geospatial Cache**:
   - Geospatial proximity calculations are cached by coordinate grid and radius (TTL: 60s) to absorb repeat consumer searches during peak evening windows.
2. **Distributed Reservation Mutex Lock**:
   - Simulates atomic mutex locking (`lock:reserve_listing_{id}`) to coordinate listing locks under high-throughput request spikes and prevent database row thrashing.
3. **Sliding-Window Rate Limiting**:
   - Critical endpoints (`POST /api/v1/reservations`) enforce rate limiting (`30 req/min/IP`) to protect against bot scalping and denial-of-service attempts.
4. **Thread-Safe Concurrency**:
   - Protected via Python `threading.Lock()` to maintain thread safety across concurrent requests.

---

## 6. AI / Machine Learning Features

### AI Feature #1: Scikit-Learn Surplus Prediction
- **Model**: `RandomForestRegressor` with cross-validation.
- **Operational Features**: Food category, day of week, month, production volume, original price, holiday flag, and real-time weather conditions (rain reduces bakery footfall by 25%).
- **Transparent Evaluation Metrics**: Shows real **MAE**, **RMSE**, and **R²** score.
- **Output**: Expected surplus interval (e.g. `18 - 24 items`) and actionable waste risk tier (`LOW`, `MEDIUM`, `HIGH`).

### AI Feature #2: Algorithmic Dynamic Pricing
- **Inputs**: Original price, remaining portions, minutes until pickup deadline, day of week, and historical demand factor.
- **Formula**: Combines base surplus discount (35%) with an exponential urgency decay curve as closing time approaches (<120m -> <60m -> <30m) and inventory velocity pressure.
- **Protection Floor**: Enforces a minimum recovery floor (at least 20% of original price) to guarantee provider revenue.

### AI Feature #3: Food Image & Metadata Assistant
- Analyzes food photo / keyword cues to extract structured taxonomy: title, food category (`MEALS`, `BAKERY`, `PRODUCE`, etc.), dietary tags (`Veg / Non-Veg`), and portion estimates.
- **Human-in-the-Loop Safeguard**: Mandates explicit provider confirmation before any AI-generated metadata is published.

### AI Feature #4: Multi-Factor Smart NGO Matching
Computes a transparent composite compatibility score (0 - 100) between donation listings and NGO shelters:
$$\text{MatchScore} = (\text{Distance} \times 0.30) + (\text{Urgency} \times 0.25) + (\text{DietaryPreference} \times 0.20) + (\text{CapacityFit} \times 0.15) + (\text{PickupCompatibility} \times 0.10)$$

### AI Feature #5: ShelfLife Two-Stage AI Engine (`ai_engine/`)
- **XGBoost Spoilage & Demand Forecasting (`ai_engine/ml/`):** Predicts `spoilage_risk_score` (0.0–1.0) and `predicted_unsold_units` from POS sales velocity, batch remaining ratio, hours to expiry, storage temperature, day of week, holidays, and weather.
- **Metadata-Filtered RAG Knowledge Base (`ai_engine/rag/`):** ChromaDB vector store indexing merchant repurposing recipes, allergen matrices, and FSSAI food-safety donation rules (`FSSAI-BAK-01`, `FSSAI-MEA-01`, `FSSAI-DAI-01`, `FSSAI-PRO-01`, `FSSAI-GEN-01`).
- **3-Node LangGraph Pipeline (`ai_engine/agents/`):**
  1. **Inventory Triage Agent:** Routes batches into `TIER_1_FLASH_SPECIAL` (12–48h out), `TIER_2_RESCUE_ESCALATION` (≤12h out), or `HEALTHY`.
  2. **Flash Special Agent:** Queries Recipe/Allergen RAG and generates margin-protected dynamic specials (`unit_cost * 1.15` floor).
  3. **Rescue Escalation Agent:** Validates batches against Food-Safety RAG thresholds and creates structured ResQMeal `DONATION` listings.

---

## 7. Database Schema

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│      users      │───1:1─│    providers    │───1:N─│  food_listings  │
│-----------------│       │-----------------│       │-----------------│
│ id              │       │ id              │       │ id              │
│ email (UQ)      │       │ user_id (FK)    │       │ provider_id(FK) │
│ hashed_password │       │ business_name   │       │ title           │
│ full_name       │       │ business_type   │       │ category        │
│ role (ENUM)     │       │ fssai_license   │       │ quantity        │
│ is_active       │       │ address         │       │ remaining_qty   │
│ created_at      │       │ latitude, long  │       │ original_price  │
└────────┬────────┘       └─────────────────┘       │ surplus_price   │
         │                                          │ listing_type    │
         │1:1                                       │ pickup_start    │
┌────────┴────────┐                                 │ pickup_end      │
│      ngos       │                                 │ expiry_time     │
│-----------------│                                 │ status (ENUM)   │
│ id              │                                 └────────┬────────┘
│ user_id (FK)    │                                          │
│ org_name        │                                          │1:N
│ reg_number      │                                 ┌────────┴────────┐
│ capacity_meals  │                                 │  reservations   │
└─────────────────┘                                 │-----------------│
                                                    │ id              │
                                                    │ listing_id (FK) │
                                                    │ user_id (FK)    │
                                                    │ quantity        │
                                                    │ status (ENUM)   │
                                                    │ pickup_code(UQ) │
                                                    │ expires_at      │
                                                    └────────┬────────┘
                                                             │1:1
                                                    ┌────────┴────────┐
                                                    │   impact_logs   │
                                                    │-----------------│
                                                    │ id              │
                                                    │ reservation_id  │
                                                    │ meals_rescued   │
                                                    │ co2_prevented_kg│
                                                    │ money_saved     │
                                                    └─────────────────┘
```

---

## 8. Role-Based Access & Demo Credentials

ResQMeal includes built-in seed accounts for quick 1-click evaluation:

| Role | Demo Email | Password | Access Rights |
|---|---|---|---|
| **Consumer** | `consumer@resqmeal.com` | `Consumer@1234` | Browse nearby surplus, filter radius, reserve meals, get pickup QR codes |
| **Provider** | `provider@bakery.com` | `Provider@1234` | Manage food inventory, run AI dynamic pricing, verify storefront pickup codes |
| **NGO** | `ngo@feedhope.org` | `Ngo@1234` | Claim 100% free community food donations, schedule shelter collections |
| **Admin** | `admin@resqmeal.com` | `Admin@1234` | System health observability, background expiration trigger, platform metrics |

---

## 9. Local Setup & Execution Guide

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm

### One-Command Full-Stack Startup (Recommended)
```bash
# From repository root (D:\Project\ResQMeal)
# 1. Install Python dependencies (backend + ai_engine)
.\venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r ai_engine/requirements.txt

# 2. Install root & frontend Node dependencies
npm install
npm --prefix frontend install

# 3. Launch both FastAPI (:8000) and Next.js (:3000)
npm run dev
```

### Manual Setup (Backend & Frontend Separately)
```bash
# Backend (from repository root)
.\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000

# Frontend (in a second terminal)
cd frontend
npm run dev
```
- **Web App**: `http://localhost:3000`
- **ShelfLife AI Control Center**: `http://localhost:3000/provider/shelflife`
- **Backend API**: `http://localhost:8000`
- **Interactive Swagger Docs**: `http://localhost:8000/docs`
- **Health Endpoint**: `http://localhost:8000/health`

---

## 10. Running Tests & Benchmarks

ResQMeal + ShelfLife AI includes **three automated test suites** (also enforced via GitHub Actions in `.github/workflows/ci.yml`):

```bash
# 1. Phased ShelfLife AI & API tests (ML, Models, RAG, LangGraph Agents, /api/v1/shelflife/*)
.\venv\Scripts\python.exe -m pytest test -v

# 2. ResQMeal Core Regression & Concurrency Suite (11 tests)
$env:PYTHONPATH="D:\Project\ResQMeal\backend"; .\venv\Scripts\python.exe -m pytest backend/tests -v

# 3. Frontend TypeScript Check & Vitest Component Suite
cd frontend
npx tsc --noEmit
npm test
```

### Test Coverage Highlights:
1. **Multi-Threaded Concurrency Test (`test_concurrency_reservation.py`)**:
   - Spawns 20 worker threads executing 50 concurrent reservation requests against a limited stock of 10 items.
   - Proves exactly 10 requests succeed, 40 are rejected with `409 Conflict`, and final database inventory remains exactly 0 (no negative values).
2. **Geospatial & Bounding Box Math (`test_geospatial.py`)**:
   - Validates Haversine spherical distance calculations and spatial bounding box queries.
3. **Core API Endpoints & Notifications (`test_api_endpoints.py`)**:
   - Tests health checks, dietary filtering (`Pure Veg` vs `Non-Veg` separation), and full lifecycle of in-app notifications (retrieval, individual read, batch mark-all-read, unread badge counter).
4. **Authentication & Cryptography (`test_auth.py`)**:
   - Tests BCrypt salt hashing, timing attack resistance, and JWT token claims/decoding.
5. **Machine Learning & Dynamic Pricing (`test_ai_services.py`)**:
   - Verifies Random Forest regression metrics (MAE/RMSE/R²) and dynamic time-decay pricing curves.

### Automated Load & Stress Benchmark Script:
```bash
python load_tests/concurrent_reservations_stress.py --url http://localhost:8000 --listing-id 1 --concurrency 25 --requests 50
```

---

## 11. Engineering Scope & Architectural Limitations

In alignment with practical software engineering portfolio goals, certain heavyweight enterprise distributed components were intentionally streamlined:

1. **Redis Substituted with Thread-Safe In-Memory Cache**:
   - Rather than requiring a separate Redis daemon installation or container on the evaluator's system, caching, rate limiting, and mutex locking are handled in-memory within Python. In high-traffic distributed deployments across multiple servers, this layer can be switched directly to a multi-node Redis cluster.
2. **Kafka Replaced with Asynchronous Event Workers**:
   - Background reservation expiration and status updates are managed by native **FastAPI async background tasks**. In large enterprise architectures, this pattern scales into an Apache Kafka event bus.
3. **Zero-Docker Database Resilience**:
   - Supports production PostgreSQL + PostGIS, while embedding a resilient zero-setup SQLite database with Haversine spherical math so evaluators can run the project immediately with `venv`.
4. **Food Safety Disclaimers**:
   - All food listings mandate preparation timestamps, best-before deadlines, and FSSAI commercial compliance fields. The platform enforces commercial provider accountability for food freshness.

---

## 12. Author & License

Developed as a software engineering portfolio project by **Kritan Lamichhane**.  
Licensed under the [MIT License](LICENSE).
