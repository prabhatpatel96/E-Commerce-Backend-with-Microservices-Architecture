
from locust import HttpUser, task, between
import random, json
class OrderLoad(HttpUser):
    wait_time = between(1, 3)
    @task
    def add_and_checkout(self):
        user_id = 1
        item = {"product_id": 1, "name": "Sample", "price": 10.0, "qty": random.randint(1,3)}
        self.client.post(f"/cart/{user_id}/add", json=item)
        self.client.post(f"/orders/{user_id}/checkout")
