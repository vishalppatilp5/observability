
"""Configuration management for the SRE API service."""

import os
from functools import lru_cache
from typing import Optional

from pydantic import BaseSettings, validator


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Application
    app_name: str = "sre-api-service"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/sre_db"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Server
    host: str = "0.0.0.0"
    port: int = 8080
    workers: int = 1
    reload: bool = False

    # Security
    secret_key: str = "super-secret-key-change-in-production"
    access_token_expire_minutes: int = 30

    # Monitoring
    metrics_path: str = "/metrics"
    enable_metrics: bool = True
    enable_tracing: bool = True
    jaeger_endpoint: str = "http://localhost:14268/api/traces"

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds

    # CORS
    cors_origins: list = ["*"]
    cors_methods: list = ["*"]
    cors_headers: list = ["*"]

    @validator('cors_origins', pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @validator('log_level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Invalid log level. Must be one of: {valid_levels}')
        return v.upper()

    @validator('environment')
    def validate_environment(cls, v):
        valid_envs = ['development', 'staging', 'production']
        if v not in valid_envs:
            raise ValueError(f'Invalid environment. Must be one of: {valid_envs}')
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()


# Environment-specific configurations
class DevelopmentConfig(Settings):
    debug: bool = True
    reload: bool = True
    log_level: str = "DEBUG"


class ProductionConfig(Settings):
    debug: bool = False
    reload: bool = False
    log_level: str = "INFO"
    workers: int = 4


class TestingConfig(Settings):
    environment: str = "testing"
    database_url: str = "postgresql://postgres:password@localhost:5432/test_db"
    enable_metrics: bool = False
    enable_tracing: bool = False


def get_config_by_env(env: str) -> Settings:
    """Get configuration based on environment."""
    configs = {
        'development': DevelopmentConfig,
        'production': ProductionConfig,
        'testing': TestingConfig
    }

    config_class = configs.get(env, Settings)
    return config_class()
