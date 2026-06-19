# Django Migrations Guide

## Event Model Updates

The Event model has been updated with the following changes:

### New Fields
- `language` (CharField, max_length=50, db_index=True)
- `capacity` (PositiveIntegerField, optional)
- Renamed `start_time` → `starts_at`
- Renamed `end_time` → `ends_at`
- Updated `title` max_length from 200 → 255
- Updated `location` max_length from 200 → 255, with db_index=True
- `description` now has blank=True

### Database Indexes
The model now includes:
- Single index on `starts_at`
- Single index on `language`
- Single index on `location`
- Composite index on `(starts_at, language, location)`

### Ordering
Changed from `['-created_at']` → `['starts_at']`

## Running Migrations

### Option 1: Automatic Migration (Recommended)

After ensuring Python is installed and virtual environment is active:

```bash
cd events_platform
python manage.py makemigrations
python manage.py migrate
```

### Option 2: Manual Migration

Migration files have been created:
- `accounts/migrations/0001_initial.py` - Creates Profile and EmailOTP models
- `events/migrations/0001_initial.py` - Creates updated Event model with indexes

To apply:

```bash
cd events_platform
python manage.py migrate accounts
python manage.py migrate events
```

## Migration Files Created

### accounts/migrations/0001_initial.py
Creates:
- Profile model (OneToOneField to User, with role field)
- EmailOTP model (OneToOneField to User, with otp_code, created_at, attempts)

### events/migrations/0001_initial.py
Creates:
- Event model with all updated fields and indexes
- EventAttendee model with unique_together constraint

## Verification

After migration, verify the changes:

```bash
# Check migration status
python manage.py showmigrations

# Connect to database and verify indexes
python manage.py dbshell
```

In PostgreSQL/MySQL:
```sql
-- Check Event table structure
\d events_event;

-- Verify indexes
SELECT * FROM pg_indexes WHERE tablename = 'events_event';
```

## API Changes

Due to field name changes, update API clients:

### Old Field Names (Deprecated)
- `start_time` → `starts_at`
- `end_time` → `ends_at`

### New Fields in Response
```json
{
  "id": 1,
  "title": "Event Title",
  "description": "Description",
  "language": "English",
  "location": "New York",
  "starts_at": "2024-06-20T10:00:00Z",
  "ends_at": "2024-06-20T12:00:00Z",
  "capacity": 100,
  "created_by": {...},
  "created_at": "2024-06-19T10:00:00Z",
  "updated_at": "2024-06-19T10:00:00Z",
  "attendees": [...],
  "attendee_count": 5
}
```

## Rollback

If needed, rollback to previous state:

```bash
python manage.py migrate events 0000_initial
python manage.py migrate accounts 0000_initial
```

## Notes

- All datetime fields are stored in UTC
- Database indexes improve query performance for:
  - Filtering by language
  - Filtering by location
  - Filtering by start time range
  - Combined filters on starts_at, language, location
- Tests have been updated to use new field names
- Serializers updated to include new fields
