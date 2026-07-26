import random
from locust import HttpUser, task, between

class VeloxUser(HttpUser):
    wait_time = between(0.001, 0.01)

    @task
    def predict(self):
        user_id = f"user_{random.randint(1, 50)}"
        self.client.get(f"/predict/{user_id}")
