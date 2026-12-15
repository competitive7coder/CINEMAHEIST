# 🎬 CinemaHeist — Free OTT Movie Streaming Platform

<div align="center">

![CinemaHeist](https://img.shields.io/badge/CinemaHeist-OTT%20Platform-blue?style=for-the-badge&logo=netflix&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![IEEE](https://img.shields.io/badge/IEEE%20Access-Submitted-FF6B00?style=for-the-badge)

**A complete Netflix-style free OTT movie streaming platform with personalized AI recommendations, novel temporal decay, and multi-signal implicit feedback algorithms.**

🌐 **Live Website**: [https://www.cinemaheist.online](https://www.cinemaheist.online)

*Research paper submitted to IEEE Access*

[🚀 Features](#-features) • [🏗️ Architecture](#️-architecture) • [🤖 ML Engine](#-ml-engine) • [📊 Results](#-results) • [⚙️ Setup](#️-setup) • [🔬 Reproduce](#-reproduce-research-results)

</div>

---

## 🌟 Overview

CinemaHeist is a full-stack free OTT movie streaming platform built from scratch with a novel machine learning recommendation engine that goes beyond conventional approaches:

- **Remembers recency** — movies added to your watchlist recently matter more than old ones
- **Understands behavior** — watching a trailer signals different intent than just searching
- **Real system** — not just scripts, a complete working platform with 10,000 movies

---

## ⚡ System Design & Scalability Stack

Built to handle high-concurrency OTT traffic with **zero cascading failures** and **100+ req/s** throughput:

```mermaid
flowchart TB
    U["1M–10M Users\n(Web / Mobile)"] --> CDN["CDN Edge\n(React Bundle + Posters)"]
    U --> LB["Nginx Load Balancer\n(least_conn + WebSocket Upgrade)"]

    subgraph API_POOL ["Horizontal API Layer (Stateless FastAPI Workers)"]
        W1["FastAPI Worker 1"]
        W2["FastAPI Worker 2"]
        W3["FastAPI Worker N"]
    end

    LB --> W1
    LB --> W2
    LB --> W3

    subgraph READ_PATH ["3-Tier Read & Caching Path"]
        T1["Tier 1: In-Memory RAM\n(0ms Hit)"]
        T2["Tier 2: Upstash Redis\n(0.3s Cap + Async Write)"]
        T3["Tier 3: Resilience Layer\nSingleflight + Rate Limiter (35/s)\n+ 3-State Circuit Breaker"]
        TMDB["TMDB External API"]
        T1 -->|Miss| T2
        T2 -->|Miss| T3
        T3 -->|Protected Call| TMDB
    end

    subgraph WRITE_PATH ["Async Event-Driven Write Path"]
        K["Apache Kafka\n(Aiven SASL_SSL / Docker)\n+ asyncio.Queue Fallback"]
        C["Batch Consumer Worker\n(50 events / 2s)"]
        DB[("MongoDB Atlas\nB-Tree Compound Indexes\n(user_id, timestamp DESC)")]
        K --> C
        C -->|"insert_many()"| DB
    end

    API_POOL -->|"GET /movies, /recs"| READ_PATH
    API_POOL -->|"POST /activity (<1ms)"| K
```

| Layer | Implementation | Problem Solved |
|---|---|---|
| **Load Balancing** | `nginx.conf` (`least_conn` + WS upgrade) | Distributes traffic & Socket.IO connections across workers |
| **3-Tier Caching** | RAM (`0ms`) → Upstash Redis (`0.3s` cap) → Parallel TMDB | Cut recommendation & detail page load times from `10s+` to `<1.5s` |
| **API Resilience** | `Singleflight` + `TokenBucketRateLimiter` (`35/s`) + `CircuitBreaker` | Prevents `429` TMDB bans, deduplicates cold-cache storms, fails fast (`503`) in `0ms` |
| **Event Streaming** | `aiokafka` (`Aiven SASL_SSL` / Docker) + `asyncio.Queue` fallback | Decouples user clicks (`<1ms` response) & bulk-inserts `50` events/`2s` |
| **Database Indexing** | Beanie B-Tree compound indexes `(user_id, timestamp DESC)` | Converts $O(N)$ collection scans into $O(\log N)$ pre-sorted index scans |
| **Load Testing** | `locustfile.py` (**100 concurrent users**) | Verified **100.22 req/s**, **160ms median** (**440ms p95**), **0.00% error rate** |

---

## 🗄️ Database Design (MongoDB + Beanie ODM)

```mermaid
erDiagram
    users ||--o{ activities : "user_id (1-to-many)"
    users ||--o{ feedback : "user_id (optional)"

    users {
        ObjectId id PK "Unique identifier"
        string username "Display name"
        string email UK "Unique indexed login email"
        string password "Async bcrypt hash"
        int[] watchlist "TMDB movie IDs"
        dict watchlist_timestamps "movie_id -> added_at (C1 decay)"
        bool is_admin "Admin role flag"
        string reset_password_token "Sparse indexed OTP/token"
    }

    activities {
        ObjectId id PK "Unique event ID"
        ObjectId user_id FK "Indexed (user_id, timestamp DESC)"
        string action_type "watchlist | trailer | search | remove"
        int movie_id "TMDB movie ID"
        string movie_title "Movie title"
        datetime timestamp "Event UTC time"
    }

    feedback {
        ObjectId id PK "Feedback ID"
        ObjectId user_id FK "Linked user"
        string message "User feedback text"
        datetime created_at "Submission time"
    }

    notifications {
        ObjectId id PK "Notification ID"
        string title "Alert title"
        string message "Broadcast message"
        string target_url "Optional redirect link"
        datetime created_at "Created UTC time"
    }
```

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎬 10,000 Movies | Full catalog with posters, ratings, trailers via TMDB API |
| 🔍 Multi-Signal Search | Search with interactive genre filters, rating threshold sliders, and sorting |
| 📋 Watchlist | Personal watchlist with glassmorphic direct-delete hover triggers |
| 🎯 Recommendations | AI-powered hybrid TF-IDF + SVD recommendations |
| 🎞️ Trailers | Watch trailers directly in the app via VideoModal |
| 👤 Session Security | JWT Access/Refresh Token Rotation with silent background refresh |
| ⚡ Progressive Shell | Shimmer skeleton loading cards replacing blocking spinners |
| 🖼️ Avatar Upload | Direct profile picture upload via Cloudinary from settings |
| 👑 Admin Panel | Command center for user directory administration and global real-time event monitoring |
| 📊 Activity Feed | Real-time activity updates via Socket.IO |
| 🌙 Mood Filter | Recommendations by mood (intense, happy, romantic, scary) |
| 🏆 Genre Pages | Browse movies by genre using clean URL slugs (e.g., `/genre/comedy` instead of numeric IDs) with infinite scroll |
| 📊 Advanced Analytics | Personal dashboard with custom responsive SVG donut and trend line charts representing watchlist category distributions and weekly timelines |
| 🔔 Notification Center | Global header notification bell with unread badge count, live WebSockets-backed alerts, dynamic seeder, and administrative delete pathways |
| 📱 Responsive | Works on desktop, tablet, and mobile |
| 🔑 Password Reset | Forgot password with email OTP flow via Brevo |
| 📈 Dashboard | Personal dashboard with recommendations, activity feeds, and analytics modules |
| 🎥 Watch Modal | Watch movies with WatchMovieModal component |
| 📱 PWA Support | Installable mobile/desktop app wrapper with custom logos and offline caching |

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        CinemaHeist                               │
│                                                                  │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────┐  │
│  │   Frontend      │    │    Backend      │    │  ML Engine  │  │
│  │                 │    │                 │    │             │  │
│  │  React.js 18    │◄──►│  FastAPI        │◄──►│  TF-IDF     │  │
│  │  Bootstrap 5    │    │  Python 3.13    │    │  SVD        │  │
│  │  Socket.IO      │    │  MongoDB Atlas  │    │  Temporal   │  │
│  │  React Router   │    │  Beanie ODM     │    │  Decay      │  │
│  │  TMDB Images    │    │  JWT Auth       │    │  OMSIF      │  │
│  └─────────────────┘    └─────────────────┘    └─────────────┘  │
│                                                                  │
│  External Services:                                              │
│  • TMDB API        — movie data, posters, trailers               │
│  • Cloudinary      — user avatar image storage                   │
│  • Brevo           — email OTP for password reset                │
│  • MongoDB Atlas   — cloud database                              │
└──────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
CINEMAHEIST/
└── project-third-year/
    ├── README.md                         ← Project documentation
    ├── docker-compose.yml                ← Apache Kafka (KRaft) & Nginx Load Balancer
    ├── nginx.conf                        ← Nginx reverse-proxy & least_conn load balancer
    ├── locustfile.py                     ← Locust load test (100+ req/s, 0% errors)
    ├── load_test_signup.py               ← Locust signup endpoint load test script
    ├── requirements.txt                  ← Python dependencies
    ├── runtime.txt                       ← Python runtime version
    ├── .gitignore
    ├── LICENSE
    │
    ├── app/                              ← FastAPI Backend Application
    │   ├── main.py                       ← FastAPI entry point & CORS configuration
    │   ├── config.py                     ← Application settings & environment variables
    │   ├── security.py                   ← Password hashing (async bcrypt) & JWT auth
    │   ├── socket_manager.py             ← Socket.IO real-time event manager
    │   │
    │   ├── api/
    │   │   ├── deps.py                   ← Shared API dependencies & auth guards
    │   │   └── v1/
    │   │       ├── api.py                ← V1 API router aggregation
    │   │       └── endpoints/
    │   │           ├── auth.py           ← Login, signup, token refresh & password reset
    │   │           ├── movies.py         ← Search, movie details & AI recommendations
    │   │           ├── users.py          ← User watchlist & profile settings
    │   │           ├── activity.py       ← Log user interactions (4 signal types)
    │   │           ├── profile.py        ← Avatar upload (Cloudinary) & settings
    │   │           ├── feedback.py       ← User feedback submissions
    │   │           ├── admin.py          ← User administration & ML model retraining triggers
    │   │           ├── notifications.py  ← Real-time broadcasts & notification deletion
    │   │           └── stream.py         ← Video streaming / watch modal backend
    │   │
    │   ├── cache/
    │   │   └── redis.py                  ← Upstash Redis client & caching helper
    │   │
    │   ├── db/
    │   │   ├── base.py                   ← Beanie ODM document model registry
    │   │   └── session.py                ← MongoDB Atlas Motor async connection setup
    │   │
    │   ├── models/
    │   │   ├── user.py                   ← User Beanie model & watchlist timestamps
    │   │   ├── activity.py               ← Interaction log Beanie model (4 signals)
    │   │   ├── feedback.py               ← Feedback Beanie model
    │   │   └── notification.py           ← Notification Beanie model
    │   │
    │   ├── schemas/
    │   │   ├── user.py                   ← Pydantic user request/response schemas
    │   │   ├── token.py                  ← JWT Token response schemas
    │   │   └── movie.py                  ← Movie payload schemas
    │   │
    │   ├── utils/
    │   │   ├── email.py                  ← Brevo OTP email sender helper
    │   │   ├── cloudinary.py             ← Cloudinary image upload helper
    │   │   └── resilience.py             ← TokenBucketRateLimiter, CircuitBreaker, Singleflight
    │   │
    │   ├── services/
    │   │   └── activity_queue.py         ← Apache Kafka + asyncio.Queue batch write consumer
    │   │
    │   └── ml/                           ← Machine Learning Engine
    │       ├── engine.py                 ← Core hybrid recommendation engine (C1 + C2)
    │       ├── ablation_study_v4.py      ← Reproduces Table IV ablation study
    │       ├── sensitivity_analysis.py   ← Reproduces Table V parameter sensitivity
    │       ├── movielens_to_streamhub.py ← MovieLens 25M dataset converter
    │       ├── expand_dataset.py         ← TMDB 10,000 movie dataset builder
    │       ├── enrich_movies.py          ← Movie metadata enrichment script
    │       ├── add_language_column.py    ← Language attribute processor
    │       ├── movies.csv                ← Fallback movie dataset
    │       ├── movies_enriched.csv       ← Enriched 10,000 movie dataset (generated)
    │       └── movielens/
    │           ├── ratings.csv           ← Downloaded MovieLens ratings (623MB)
    │           └── links.csv             ← MovieLens to TMDB mapping
    │
    └── client/recommendation-system/    ← React Frontend Application (Vite 5)
        ├── src/
        │   ├── App.js                    ← React routes & app entry layout
        │   ├── index.js                  ← App DOM mount point
        │   ├── services/api.js           ← Axios instance with JWT refresh interceptors
        │   │
        │   ├── components/
        │   │   ├── auth/                 ← ForgotPassword, ResetPassword
        │   │   ├── common/               ← LoadingSpinner, VideoModal
        │   │   ├── dashboard/            ← ActivityFeed
        │   │   ├── home/                 ← HeroSection, HeroSlider
        │   │   ├── layout/               ← Navbar (bell dropdown), Footer, MainLayout
        │   │   └── movie/                ← MovieCard, MovieRow, MovieDetailModal,
        │   │                               Top10MovieCard, Top10Section, WatchMovieModal
        │   │
        │   ├── pages/
        │   │   ├── HomePage.js           ← Authenticated home view
        │   │   ├── PublicHome.js         ← Guest landing page
        │   │   ├── Dashboard.js          ← User dashboard with SVG analytics
        │   │   ├── SearchPage.js         ← Multi-filter movie search
        │   │   ├── MovieDetailPage.js    ← Movie details & trailer view
        │   │   ├── GenrePage.js          ← Genre browsing (slug URLs)
        │   │   ├── AdminDashboard.js     ← User administration & broadcast alerts
        │   │   ├── Login.js / Signup.js  ← Auth screens
        │   │   ├── ProfileSettings.js    ← User profile & avatar settings
        │   │   ├── AboutUs.js            ← About platform details
        │   │   └── ContactUs.js          ← Contact page
        │   │
        │   ├── hooks/
        │   │   └── useSEO.js             ← Custom dynamic SEO hook
        │   │
        │   ├── utils/
        │   │   ├── genres.js             ← Genre ID mapping utilities
        │   │   └── movieSlug.js          ← URL slug generator for movies
        │   │
        │   └── footer/
        │       ├── Footer.js             ← Global footer layout
        │       ├── Disclaimer.js         ← Disclaimer notice
        │       ├── Dmca.js               ← DMCA policy
        │       ├── FAQ.js                ← Frequently asked questions
        │       ├── PrivacyPolicy.js      ← Privacy policy statement
        │       ├── Termsofuse.js         ← Terms of use statement
        │       └── CareersPage.js        ← Careers page
```

---

## 🤖 ML Engine

The recommendation engine uses a **5-stage hybrid pipeline**:

```
User Watchlist + Interaction History
            │
            ▼
┌───────────────────────────────────────────────┐
│  Stage 1 — TF-IDF Content Scoring             │
│  Features: genre×3, director×3,               │
│            cast×2, keywords×2, overview×1     │
│  + Temporal Decay Weighting ← Contribution 1  │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  Stage 2 — SVD Collaborative Scoring          │
│  162,528 users × 10,000 movies                │
│  k = 50 latent factors                        │
│  + Per-Signal Confidence ← Contribution 2     │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  Stage 3 — Hybrid Blend                       │
│  score = 0.15 × content + 0.85 × collab       │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  Stage 4 — Recency Boost                      │
│  Up to 10% boost for recently released movies │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  Stage 5 — Genre Diversity Re-ranking         │
│  15% penalty per repeated genre in top-60     │
└───────────────────────────────────────────────┘
            │
            ▼
      Top-N Recommendations
```

### 🕐 Contribution 1 — Temporal Watchlist Decay

```
w_i = exp(-0.693 × days_ago / T_half)    T_half = 30 days

Added today    → w = 1.000  (full influence)
Added 7 days   → w = 0.857  (high)
Added 30 days  → w = 0.500  (half-life)
Added 90 days  → w = 0.125  (minimal)
Added 180 days → w = 0.016  (near zero)
```

### 🎯 Contribution 2 — OTT Multi-Signal Implicit Feedback

```
C_ui = 1 + α_k × r_ui
```

| Signal | Weight | Alpha | Confidence | Meaning |
|---|---|---|---|---|
| `added_to_watchlist` | 1.0 | 40 | 41.0 | Strongest intent |
| `trailer_watch` | 0.5 | 20 | 11.0 | Medium interest |
| `search_click` | 0.3 | 10 | 4.0 | Passive interest |
| `removed_from_watchlist` | -0.5 | 0 | -0.5 | Explicit rejection |

---

## 📊 Results

### Ablation Study

| Model | P@10 | R@10 | NDCG@10 |
|---|---|---|---|
| Random Baseline | 0.0061 | 0.0011 | 0.0065 |
| Popularity-Based | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF Content Only | 0.0631 | 0.0196 | 0.0731 |
| **SVD Collaborative Only** | **0.6071** | **0.2059** | **0.6624** |
| Base Hybrid | 0.3154 | 0.1234 | 0.3322 |
| Full System C1+C2 | 0.3148 | 0.1232 | 0.3315 |

### Dataset

| Statistic | Value |
|---|---|
| Total Logs | 21,031,333 |
| Unique Users | 162,528 |
| Movies | 10,000 |
| Source | MovieLens 25M |

---

## ⚙️ Setup

### Prerequisites

```
Python 3.10+        Node.js 18+
MongoDB Atlas       TMDB API key (free)
Cloudinary account  Brevo account (free)
```

### Backend Setup

1. **Clone the repository and enter the project folder**:
   ```bash
   git clone https://github.com/competitive7coder/CINEMAHEIST.git
   cd CINEMAHEIST/project-third-year
   ```

2. **Create and activate a Python virtual environment** *(Recommended)*:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**:
   Create a file named `app/.env` with the following variables:
   ```env
   ALGORITHM=HS256
   JWT_SECRET=your_secret_here
   MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/cinemaheist
   TMDB_API_KEY=your_tmdb_key
   FRONTEND_URL=http://localhost:5173
   CLIENT_URL=http://localhost:5173
   BACKEND_URL=http://localhost:8000
   CLOUDINARY_API_KEY=your_key
   CLOUDINARY_API_SECRET=your_secret
   CLOUDINARY_CLOUD_NAME=your_name
   BREVO_API_KEY=your_brevo_key
   SEND_FROM_EMAIL=your@email.com
   PORT=8000
   NODE_ENV=development
   DOCS_ENABLED=true
   SOCKET_DEBUG=false
   ML_SERVICE_URL=http://localhost:8000
   ```

5. **Start the FastAPI Server**:
   ```bash
   # Development mode (auto-reload):
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

   # Production mode (high performance, 4 workers):
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
   ```

   - **Backend API**: `http://localhost:8000`
   - **Interactive API Docs (Swagger)**: `http://localhost:8000/docs`

### Frontend Setup

1. **Navigate to the frontend directory**:
   ```bash
   cd client/recommendation-system
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Start the Development Server**:
   ```bash
   npm start
   ```

   - **Frontend App**: `http://localhost:5173` (Default Vite port)

### 📱 Progressive Web App (PWA)

CinemaHeist is configured as a fully installable mobile and desktop application featuring:

*   **🖥️ Standalone Interface**: Opens in its own dedicated window without browser toolbars, navigation buttons, or URL bars, functioning exactly like a native app.
*   **⚡ Instant Loading (App Shell)**: Caches static code locally (HTML, CSS, JS) so the application loads instantly, even on slow connections.
*   **🎨 Custom Adaptive Branding**: Implements launch splash screens, theme color matches, and responsive app icons that automatically adapt to mobile grids.
*   **🔄 Auto-Update Sync**: Silently fetches and activates new app updates in the background when code changes are deployed, ensuring you're always running the latest version.


### ML Dataset

```bash
cd app/ml

# 1. Generate movies (30-60 min)
python expand_dataset.py --target 10000

# 2. Download MovieLens 25M → https://grouplens.org/datasets/movielens/25m/
#    Place ratings.csv + links.csv in app/ml/movielens/

# 3. Convert to CinemaHeist format
python movielens_to_streamhub.py
```

---

## 🔬 Reproduce Research Results

```bash
cd app/ml

# Table IV — Ablation Study (~10 min)
python ablation_study_v4.py
# → ablation_results.txt

# Table V — Sensitivity Analysis (~15 min)
python sensitivity_analysis.py
# → sensitivity_results.txt
```

> `movies_enriched.csv` and `ml_activity_logs.csv` are not in the repo (too large).
> Generate them using the ML Dataset setup steps above.

---

## 📚 Research Paper

> **"Temporal Watchlist Decay and OTT-Specific Multi-Signal Implicit Feedback for Hybrid Movie Recommendation in Streaming Platforms"**
> Submitted to **IEEE Access** | Author: Protyush Ghorui, MCKV Institute of Engineering

---

## 👤 Author

**Protyush Ghorui**
Department of Information Technology, MCKV Institute of Engineering, Hooghly, India
<br> ghorui.protyushraj@gmail.com

---

<div align="center">

⭐ Star this repo if it helped you!

</div>