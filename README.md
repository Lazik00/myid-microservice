# MyID OAuth2 Microservice

Production-ready microservice for MyID OAuth2 authentication with comprehensive monitoring, security, and scalability features.

## Features

- **OAuth2 with PKCE**: Secure OAuth2 authentication flow with PKCE (Proof Key for Code Exchange)
- **Async Architecture**: Built on FastAPI with async/await for high performance
- **Database**: PostgreSQL with SQLAlchemy ORM and Alembic migrations
- **Caching**: Redis for session management and rate limiting
- **Monitoring**: Prometheus metrics and Grafana dashboards
- **Security**: Rate limiting, CORS, secure headers, JWT tokens
- **Logging**: Structured JSON logging with multiple levels
- **Docker**: Full containerization with Docker Compose
- **Testing**: Comprehensive test suite with pytest

## Architecture

```
myid-microservice/
├── app/
│   ├── api/           # API routes and schemas
│   ├── clients/       # External API clients (MyID)
│   ├── core/          # Core utilities (settings, security, http, cache)
│   ├── db/            # Database models and session
│   ├── repositories/  # Data access layer
│   └── tests/         # Test suite
├── alembic/           # Database migrations
├── infra/             # Infrastructure configs (Prometheus, Grafana)
├── nginx/             # Nginx reverse proxy config
└── docker-compose.yml # Container orchestration
```

## Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- PostgreSQL 15+ (included in Docker)
- Redis 7+ (included in Docker)

## Quick Start

### 1. Clone and Configure

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your MyID credentials
# MYID_CLIENT_ID=your_client_id
# MYID_CLIENT_SECRET=your_client_secret
# SECRET_KEY=$(openssl rand -hex 32)
```

### 2. Generate DH Params for Nginx (Optional for HTTPS)

```bash
openssl dhparam -out nginx/dhparam.pem 2048
```

### 3. Start Services

```bash
# Build and start all services
docker-compose up -d

# Check logs
docker-compose logs -f app
```

### 4. Run Migrations

```bash
# Run database migrations
docker-compose exec app alembic upgrade head
```

### 5. Verify Installation

```bash
# Check health
curl http://localhost:8000/health

# Check metrics
curl http://localhost:8000/metrics
```

## API Endpoints

### Authentication Flow

#### 1. Initialize Authentication
```bash
POST /api/v1/auth/init
Content-Type: application/json

{
  "redirect_uri": "http://localhost:3000/callback",
  "scope": "openid profile"
}

Response:
{
  "authorization_url": "https://sso.egov.uz/sso/oauth/Authorization.do?...",
  "state": "random_state_string",
  "job_id": 123
}
```

#### 2. Redirect User
Redirect the user to `authorization_url` from step 1.

#### 3. Handle Callback
MyID will redirect back to your `redirect_uri` with `code` and `state` parameters.
The microservice handles the callback at:
```
GET /api/v1/auth/callback?code=xxx&state=yyy
```

#### 4. Check Job Status
```bash
GET /api/v1/auth/status/{job_id}

Response:
{
  "job_id": 123,
  "state": "random_state_string",
  "status": "completed",  // pending, completed, failed, expired
  "result_data": {
    "token": {
      "access_token": "...",
      "refresh_token": "...",
      "expires_in": 3600
    },
    "user": {
      "sub": "user_id",
      "name": "User Name",
      "email": "user@example.com",
      ...
    }
  },
  "created_at": "2025-11-12T10:00:00Z",
  "expires_at": "2025-11-12T10:10:00Z",
  "is_expired": false
}
```

### Monitoring & Management

#### Get Statistics
```bash
GET /api/v1/stats?hours=24

Response:
{
  "total_requests": 1000,
  "successful_requests": 950,
  "error_requests": 50,
  "success_rate": 95.0,
  "average_duration_ms": 150.5,
  "period_hours": 24
}
```

#### Cleanup Expired Jobs
```bash
POST /api/v1/cleanup/jobs

Response:
{
  "status": "success",
  "deleted_count": 10
}
```

#### Cleanup Old Logs
```bash
POST /api/v1/cleanup/logs?days=30

Response:
{
  "status": "success",
  "deleted_count": 5000
}
```

## Monitoring

### Prometheus
Access Prometheus at: http://localhost:9090

### Grafana
Access Grafana at: http://localhost:3000
- Default username: `admin`
- Default password: `admin` (change in .env)

### Available Metrics
- `http_requests_total` - Total HTTP requests
- `http_request_duration_ms` - Request duration
- `http_errors_total` - Total errors
- `oauth_jobs_created_total` - OAuth jobs created
- `oauth_jobs_completed_total` - OAuth jobs completed
- `myid_api_calls_total` - MyID API calls
- `myid_api_duration_ms` - MyID API duration
- `cache_hits_total` / `cache_misses_total` - Cache statistics

## Development

### Local Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 8000
```

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest app/tests/test_health.py
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show current version
alembic current
```

## Configuration

### Environment Variables

See `.env.example` for all available configuration options.

Key settings:
- `MYID_CLIENT_ID` / `MYID_CLIENT_SECRET` - MyID OAuth credentials
- `SECRET_KEY` - Application secret key (generate with `openssl rand -hex 32`)
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `LOG_LEVEL` - Logging level (DEBUG, INFO, WARNING, ERROR)
- `RATE_LIMIT_PER_MINUTE` - API rate limit

### Database

PostgreSQL is used for persistent storage:
- OAuth jobs (authentication sessions)
- Request logs (audit trail)

### Redis

Redis is used for:
- Rate limiting (token bucket algorithm)
- Session caching
- Distributed locks (future)

## Security

### Rate Limiting
- Default: 60 requests per minute per IP
- Configurable via `RATE_LIMIT_PER_MINUTE`
- Burst allowance: 10 requests

### PKCE Flow
- Uses SHA-256 code challenge
- Code verifier: 64 bytes (URL-safe base64)
- State parameter: 32 bytes (URL-safe base64)

### Security Headers
- X-Frame-Options: SAMEORIGIN
- X-Content-Type-Options: nosniff
- X-XSS-Protection: 1; mode=block
- Referrer-Policy: no-referrer-when-downgrade

### HTTPS (Production)
Uncomment HTTPS configuration in `nginx/nginx.conf` and add SSL certificates.

## Production Deployment

### 1. Update Configuration
```bash
# Set production environment
APP_ENV=production
APP_DEBUG=false

# Set strong secrets
SECRET_KEY=$(openssl rand -hex 32)
DB_PASSWORD=$(openssl rand -hex 32)
```

### 2. Enable HTTPS
- Obtain SSL certificates (Let's Encrypt, etc.)
- Update nginx configuration
- Generate DH params: `openssl dhparam -out nginx/dhparam.pem 4096`

### 3. Scale Services
```bash
# Scale application containers
docker-compose up -d --scale app=3
```

### 4. Setup Backups
- Database: `pg_dump` scheduled backups
- Redis: RDB snapshots
- Application logs: centralized logging

### 5. Monitoring Alerts
Configure Prometheus alerts for:
- High error rates
- Slow response times
- Database connection issues
- MyID API failures

## Troubleshooting

### Database Connection Issues
```bash
# Check database logs
docker-compose logs db

# Test connection
docker-compose exec db psql -U myid_user -d myid_db
```

### Redis Connection Issues
```bash
# Check Redis logs
docker-compose logs redis

# Test connection
docker-compose exec redis redis-cli ping
```

### MyID API Errors
- Check `MYID_CLIENT_ID` and `MYID_CLIENT_SECRET`
- Verify `MYID_REDIRECT_URI` matches registered callback
- Check MyID service status

### View Logs
```bash
# Application logs
docker-compose logs -f app

# All services
docker-compose logs -f
```

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- GitHub Issues: [Your Repository URL]
- Email: [Your Support Email]
- Documentation: [Your Docs URL]

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## Changelog

### v1.0.0 (2025-11-12)
- Initial release
- OAuth2 with PKCE support
- Async architecture
- Comprehensive monitoring
- Production-ready deployment
