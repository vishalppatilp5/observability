#!/bin/bash
# EC2 Setup Script for Docker Testing

set -e

echo "🚀 Setting up Docker environment on EC2..."

# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install git
sudo yum install -y git

echo "✅ Docker setup complete!"
echo "Please log out and log back in for Docker permissions to take effect."