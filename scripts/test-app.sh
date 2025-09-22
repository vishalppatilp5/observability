#!/bin/bash
# Test Application Script

set -e

echo "🧪 Testing SRE API Application..."

# Start the application
echo "Starting application stack..."
docker-compose up -d

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 30

# Test health endpoint
echo "Testing health endpoint..."
curl -f http://localhost:8080/health || exit 1

# Test readiness endpoint
echo "Testing readiness endpoint..."
curl -f http://localhost:8080/ready || exit 1

# Test user creation
echo "Testing user creation..."
USER_RESPONSE=$(curl -s -X POST http://localhost:8080/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Test User","email":"test@example.com"}')

USER_ID=$(echo $USER_RESPONSE | grep -o '"id":[0-9]*' | cut -d':' -f2)

# Test user retrieval
echo "Testing user retrieval..."
curl -f http://localhost:8080/api/v1/users/$USER_ID || exit 1

# Test metrics endpoint
echo "Testing metrics endpoint..."
curl -f http://localhost:8080/metrics || exit 1

# Show service status
echo "Service status:"
docker-compose ps

echo "✅ All tests passed!"
echo "🌐 Access the application at: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):8080"
echo "📊 Grafana: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):3000 (admin/admin)"
echo "🔍 Jaeger: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):16686"