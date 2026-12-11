"""
locustfile.py — Load Testing Script for CinemaHeist FastAPI Backend

Tests:
  - Trending movies (3-tier cache)
  - Movie details (in-memory + Redis + Singleflight + Rate Limiter)
  - Movie search (in-memory cache)

Run headless (30s, 100 concurrent users):
  locust -f locustfile.py --host=http://127.0.0.1:8000 --users 100 --spawn-rate 20 --run-time 30s --headless
"""

import random
from locust import HttpUser, task, between

SAMPLE_MOVIE_IDS = [27205, 157336, 155, 550, 680, 13, 120, 122, 603, 299536]
SAMPLE_QUERIES = ["inception", "interstellar", "batman", "matrix", "anime", "avengers"]


class CinemaHeistUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(3)
    def get_trending(self):
        self.client.get("/api/v1/movies/trending", name="/movies/trending")

    @task(5)
    def get_movie_details(self):
        movie_id = random.choice(SAMPLE_MOVIE_IDS)
        self.client.get(f"/api/v1/movies/details/{movie_id}", name="/movies/details/{id}")

    @task(2)
    def search_movies(self):
        q = random.choice(SAMPLE_QUERIES)
        self.client.get(f"/api/v1/movies/search?query={q}", name="/movies/search")
