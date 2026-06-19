from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from .models import Event, Enrollment
from accounts.models import Profile
from datetime import datetime, timedelta
import pytz


class EventListFilterTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.facilitator = User.objects.create_user(
            username='facilitator',
            email='facilitator@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.facilitator, role='Facilitator')

        self.seeker = User.objects.create_user(
            username='seeker',
            email='seeker@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.seeker, role='Seeker')

        now = datetime.now(pytz.UTC)
        self.event1 = Event.objects.create(
            title='Python Workshop',
            description='Learn Python',
            language='English',
            location='New York',
            starts_at=now + timedelta(hours=1),
            ends_at=now + timedelta(hours=2),
            created_by=self.facilitator,
            capacity=50
        )

        self.event2 = Event.objects.create(
            title='JavaScript Course',
            description='Learn JavaScript',
            language='Spanish',
            location='Madrid',
            starts_at=now + timedelta(hours=3),
            ends_at=now + timedelta(hours=4),
            created_by=self.facilitator,
            capacity=30
        )

    def test_list_events_authenticated(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_language(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/events/?language=English')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['language'], 'English')

    def test_filter_by_location(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/events/?location=Madrid')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_search_by_title(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/events/?q=Python')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_search_by_description(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/events/?q=JavaScript')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)


class EnrollmentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.facilitator = User.objects.create_user(
            username='facilitator',
            email='facilitator@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.facilitator, role='Facilitator')

        self.seeker1 = User.objects.create_user(
            username='seeker1',
            email='seeker1@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.seeker1, role='Seeker')

        self.seeker2 = User.objects.create_user(
            username='seeker2',
            email='seeker2@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.seeker2, role='Seeker')

        now = datetime.now(pytz.UTC)
        self.event = Event.objects.create(
            title='Python Workshop',
            description='Learn Python',
            language='English',
            location='New York',
            starts_at=now + timedelta(hours=1),
            ends_at=now + timedelta(hours=2),
            created_by=self.facilitator,
            capacity=2
        )

        self.past_event = Event.objects.create(
            title='Past Workshop',
            description='Already happened',
            language='English',
            location='Boston',
            starts_at=now - timedelta(hours=2),
            ends_at=now - timedelta(hours=1),
            created_by=self.facilitator
        )

    def test_enroll_success(self):
        self.client.force_authenticate(user=self.seeker1)
        response = self.client.post(f'/api/events/{self.event.id}/enroll/')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'enrolled')
        self.assertTrue(Enrollment.objects.filter(
            event=self.event,
            seeker=self.seeker1,
            status='enrolled'
        ).exists())

    def test_enroll_duplicate(self):
        Enrollment.objects.create(
            event=self.event,
            seeker=self.seeker1,
            status='enrolled'
        )
        self.client.force_authenticate(user=self.seeker1)
        response = self.client.post(f'/api/events/{self.event.id}/enroll/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_enroll_capacity_exceeded(self):
        Enrollment.objects.create(event=self.event, seeker=self.seeker1, status='enrolled')
        Enrollment.objects.create(event=self.event, seeker=self.seeker2, status='enrolled')

        seeker3 = User.objects.create_user(
            username='seeker3',
            email='seeker3@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=seeker3, role='Seeker')

        self.client.force_authenticate(user=seeker3)
        response = self.client.post(f'/api/events/{self.event.id}/enroll/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_enroll_past_event(self):
        self.client.force_authenticate(user=self.seeker1)
        response = self.client.post(f'/api/events/{self.past_event.id}/enroll/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_enrollment(self):
        enrollment = Enrollment.objects.create(
            event=self.event,
            seeker=self.seeker1,
            status='enrolled'
        )
        self.client.force_authenticate(user=self.seeker1)
        response = self.client.post(f'/api/events/{self.event.id}/cancel-enrollment/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'canceled')

    def test_cancel_nonexistent_enrollment(self):
        self.client.force_authenticate(user=self.seeker1)
        response = self.client.post(f'/api/events/{self.event.id}/cancel-enrollment/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class EnrollmentListTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.facilitator = User.objects.create_user(
            username='facilitator',
            email='facilitator@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.facilitator, role='Facilitator')

        self.seeker = User.objects.create_user(
            username='seeker',
            email='seeker@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.seeker, role='Seeker')

        now = datetime.now(pytz.UTC)
        self.upcoming_event = Event.objects.create(
            title='Upcoming Event',
            description='Future event',
            language='English',
            location='NYC',
            starts_at=now + timedelta(hours=1),
            ends_at=now + timedelta(hours=2),
            created_by=self.facilitator
        )

        self.past_event = Event.objects.create(
            title='Past Event',
            description='Past event',
            language='English',
            location='Boston',
            starts_at=now - timedelta(hours=2),
            ends_at=now - timedelta(hours=1),
            created_by=self.facilitator
        )

        Enrollment.objects.create(
            event=self.upcoming_event,
            seeker=self.seeker,
            status='enrolled'
        )
        Enrollment.objects.create(
            event=self.past_event,
            seeker=self.seeker,
            status='enrolled'
        )

    def test_upcoming_enrollments(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/enrollments/upcoming/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['event_title'], 'Upcoming Event')

    def test_past_enrollments(self):
        self.client.force_authenticate(user=self.seeker)
        response = self.client.get('/api/enrollments/past/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['event_title'], 'Past Event')


class FacilitatorEventManagementTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.facilitator = User.objects.create_user(
            username='facilitator',
            email='facilitator@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.facilitator, role='Facilitator')

        self.other_facilitator = User.objects.create_user(
            username='other_fac',
            email='other@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.other_facilitator, role='Facilitator')

        now = datetime.now(pytz.UTC)
        self.event = Event.objects.create(
            title='Test Event',
            description='Test',
            language='English',
            location='NYC',
            starts_at=now + timedelta(hours=1),
            ends_at=now + timedelta(hours=2),
            created_by=self.facilitator
        )

    def test_create_event_facilitator_only(self):
        seeker = User.objects.create_user(
            username='seeker',
            email='seeker@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=seeker, role='Seeker')

        now = datetime.now(pytz.UTC)
        data = {
            'title': 'New Event',
            'description': 'Description',
            'language': 'English',
            'location': 'Boston',
            'starts_at': (now + timedelta(hours=1)).isoformat(),
            'ends_at': (now + timedelta(hours=2)).isoformat(),
            'capacity': 50
        }

        self.client.force_authenticate(user=seeker)
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.facilitator)
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_event_invalid_times(self):
        now = datetime.now(pytz.UTC)
        data = {
            'title': 'Bad Event',
            'language': 'English',
            'location': 'NYC',
            'starts_at': (now + timedelta(hours=2)).isoformat(),
            'ends_at': (now + timedelta(hours=1)).isoformat(),
        }

        self.client.force_authenticate(user=self.facilitator)
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_event_ownership(self):
        now = datetime.now(pytz.UTC)
        update_data = {
            'title': 'Updated Event',
            'description': 'Updated',
            'language': 'Spanish',
            'location': 'Madrid',
            'starts_at': (now + timedelta(hours=1)).isoformat(),
            'ends_at': (now + timedelta(hours=2)).isoformat(),
        }

        self.client.force_authenticate(user=self.other_facilitator)
        response = self.client.put(f'/api/events/{self.event.id}/', update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.facilitator)
        response = self.client.put(f'/api/events/{self.event.id}/', update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_my_events_endpoint(self):
        seeker = User.objects.create_user(
            username='seeker',
            email='seeker@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=seeker, role='Seeker')

        Enrollment.objects.create(event=self.event, seeker=seeker, status='enrolled')

        self.client.force_authenticate(user=self.facilitator)
        response = self.client.get('/api/events/my_events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['total_enrollments'], 1)
        self.assertEqual(response.data['results'][0]['available_seats'], 0)  # No capacity set
