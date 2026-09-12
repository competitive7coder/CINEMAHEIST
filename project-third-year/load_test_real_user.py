import uuid
import random
from locust import HttpUser, task, between, events

class RealWorldUser(HttpUser):
    """
    Simulates real-world user behavior on CinemaHeist:
    - 40% Trending & Catalog Browsing (GET /api/v1/movies/trending)
    - 30% Multi-Filter Search (GET /api/v1/movies/search)
    - 15% Movie Detail / Trailer Metadata Requests (GET /api/v1/movies/{id})
    - 10% User Registrations (POST /api/v1/auth/register)
    - 5% API Health & Docs (GET /docs)
    """
    wait_time = between(0.1, 0.5)

    SEARCH_QUERIES = ["action", "comedy", "avengers", "batman", "interstellar", "matrix", "disney", "horror", "drama"]
    SAMPLE_MOVIE_IDS = [550, 299536, 603, 157336, 27205, 120, 24428, 671]

    @task(40)
    def browse_trending(self):
        with self.client.get(
            "/api/v1/movies/trending",
            catch_response=True,
            name="GET /movies/trending (Browsing Home)"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed with status code: {response.status_code}")

    @task(30)
    def search_movies(self):
        query = random.choice(self.SEARCH_QUERIES)
        with self.client.get(
            f"/api/v1/movies/search?query={query}",
            catch_response=True,
            name="GET /movies/search (Searching Catalog)"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed with status code: {response.status_code}")

    @task(15)
    def view_movie_detail(self):
        movie_id = random.choice(self.SAMPLE_MOVIE_IDS)
        with self.client.get(
            f"/api/v1/movies/{movie_id}",
            catch_response=True,
            name="GET /movies/{id} (Opening Detail / Trailer)"
        ) as response:
            if response.status_code in [200, 404]:
                response.success()
            else:
                response.failure(f"Failed with status code: {response.status_code}")

    @task(10)
    def register_user(self):
        unique_id = uuid.uuid4().hex[:8]
        payload = {
            "username": f"user_{unique_id}",
            "email": f"test_{unique_id}@cinemaheist.com",
            "password": "Password123!"
        }
        with self.client.post(
            "/api/v1/auth/register",
            json=payload,
            catch_response=True,
            name="POST /auth/register (User Signup)"
        ) as response:
            if response.status_code in [200, 201]:
                response.success()
            elif response.status_code == 400 and "already registered" in response.text:
                response.success()
            else:
                response.failure(f"Status {response.status_code}: {response.text[:100]}")

    @task(5)
    def check_docs(self):
        with self.client.get(
            "/docs",
            catch_response=True,
            name="GET /docs (Health Check)"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Status: {response.status_code}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    stats = environment.runner.stats.total
    print("\n" + "=" * 60)
    print("  REAL-WORLD MIXED USER LOAD TEST — SUMMARY")
    print("=" * 60)
    print(f"  Total Requests   : {stats.num_requests}")
    print(f"  Failed Requests  : {stats.num_failures}")
    print(f"  Avg RPS          : {stats.total_rps:.2f}")
    print(f"  Avg Response Time: {stats.avg_response_time:.2f} ms")
    print(f"  P99 Latency      : {stats.get_current_response_time_percentile(0.99):.2f} ms")
    print(f"  Min Latency      : {stats.min_response_time:.2f} ms")
    print(f"  Max Latency      : {stats.max_response_time:.2f} ms")
    print(f"  Failure Rate     : {stats.fail_ratio * 100:.2f}%")
    print("=" * 60 + "\n")
