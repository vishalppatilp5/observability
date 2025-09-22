#!/bin/bash
# Cleanup Script

echo "🧹 Cleaning up resources..."

# Stop Docker Compose
echo "Stopping Docker Compose..."
docker-compose down -v

# Clean up EKS resources
echo "Cleaning up EKS resources..."
kubectl delete -f k8s/ --ignore-not-found=true

echo "✅ Cleanup complete!"