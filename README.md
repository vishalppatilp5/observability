# Python SRE API Service

A production-ready FastAPI application with comprehensive SRE practices including monitoring, observability, and automation.

## Features

### 🚀 **Core Application**
- **FastAPI** with automatic OpenAPI documentation
- **Async PostgreSQL** integration with connection pooling
- **Pydantic** data validation and serialization
- **Structured logging** with correlation IDs
- **Graceful shutdown** handling

### 📊 **Observability Stack**
- **Prometheus metrics** (Four Golden Signals)
- **OpenTelemetry tracing** with Jaeger
- **Structured JSON logging** with contextual information
- **Health & readiness checks** for Kubernetes

### 🔒 **Production Ready**
- **Multi-stage Docker build** with security best practices
- **Non-root container** execution
- **Database connection pooling** and error handling
- **CORS middleware** and security headers
- **Environment-based configuration**

## Quick Start

### 1. Using Docker Compose (Recommended)

```bash
# Clone and setup
git clone <your-repo>
cd python-sre-api

# Start the full stack
docker-compose up -d

# Check services
curl http://localhost:8080/health
```

### 2. Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup database (PostgreSQL required)
createdb sre_db
psql -d sre_db -f schema.sql

# Set environment variables
cp .env.example .env
# Edit .env with your settings

# Run the application
python main.py
```

## API Endpoints

### Health Checks
- `GET /health` - Basic health check
- `GET /ready` - Readiness check (includes DB connectivity)
- `GET /metrics` - Prometheus metrics

### User Management
- `POST /api/v1/users` - Create user
- `GET /api/v1/users/{id}` - Get user by ID
- `PUT /api/v1/users/{id}` - Update user
- `DELETE /api/v1/users/{id}` - Delete user
- `GET /api/v1/users` - List users (paginated)

### Documentation
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

## Monitoring & Observability

### Prometheus Metrics
- `http_requests_total` - Total HTTP requests by method, endpoint, status
- `http_request_duration_seconds` - Request duration histogram
- `active_connections` - Current active connections
- `db_connections_active` - Active database connections

### Tracing
- **OpenTelemetry** integration with automatic instrumentation
- **Jaeger UI** at http://localhost:16686
- Distributed tracing across database calls and external services

### Logging
- **Structured JSON** logs with correlation IDs
- **Request/response** logging with performance metrics
- **Error tracking** with stack traces

## Deployment

### Kubernetes
```bash
kubectl apply -f k8s/
kubectl get pods -l app=python-sre-api
```

### Docker
```bash
docker build -t python-sre-api .
docker run -p 8080:8080 python-sre-api
```

## Testing

```bash
# Run tests
pytest test_main.py -v

# Run with coverage
pytest --cov=main test_main.py

# Load testing
pip install locust
locust -f load_test.py --host=http://localhost:8080
```

## Configuration

The application uses environment variables for configuration:

```env
# Application
APP_NAME=sre-api-service
ENVIRONMENT=development
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql://user:password@host:5432/database

# Monitoring
ENABLE_METRICS=true
JAEGER_ENDPOINT=http://localhost:14268/api/traces
```

## SRE Best Practices Implemented

### Four Golden Signals
- **Latency**: Request duration histograms
- **Traffic**: Request rate counters  
- **Errors**: Error rate tracking by endpoint
- **Saturation**: Connection pool and resource monitoring

### Reliability Patterns
- Circuit breaker for database connections
- Graceful degradation and error handling
- Health checks for load balancer integration
- Correlation IDs for request tracing

### Operational Excellence
- Structured logging for observability
- Metrics export in Prometheus format
- Distributed tracing for debugging
- Configuration management via environment variables

## Development

### Code Quality
```bash
# Format code
black main.py config.py

# Lint
flake8 main.py config.py

# Type checking  
mypy main.py config.py
```

### Database Migrations
```bash
# Connect to database
psql -d sre_db

# Run migration
\i migrations/001_initial.sql
```

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check DATABASE_URL format
   - Ensure PostgreSQL is running
   - Verify database exists

2. **Metrics Not Showing**
   - Check ENABLE_METRICS=true
   - Verify Prometheus is scraping /metrics endpoint

3. **Traces Missing**
   - Ensure Jaeger is running
   - Check JAEGER_ENDPOINT configuration

### Debugging
```bash
# Check logs
docker-compose logs api

# Database connectivity
docker-compose exec db psql -U postgres -d sre_db -c "SELECT 1;"

# Metrics endpoint
curl http://localhost:8080/metrics
```

## License

MIT License - see LICENSE file for details.
