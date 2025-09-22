#!/bin/bash
# EKS Deployment Script

set -e

CLUSTER_NAME="vishal_cluster"
REGION="eu-west-1"
ACCOUNT_ID="339713054989"
ECR_REPO="sre-api-service"

echo "🚀 Deploying to EKS cluster: $CLUSTER_NAME"

# Configure kubectl for EKS
echo "Configuring kubectl..."
aws eks update-kubeconfig --region $REGION --name $CLUSTER_NAME

# Create ECR repository if it doesn't exist
echo "Creating ECR repository..."
aws ecr describe-repositories --repository-names $ECR_REPO --region $REGION || \
aws ecr create-repository --repository-name $ECR_REPO --region $REGION

# Get ECR login token
echo "Logging into ECR..."
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

# Build and tag image
echo "Building Docker image..."
docker build -t $ECR_REPO:latest .
docker tag $ECR_REPO:latest $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$ECR_REPO:latest

# Push to ECR
echo "Pushing image to ECR..."
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$ECR_REPO:latest

# Update Kubernetes manifests with ECR image
sed -i.bak "s|python-sre-api:latest|$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$ECR_REPO:latest|g" k8s/deployment.yaml

# Deploy to EKS
echo "Deploying to EKS..."
kubectl apply -f k8s/

# Wait for deployment
echo "Waiting for deployment to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/python-sre-api

# Get service endpoint
echo "Getting service endpoint..."
kubectl get services python-sre-api-service

echo "✅ Deployment complete!"
echo "🔍 Check pods: kubectl get pods -l app=python-sre-api"
echo "📊 Check logs: kubectl logs -l app=python-sre-api"