
import asyncio
import logging
import os
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

import asyncpg
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
import structlog

# Configuration
class Settings(BaseSettings):
    app_name: str = "sre-api-service"
    app_version: str = "1.0.0"
    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql://user:password@localhost:5432/sre_db"

    # Monitoring
    jaeger_endpoint: str = "http://localhost:14268/api/traces"
    metrics_path: str = "/metrics"

    # Server
    host: str = "0.0.0.0"
    port: int = 8080
    reload: bool = False

    class Config:
        env_file = ".env"

settings = Settings()

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Prometheus Metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total number of HTTP requests',
    ['method', 'endpoint', 'status_code']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'Duration of HTTP requests in seconds',
    ['method', 'endpoint']
)

active_connections = Gauge(
    'active_connections',
    'Number of active connections'
)

db_connections_active = Gauge(
    'db_connections_active',
    'Number of active database connections'
)

# OpenTelemetry setup
def setup_tracing():
    resource = Resource(attributes={
        SERVICE_NAME: settings.app_name
    })

    trace.set_tracer_provider(TracerProvider(resource=resource))

    jaeger_exporter = JaegerExporter(
        endpoint=settings.jaeger_endpoint,
    )

    span_processor = BatchSpanProcessor(jaeger_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

# Database connection pool
db_pool = None

async def get_db_pool():
    global db_pool
    if db_pool is None:
        db_pool = await asyncpg.create_pool(
            settings.database_url,
            min_size=5,
            max_size=20
        )
    return db_pool

async def get_db():
    pool = await get_db_pool()
    async with pool.acquire() as connection:
        yield connection

# Data Models
class User(BaseModel):
    id: Optional[int] = None
    name: str
    email: str
    created_at: Optional[datetime] = None

class UserCreate(BaseModel):
    name: str
    email: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str
    environment: str

# Application lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up application", service=settings.app_name)
    setup_tracing()
    await get_db_pool()

    yield

    # Shutdown
    logger.info("Shutting down application")
    if db_pool:
        await db_pool.close()

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="SRE API Service with comprehensive monitoring",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

# Instrument with OpenTelemetry
FastAPIInstrumentor.instrument_app(app)
AsyncPGInstrumentor().instrument()

# Middleware for metrics and logging
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start_time = datetime.utcnow()

    # Add correlation ID
    correlation_id = request.headers.get("X-Correlation-ID", f"req-{id(request)}")

    # Update active connections
    active_connections.inc()

    try:
        response = await call_next(request)

        # Calculate duration
        duration = (datetime.utcnow() - start_time).total_seconds()

        # Record metrics
        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=str(response.status_code)
        ).inc()

        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)

        # Log request
        logger.info(
            "HTTP request completed",
            method=request.method,
            path=str(request.url.path),
            status_code=response.status_code,
            duration=duration,
            correlation_id=correlation_id,
            user_agent=request.headers.get("user-agent")
        )

        # Add correlation ID to response
        response.headers["X-Correlation-ID"] = correlation_id

        return response

    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "HTTP request failed",
            method=request.method,
            path=str(request.url.path),
            duration=duration,
            correlation_id=correlation_id,
            error=str(e),
            exc_info=True
        )

        # Record error metrics
        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code="500"
        ).inc()

        raise
    finally:
        active_connections.dec()

# Health check endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for load balancer"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version=settings.app_version,
        environment=settings.environment
    )

@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    try:
        pool = await get_db_pool()
        async with pool.acquire() as connection:
            await connection.fetchval("SELECT 1")

        return {
            "status": "ready",
            "timestamp": datetime.utcnow(),
            "checks": {
                "database": "ok"
            }
        }
    except Exception as e:
        logger.error("Readiness check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service not ready")

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    db_connections_active.set(len(db_pool._queue._queue) if db_pool else 0)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

# API Routes
@app.post("/api/v1/users", response_model=User, status_code=201)
async def create_user(user: UserCreate, db=Depends(get_db)):
    """Create a new user"""
    try:
        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span("create_user") as span:
            span.set_attribute("user.email", user.email)

            query = """
                INSERT INTO users (name, email, created_at)
                VALUES ($1, $2, $3)
                RETURNING id, name, email, created_at
            """

            row = await db.fetchrow(
                query, 
                user.name, 
                user.email, 
                datetime.utcnow()
            )

            logger.info("User created", user_id=row['id'], email=user.email)

            return User(
                id=row['id'],
                name=row['name'],
                email=row['email'],
                created_at=row['created_at']
            )

    except Exception as e:
        logger.error("Failed to create user", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create user")

@app.get("/api/v1/users/{user_id}", response_model=User)
async def get_user(user_id: int, db=Depends(get_db)):
    """Get a user by ID"""
    try:
        query = "SELECT id, name, email, created_at FROM users WHERE id = $1"
        row = await db.fetchrow(query, user_id)

        if not row:
            raise HTTPException(status_code=404, detail="User not found")

        return User(
            id=row['id'],
            name=row['name'],
            email=row['email'],
            created_at=row['created_at']
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get user", user_id=user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get user")

@app.put("/api/v1/users/{user_id}", response_model=User)
async def update_user(user_id: int, user_update: UserUpdate, db=Depends(get_db)):
    """Update a user"""
    try:
        # Check if user exists
        existing_user = await db.fetchrow("SELECT id FROM users WHERE id = $1", user_id)
        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")

        # Build dynamic update query
        updates = []
        values = []
        counter = 1

        if user_update.name is not None:
            updates.append(f"name = ${counter}")
            values.append(user_update.name)
            counter += 1

        if user_update.email is not None:
            updates.append(f"email = ${counter}")
            values.append(user_update.email)
            counter += 1

        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")

        values.append(user_id)
        query = f"""
            UPDATE users 
            SET {', '.join(updates)}, updated_at = NOW()
            WHERE id = ${counter}
            RETURNING id, name, email, created_at
        """

        row = await db.fetchrow(query, *values)

        logger.info("User updated", user_id=user_id)

        return User(
            id=row['id'],
            name=row['name'],
            email=row['email'],
            created_at=row['created_at']
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update user", user_id=user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update user")

@app.delete("/api/v1/users/{user_id}")
async def delete_user(user_id: int, db=Depends(get_db)):
    """Delete a user"""
    try:
        result = await db.execute("DELETE FROM users WHERE id = $1", user_id)

        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="User not found")

        logger.info("User deleted", user_id=user_id)

        return {"message": "User deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete user", user_id=user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete user")

@app.get("/api/v1/users", response_model=List[User])
async def list_users(skip: int = 0, limit: int = 100, db=Depends(get_db)):
    """List all users with pagination"""
    try:
        query = """
            SELECT id, name, email, created_at 
            FROM users 
            ORDER BY created_at DESC 
            LIMIT $1 OFFSET $2
        """

        rows = await db.fetch(query, limit, skip)

        return [
            User(
                id=row['id'],
                name=row['name'],
                email=row['email'],
                created_at=row['created_at']
            )
            for row in rows
        ]

    except Exception as e:
        logger.error("Failed to list users", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list users")

# Graceful shutdown handler
def signal_handler(signum, frame):
    logger.info("Received signal, shutting down gracefully", signal=signum)
    sys.exit(0)

if __name__ == "__main__":
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Configure logging
    logging.basicConfig(level=getattr(logging, settings.log_level.upper()))

    # Run the application
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_config=None  # Use our structured logging
    )
