# Events Platform Backend API

> A comprehensive Django REST Framework API for managing educational events with user enrollment, role-based access control, and real-time notifications.

## 🎯 Project Overview

The Events Platform is a scalable backend service for discovering, creating, and managing educational events. It supports two user roles:
- **Facilitators**: Create and manage events, view enrollment data
- **Seekers**: Browse events, enroll in events, view upcoming and past enrollments

Key features:
- JWT-based authentication with email verification via OTP
- Role-based access control (Facilitator/Seeker)
- Advanced event filtering and full-text search
- Event capacity management with enrollment tracking
- Automated email notifications (enrollment followup, event reminders)
- Comprehensive API documentation and Postman collection

---

## 🛠️ Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Web Framework | Django | 4.2.10 |
| API Framework | Django REST Framework | 3.14.0 |
| Authentication | JWT (SimpleJWT) | 5.3.2 |
| Database | PostgreSQL | 15 |
| Task Queue | Celery | 5.3.1 |
| Message Broker | Redis | 7 |
| WSGI Server | Gunicorn | 21.2.0 |
| Containerization | Docker | Latest |
| CORS | django-cors-headers | 4.3.1 |

---

## 📋 Prerequisites

- Docker & Docker Compose (recommended)
- OR:
  - Python 3.11+
  - PostgreSQL 15+
  - Redis 7+

---

## 🚀 Setup Instructions

### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd events_platform

# Copy environment variables
cp .env.example .env

# Start services
docker-compose up --build

# Create superuser (in another terminal)
docker exec events_platform_web python manage.py createsuperuser
```

Services will be available at:
- API: http://localhost:8000
- Admin: http://localhost:8000/admin
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Option 2: Manual Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start development server
python manage.py runserver

# In another terminal, start Celery worker
celery -A events_platform worker -l info

# In another terminal, start Celery Beat
celery -A events_platform beat -l info
```

---

## 🔐 Environment Variables

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `SECRET_KEY` | Django secret key | `django-insecure-...` | Generate with `django-admin shell` |
| `DEBUG` | Debug mode | `True` | `False` in production |
| `ALLOWED_HOSTS` | Allowed hostnames | `localhost,127.0.0.1` | `api.example.com` |
| `DB_NAME` | Database name | `events_platform` | - |
| `DB_USER` | Database user | `postgres` | - |
| `DB_PASSWORD` | Database password | `` | - |
| `DB_HOST` | Database host | `localhost` | - |
| `DB_PORT` | Database port | `5432` | - |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` | - |
| `CORS_ALLOWED_ORIGINS` | CORS origins | `http://localhost:3000,...` | - |
| `EMAIL_BACKEND` | Email backend | `console` | `smtp.EmailBackend` |
| `EMAIL_HOST` | SMTP host | `smtp.gmail.com` | - |
| `EMAIL_PORT` | SMTP port | `587` | - |
| `EMAIL_HOST_USER` | Email address | `` | - |
| `EMAIL_HOST_PASSWORD` | Email password | `` | - |
| `DEFAULT_FROM_EMAIL` | Sender email | `noreply@eventsplatform.com` | - |

---

## 📚 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/signup/` | Register new user with email/password/role |
| POST | `/auth/verify-email/` | Verify email with OTP |
| POST | `/auth/login/` | Login and get JWT tokens |
| POST | `/auth/refresh/` | Refresh access token |
| POST | `/api/token/` | Get tokens (alternative) |

### Events

| Method | Endpoint | Permission | Description |
|--------|----------|-----------|-------------|
| GET | `/api/events/` | Authenticated | List all events with filters |
| POST | `/api/events/` | Facilitator | Create new event |
| GET | `/api/events/{id}/` | Authenticated | Get event details |
| PUT | `/api/events/{id}/` | Fac + Owner | Full update |
| PATCH | `/api/events/{id}/` | Fac + Owner | Partial update |
| DELETE | `/api/events/{id}/` | Fac + Owner | Delete event |
| GET | `/api/events/my-events/` | Facilitator | List own events |

### Enrollments

| Method | Endpoint | Permission | Description |
|--------|----------|-----------|-------------|
| POST | `/api/events/{id}/enroll/` | Seeker | Enroll in event |
| POST | `/api/events/{id}/cancel-enrollment/` | Seeker | Cancel enrollment |
| GET | `/api/enrollments/upcoming/` | Seeker | List upcoming enrollments |
| GET | `/api/enrollments/past/` | Seeker | List past enrollments |

### Admin

| Endpoint | Description |
|----------|-------------|
| `/admin/` | Django admin panel |

---

## 🔍 Query Parameters

### Event Listing (`GET /api/events/`)

```bash
# Filter by language
GET /api/events/?language=English

# Filter by location
GET /api/events/?location=New%20York

# Date range
GET /api/events/?starts_after=2024-06-20T10:00:00Z&starts_before=2024-06-20T18:00:00Z

# Full-text search
GET /api/events/?q=Python

# Pagination
GET /api/events/?page=2&page_size=20

# Combined
GET /api/events/?language=English&location=NYC&q=Python&page=1&page_size=10
```

---

## 🧪 Running Tests

### Accounts Tests
```bash
python manage.py test accounts.tests.SignUpTestCase
python manage.py test accounts.tests.VerifyEmailTestCase
python manage.py test accounts.tests.LoginTestCase
python manage.py test accounts.tests.RefreshTokenTestCase
```

### Events Tests
```bash
python manage.py test events.tests.EventListFilterTestCase
python manage.py test events.tests.EnrollmentTestCase
python manage.py test events.tests.FacilitatorEventManagementTestCase
```

### Run All Tests
```bash
python manage.py test
# or with coverage
coverage run --source='.' manage.py test
coverage report
```

---

## 🏗️ Architecture & Design Decisions

### 1. User Model
**Decision**: Use Django's default User model with Profile OneToOne for roles

**Rationale**:
- Default User model is battle-tested and integrates well with Django admin
- OneToOne Profile pattern allows future extensibility
- Simplifies authentication pipeline

### 2. Username Generation
**Decision**: Auto-generate username from email prefix

**Rationale**:
- Eliminates duplicate usernames requirement
- Auto-generated usernames are deterministic
- Handles collisions with numeric suffix (email1, email2, etc.)

### 3. Email Verification
**Decision**: OTP stored in database with TTL + attempt limits

**Rationale**:
- 5-minute TTL prevents replay attacks
- Attempt limiting (max 5) protects against brute force
- Database storage is simpler than Redis for development
- Can be optimized to Redis at scale

**Tradeoff**:
- Redis would be more performant for high volume
- Database is sufficient for current scale and testing

### 4. Enrollment Constraints
**Decision**: UniqueConstraint with condition on status='enrolled'

**Rationale**:
- Prevents duplicate active enrollments
- Allows multiple enrollment records (enrolled→canceled→re-enroll)
- Query-efficient with indexed constraint
- Maintains audit trail of all enrollment history

### 5. Async Tasks
**Decision**: Celery with Redis broker for email notifications

**Rationale**:
- Decouples request/response from email delivery
- Scales horizontally with worker processes
- Handles failures with retries and dead-letter queues
- Celery Beat for periodic reminder tasks

**Alternatives Considered**:
- Django Signals: Simpler but blocks request, doesn't scale
- Cron jobs: Work but require system-level management
- Task Queue (RabbitMQ): More complex setup, not needed for current scale

### 6. Event Filtering
**Decision**: Manual filtering in get_queryset() over django-filter package

**Rationale**:
- Minimal external dependencies
- Fine-grained control over query optimization
- Full-text search with Q objects is performant
- Can be replaced with django-filter if complexity grows

### 7. Pagination
**Decision**: DRF's PageNumberPagination with 10/50 defaults

**Rationale**:
- Standard pagination format (count, next, previous, results)
- Cursor-based pagination not needed without real-time data
- Page size limits prevent resource exhaustion

---

## ⚡ Performance Considerations

### Database Indexes
```sql
-- Composite index for common filters
CREATE INDEX idx_events_search ON events_event(starts_at, language, location);

-- Single indexes for individual filters
CREATE INDEX idx_events_starts_at ON events_event(starts_at);
CREATE INDEX idx_events_language ON events_event(language);
CREATE INDEX idx_events_location ON events_event(location);

-- Unique constraint prevents duplicates
ALTER TABLE events_enrollment ADD CONSTRAINT unique_active_enrollment
  UNIQUE (event_id, seeker_id) WHERE status='enrolled';
```

### Query Optimization
```python
# Select related to prevent N+1
events = Event.objects.select_related('created_by').all()

# Prefetch related for enrollments
events = Event.objects.prefetch_related('enrollments').all()

# Annotate for aggregations
events = Event.objects.annotate(
    total_enrollments=Count('enrollments', filter=Q(enrollments__status='enrolled'))
)
```

---

## 🔄 Async Task Flows

### Enrollment Followup Email
```
1. Seeker enrolls in event (POST /events/{id}/enroll/)
2. Enrollment created with status='enrolled'
3. Celery task scheduled: send_enrollment_followup_email
4. ETA set to: created_at + 1 hour
5. Task executes and sends thank-you email to seeker
```

### Event Reminder
```
1. Celery Beat triggers every 10 minutes
2. Query events starting in next hour
3. For each event, find enrollments with reminder_sent=False
4. Send reminder email to all seekers
5. Mark reminder_sent=True on enrollment
```

---

## 📊 Database Schema

### Key Models

**User** (Django built-in)
```python
id, username, email, password, is_active, created_at, updated_at
```

**Profile**
```python
user_id (OneToOne), role (Seeker|Facilitator), created_at, updated_at
```

**Event**
```python
title, description, language, location, starts_at, ends_at, capacity,
created_by_id (FK User), created_at, updated_at
```

**Enrollment**
```python
event_id (FK Event), seeker_id (FK User), status (enrolled|canceled),
reminder_sent, created_at, updated_at
```

**EmailOTP**
```python
user_id (OneToOne), otp_code, created_at, attempts, max_attempts
```

---

## 🐛 Troubleshooting

### PostgreSQL Connection Error
```bash
# Check if PostgreSQL is running
docker ps  # should see postgres container

# Check connection
psql -h localhost -U postgres -d events_platform

# If using Docker
docker exec -it events_platform_db psql -U postgres -d events_platform
```

### Redis Connection Error
```bash
# Check if Redis is running
redis-cli ping  # should return PONG

# Or with Docker
docker exec -it events_platform_redis redis-cli ping
```

### Celery Tasks Not Running
```bash
# Check Celery worker logs
docker logs events_platform_celery

# Check Celery Beat logs
docker logs events_platform_celery_beat

# Check Redis connection
docker exec -it events_platform_redis redis-cli

# In Redis CLI, check task queue
LLEN celery
LRANGE celery 0 -1
```

### Migrations Failed
```bash
# Reset migrations (development only!)
python manage.py migrate events zero
python manage.py migrate events

# Check migration status
python manage.py showmigrations
```

---

## 📈 Scaling Recommendations

### For 10K+ Concurrent Users
- [ ] Switch OTP storage to Redis
- [ ] Implement connection pooling (pgbouncer)
- [ ] Add Nginx/load balancer
- [ ] Use managed PostgreSQL (AWS RDS)
- [ ] Use managed Redis (AWS ElastiCache)
- [ ] Implement caching layer (Django cache framework + Redis)

### For Real-time Features
- [ ] Add WebSocket support (Django Channels)
- [ ] Implement event streaming (Server-Sent Events)
- [ ] Add real-time notifications

### For High-Volume Emails
- [ ] Use email queue service (SendGrid, AWS SES)
- [ ] Batch email sending with Celery
- [ ] Add email templates (Django templates + premailer)

---

## 🤝 Contributing

1. Create feature branch: `git checkout -b feature/name`
2. Commit changes: `git commit -am 'Add feature'`
3. Push to branch: `git push origin feature/name`
4. Submit pull request

---

## 📝 License

MIT License - See LICENSE file for details

---

## 🆘 Support

- API Documentation: See `API.md`
- Postman Collection: See `postman_collection.json`
- Issues: Create GitHub issue with details
- Email: support@eventsplatform.com
