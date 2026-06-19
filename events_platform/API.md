# Events API Documentation

## Base URL
```
http://localhost:8000/api
```

## Authentication
All endpoints require JWT authentication (except public endpoints if any).

Header: `Authorization: Bearer {access_token}`

---

## Event Endpoints

### 1. List Events (GET /events/)

**Permission:** Authenticated users (both roles)

**Query Parameters:**
- `language` (string) - Filter by language (case-insensitive)
- `location` (string) - Filter by location (case-insensitive)
- `starts_after` (datetime) - Filter events starting after this datetime
- `starts_before` (datetime) - Filter events starting before this datetime
- `q` (string) - Full-text search in title and description
- `page` (integer) - Page number for pagination (default: 1)
- `page_size` (integer) - Items per page (default: 10, max: 50)

**Example:**
```bash
GET /api/events/?language=English&location=New%20York&q=Python&page=1&page_size=10
```

**Response (200):**
```json
{
  "count": 25,
  "next": "http://localhost:8000/api/events/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "Python Workshop",
      "description": "Learn Python basics",
      "language": "English",
      "location": "New York",
      "starts_at": "2024-06-20T10:00:00Z",
      "ends_at": "2024-06-20T12:00:00Z",
      "capacity": 50,
      "created_by": {
        "id": 1,
        "username": "facilitator",
        "email": "facilitator@example.com"
      },
      "created_at": "2024-06-19T10:00:00Z",
      "updated_at": "2024-06-19T10:00:00Z",
      "attendees": [],
      "attendee_count": 0,
      "total_enrollments": 5,
      "available_seats": 45
    }
  ]
}
```

**Default Behavior:**
- Excludes past events (starts_at < now)
- Orders by starts_at (ascending)

---

### 2. Create Event (POST /events/)

**Permission:** Facilitator only

**Request Body:**
```json
{
  "title": "Python Workshop",
  "description": "Learn Python basics",
  "language": "English",
  "location": "New York",
  "starts_at": "2024-06-20T10:00:00Z",
  "ends_at": "2024-06-20T12:00:00Z",
  "capacity": 50
}
```

**Validation:**
- `starts_at` must be before `ends_at`
- `title` max 255 chars
- `capacity` optional (null means unlimited)

**Response (201):**
Same as GET /events/ single event

**Error (400):**
```json
{
  "error": "starts_at must be before ends_at"
}
```

---

### 3. Update Event (PUT /events/{id}/)

**Permission:** Facilitator + Event owner

**Request Body:** Same as POST (full update required)

**Response (200):** Updated event

---

### 4. Partial Update Event (PATCH /events/{id}/)

**Permission:** Facilitator + Event owner

**Request Body:** Any subset of event fields

**Response (200):** Updated event

---

### 5. Delete Event (DELETE /events/{id}/)

**Permission:** Facilitator + Event owner

**Response (204):** No content

---

### 6. Facilitator Events (GET /events/my-events/)

**Permission:** Facilitator only

**Query Parameters:**
- `page` (integer)
- `page_size` (integer)

**Response (200):**
```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "Python Workshop",
      "total_enrollments": 5,
      "available_seats": 45,
      ...
    }
  ]
}
```

**Features:**
- Annotates each event with `total_enrollments` (active enrollments)
- Annotates with `available_seats` (capacity - total_enrollments, null if no capacity)
- Paginated results

---

## Enrollment Endpoints

### 1. Enroll in Event (POST /events/{event_id}/enroll/)

**Permission:** Seeker only

**Request Body:** Empty

**Response (201):**
```json
{
  "id": 1,
  "event": 1,
  "event_title": "Python Workshop",
  "event_starts_at": "2024-06-20T10:00:00Z",
  "event_ends_at": "2024-06-20T12:00:00Z",
  "seeker": 2,
  "seeker_email": "seeker@example.com",
  "status": "enrolled",
  "created_at": "2024-06-19T10:00:00Z",
  "updated_at": "2024-06-19T10:00:00Z"
}
```

**Validations:**
- Event must not have ended
- Event must have capacity available (if capacity set)
- Seeker cannot already have active enrollment
- Creates unique constraint: (event, seeker) with status='enrolled'

**Error (400):**
```json
{"error": "Cannot enroll in past events"}
{"error": "Event is at full capacity"}
{"error": "You are already enrolled in this event"}
```

---

### 2. Cancel Enrollment (POST /events/{event_id}/cancel-enrollment/)

**Permission:** Seeker only

**Request Body:** Empty

**Response (200):**
```json
{
  "id": 1,
  "status": "canceled",
  ...
}
```

**Changes:**
- Sets enrollment status to 'canceled'
- Does not delete the record
- Frees up a seat if event has capacity

**Error (404):**
```json
{"error": "No active enrollment found"}
```

---

### 3. Upcoming Enrollments (GET /enrollments/upcoming/)

**Permission:** Seeker only

**Query Parameters:**
- `page` (integer)
- `page_size` (integer)

**Response (200):**
```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "event": 1,
      "event_title": "Python Workshop",
      "event_starts_at": "2024-06-20T10:00:00Z",
      "status": "enrolled",
      ...
    }
  ]
}
```

**Filtering:**
- Only returns active enrollments (status='enrolled')
- Only returns events where ends_at > now()
- Ordered by event starts_at (ascending)

---

### 4. Past Enrollments (GET /enrollments/past/)

**Permission:** Seeker only

**Query Parameters:**
- `page` (integer)
- `page_size` (integer)

**Response (200):** Same structure as upcoming

**Filtering:**
- Returns all enrollments (enrolled or canceled)
- Only returns events where ends_at <= now()
- Ordered by event ends_at (descending - most recent first)

---

## Pagination

All list endpoints support DRF's PageNumberPagination.

**Query Parameters:**
- `page` - Page number (default: 1)
- `page_size` - Items per page (default: 10, max: 50)

**Response Structure:**
```json
{
  "count": 100,
  "next": "http://localhost:8000/api/events/?page=2",
  "previous": null,
  "results": [...]
}
```

---

## Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success (GET, PUT, PATCH, POST for non-creation) |
| 201 | Created (POST) |
| 204 | No Content (DELETE) |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (missing token) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found |
| 429 | Too Many Requests |

---

## Permission Matrix

| Endpoint | GET | POST | PUT | PATCH | DELETE |
|----------|-----|------|-----|-------|--------|
| /events/ | Authenticated | Facilitator | - | - | - |
| /events/{id}/ | Authenticated | - | Fac + Owner | Fac + Owner | Fac + Owner |
| /events/{id}/enroll/ | - | Seeker | - | - | - |
| /events/{id}/cancel-enrollment/ | - | Seeker | - | - | - |
| /events/my-events/ | Facilitator | - | - | - | - |
| /enrollments/upcoming/ | Seeker | - | - | - | - |
| /enrollments/past/ | Seeker | - | - | - | - |

---

## Error Responses

**Authentication Error (401):**
```json
{
  "detail": "Authentication credentials were not provided."
}
```

**Permission Error (403):**
```json
{
  "detail": "You do not have permission to perform this action."
}
```

**Not Found (404):**
```json
{
  "detail": "Not found."
}
```

**Validation Error (400):**
```json
{
  "field_name": ["Error message"]
}
```

---

## Examples

### Example 1: List Python events in English

```bash
curl -H "Authorization: Bearer {access_token}" \
  "http://localhost:8000/api/events/?language=English&q=Python"
```

### Example 2: Enroll in an event

```bash
curl -X POST \
  -H "Authorization: Bearer {access_token}" \
  "http://localhost:8000/api/events/1/enroll/"
```

### Example 3: Get upcoming enrollments (paginated)

```bash
curl -H "Authorization: Bearer {access_token}" \
  "http://localhost:8000/api/enrollments/upcoming/?page=1&page_size=5"
```

### Example 4: Create a new event

```bash
curl -X POST \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Advanced Python",
    "description": "Deep dive into Python",
    "language": "English",
    "location": "San Francisco",
    "starts_at": "2024-06-25T14:00:00Z",
    "ends_at": "2024-06-25T16:00:00Z",
    "capacity": 40
  }' \
  "http://localhost:8000/api/events/"
```
