# Deployment Guide

## 🚀 EC2 Docker Testing

### 1. Launch EC2 Instance
```bash
# Launch Amazon Linux 2 instance with security group allowing:
# - Port 22 (SSH)
# - Port 8080 (API)
# - Port 3000 (Grafana)
# - Port 16686 (Jaeger)
```

### 2. Setup Docker Environment
```bash
# SSH into EC2 instance
ssh -i your-key.pem ec2-user@your-ec2-ip

# Clone repository
git clone <your-repo-url>
cd python-sre-api

# Run setup script
./scripts/ec2-setup.sh

# Log out and back in for Docker permissions
exit
ssh -i your-key.pem ec2-user@your-ec2-ip
```

### 3. Test Application
```bash
cd python-sre-api

# Run test script
./scripts/test-app.sh

# Access endpoints:
# API: http://your-ec2-ip:8080
# Grafana: http://your-ec2-ip:3000 (admin/admin)
# Jaeger: http://your-ec2-ip:16686
```

## ☸️ EKS Deployment

### Prerequisites
- AWS CLI configured
- kubectl installed
- Docker installed locally

### 1. Deploy to EKS
```bash
# Run deployment script
./scripts/eks-deploy.sh

# This will:
# - Configure kubectl for your EKS cluster
# - Create ECR repository
# - Build and push Docker image
# - Deploy to Kubernetes
```

### 2. Verify Deployment
```bash
# Check pods
kubectl get pods -l app=python-sre-api

# Check service
kubectl get svc python-sre-api-service

# Check logs
kubectl logs -l app=python-sre-api

# Port forward for testing
kubectl port-forward svc/python-sre-api-service 8080:80
```

### 3. Test API
```bash
# Health check
curl http://localhost:8080/health

# Create user
curl -X POST http://localhost:8080/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"name":"EKS User","email":"eks@example.com"}'
```

## 🧹 Cleanup

### EC2 Cleanup
```bash
./scripts/cleanup.sh
```

### EKS Cleanup
```bash
kubectl delete -f k8s/
```

## 📊 Monitoring Access

### EC2
- **API**: `http://EC2_IP:8080`
- **Grafana**: `http://EC2_IP:3000`
- **Jaeger**: `http://EC2_IP:16686`
- **Prometheus**: `http://EC2_IP:9090`

### EKS
```bash
# Port forward services
kubectl port-forward svc/python-sre-api-service 8080:80
kubectl port-forward svc/grafana 3000:3000
kubectl port-forward svc/jaeger 16686:16686
```

## 🔧 Troubleshooting

### EC2 Issues
```bash
# Check Docker status
sudo systemctl status docker

# Check container logs
docker-compose logs api

# Check database connection
docker-compose exec db psql -U postgres -d sre_db -c "SELECT 1;"
```

### EKS Issues
```bash
# Check pod status
kubectl describe pod -l app=python-sre-api

# Check events
kubectl get events --sort-by=.metadata.creationTimestamp

# Check service endpoints
kubectl get endpoints
```