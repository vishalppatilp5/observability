from locust import HttpUser, task, between

class APIUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Setup test data"""
        self.user_id = None
    
    @task(3)
    def get_health(self):
        """Test health endpoint"""
        self.client.get("/health")
    
    @task(2)
    def create_user(self):
        """Test user creation"""
        response = self.client.post("/api/v1/users", json={
            "name": "Load Test User",
            "email": f"loadtest{self.user_id or 'temp'}@example.com"
        })
        if response.status_code == 201:
            self.user_id = response.json()["id"]
    
    @task(5)
    def list_users(self):
        """Test user listing"""
        self.client.get("/api/v1/users")
    
    @task(2)
    def get_user(self):
        """Test getting specific user"""
        if self.user_id:
            self.client.get(f"/api/v1/users/{self.user_id}")
    
    @task(1)
    def get_metrics(self):
        """Test metrics endpoint"""
        self.client.get("/metrics")