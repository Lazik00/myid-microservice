"""Prometheus metrics definitions"""
from prometheus_client import Counter, Histogram, Gauge

# Request metrics
request_count = Counter(
    'http_requests_total',
    'Total number of HTTP requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'http_request_duration_ms',
    'HTTP request duration in milliseconds',
    ['method', 'endpoint'],
    buckets=(10, 50, 100, 200, 500, 1000, 2000, 5000, 10000)
)

error_count = Counter(
    'http_errors_total',
    'Total number of HTTP errors',
    ['method', 'endpoint', 'error_type']
)

# OAuth metrics
oauth_jobs_created = Counter(
    'oauth_jobs_created_total',
    'Total number of OAuth jobs created'
)

oauth_jobs_completed = Counter(
    'oauth_jobs_completed_total',
    'Total number of OAuth jobs completed',
    ['status']
)

oauth_callback_duration = Histogram(
    'oauth_callback_duration_ms',
    'OAuth callback processing duration in milliseconds',
    buckets=(100, 250, 500, 1000, 2000, 5000, 10000)
)

# MyID API metrics
myid_api_calls = Counter(
    'myid_api_calls_total',
    'Total number of MyID API calls',
    ['endpoint', 'status']
)

myid_api_duration = Histogram(
    'myid_api_duration_ms',
    'MyID API call duration in milliseconds',
    ['endpoint'],
    buckets=(100, 250, 500, 1000, 2000, 5000, 10000)
)

myid_api_errors = Counter(
    'myid_api_errors_total',
    'Total number of MyID API errors',
    ['endpoint', 'error_type']
)

# Cache metrics
cache_hits = Counter(
    'cache_hits_total',
    'Total number of cache hits',
    ['cache_type']
)

cache_misses = Counter(
    'cache_misses_total',
    'Total number of cache misses',
    ['cache_type']
)

# Database metrics
db_query_duration = Histogram(
    'db_query_duration_ms',
    'Database query duration in milliseconds',
    ['operation'],
    buckets=(10, 25, 50, 100, 250, 500, 1000)
)

db_connection_errors = Counter(
    'db_connection_errors_total',
    'Total number of database connection errors'
)

# Active connections
active_oauth_jobs = Gauge(
    'active_oauth_jobs',
    'Number of active OAuth jobs'
)
