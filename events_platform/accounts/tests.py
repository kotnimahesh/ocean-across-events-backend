from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import Profile, EmailOTP
from datetime import datetime, timedelta
import pytz
import jwt
from django.conf import settings


class SignUpTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_signup_success(self):
        """Test successful signup with valid email/password/role"""
        data = {
            'email': 'newuser@example.com',
            'password': 'SecurePass123',
            'role': 'Seeker'
        }
        response = self.client.post('/auth/signup/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['message'], 'OTP sent to email')
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())
        user = User.objects.get(email='newuser@example.com')
        self.assertFalse(user.is_active)
        self.assertTrue(Profile.objects.filter(user=user, role='Seeker').exists())
        self.assertTrue(EmailOTP.objects.filter(user=user).exists())

    def test_signup_no_username_required(self):
        """Test that username field is not required in request body"""
        data = {
            'email': 'user@example.com',
            'password': 'SecurePass123',
            'role': 'Facilitator',
            'username': 'should_be_ignored'  # Should be ignored
        }
        response = self.client.post('/auth/signup/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='user@example.com')
        # Username should be auto-generated from email, not from request
        self.assertEqual(user.username, 'user')

    def test_signup_duplicate_email(self):
        """Test that duplicate emails are rejected"""
        User.objects.create_user(
            username='existing',
            email='test@example.com',
            password='SecurePass123',
            is_active=True
        )
        data = {
            'email': 'test@example.com',
            'password': 'SecurePass123',
            'role': 'Seeker'
        }
        response = self.client.post('/auth/signup/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_weak_password(self):
        """Test that weak passwords are rejected"""
        data = {
            'email': 'test@example.com',
            'password': 'weak',
            'role': 'Seeker'
        }
        response = self.client.post('/auth/signup/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_facilitator_role(self):
        """Test signup with Facilitator role"""
        data = {
            'email': 'facilitator@example.com',
            'password': 'SecurePass123',
            'role': 'Facilitator'
        }
        response = self.client.post('/auth/signup/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='facilitator@example.com')
        self.assertEqual(user.profile.role, 'Facilitator')


class VerifyEmailTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123',
            is_active=False
        )
        Profile.objects.create(user=self.user, role='Seeker')
        self.otp_code = '123456'
        self.email_otp = EmailOTP.objects.create(
            user=self.user,
            otp_code=self.otp_code
        )

    def test_verify_email_valid_otp(self):
        """Test email verification with valid OTP"""
        data = {
            'email': 'test@example.com',
            'otp': self.otp_code
        }
        response = self.client.post('/auth/verify-email/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Email verified successfully')
        user = User.objects.get(email='test@example.com')
        self.assertTrue(user.is_active)
        self.assertFalse(EmailOTP.objects.filter(user=user).exists())

    def test_verify_email_invalid_otp(self):
        """Test email verification with invalid OTP"""
        data = {
            'email': 'test@example.com',
            'otp': '000000'
        }
        response = self.client.post('/auth/verify-email/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.email_otp.refresh_from_db()
        self.assertEqual(self.email_otp.attempts, 1)

    def test_verify_email_expired_otp(self):
        """Test email verification with expired OTP"""
        self.email_otp.created_at = datetime.now(pytz.UTC) - timedelta(minutes=6)
        self.email_otp.save()
        data = {
            'email': 'test@example.com',
            'otp': self.otp_code
        }
        response = self.client.post('/auth/verify-email/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['message'], 'OTP has expired, request a new one')
        self.assertFalse(EmailOTP.objects.filter(user=self.user).exists())

    def test_verify_email_max_attempts_exceeded(self):
        """Test email verification with max attempts exceeded"""
        # Make 5 failed attempts
        for i in range(5):
            data = {
                'email': 'test@example.com',
                'otp': '000000'
            }
            response = self.client.post('/auth/verify-email/', data, format='json')
            if i < 4:
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # 6th attempt should return 429
        data = {
            'email': 'test@example.com',
            'otp': self.otp_code
        }
        response = self.client.post('/auth/verify-email/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class LoginTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.verified_user = User.objects.create_user(
            username='verified',
            email='verified@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.verified_user, role='Seeker')

        self.unverified_user = User.objects.create_user(
            username='unverified',
            email='unverified@example.com',
            password='TestPass123',
            is_active=False
        )
        Profile.objects.create(user=self.unverified_user, role='Facilitator')

    def test_login_verified_user(self):
        """Test login with verified user"""
        data = {
            'email': 'verified@example.com',
            'password': 'TestPass123'
        }
        response = self.client.post('/auth/login/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'verified@example.com')
        self.assertEqual(response.data['user']['role'], 'Seeker')

    def test_login_unverified_user(self):
        """Test login with unverified user"""
        data = {
            'email': 'unverified@example.com',
            'password': 'TestPass123'
        }
        response = self.client.post('/auth/login/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['message'], 'Email not verified')

    def test_login_invalid_password(self):
        """Test login with invalid password"""
        data = {
            'email': 'verified@example.com',
            'password': 'WrongPassword'
        }
        response = self.client.post('/auth/login/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_user_not_found(self):
        """Test login with non-existent user"""
        data = {
            'email': 'nonexistent@example.com',
            'password': 'TestPass123'
        }
        response = self.client.post('/auth/login/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TokenRefreshTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123',
            is_active=True
        )
        Profile.objects.create(user=self.user, role='Seeker')

        # Get tokens
        login_data = {
            'email': 'test@example.com',
            'password': 'TestPass123'
        }
        login_response = self.client.post('/auth/login/', login_data, format='json')
        self.refresh_token = login_response.data['refresh_token']
        self.access_token = login_response.data['access_token']

    def test_token_refresh_success(self):
        """Test token refresh returns new tokens"""
        data = {
            'refresh': self.refresh_token
        }
        response = self.client.post('/auth/refresh/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)

    def test_token_contains_role_claim(self):
        """Test that JWT token contains role claim"""
        from rest_framework_simplejwt.tokens import AccessToken
        token = AccessToken(self.access_token)
        self.assertEqual(token['role'], 'Seeker')
        self.assertEqual(token['email'], 'test@example.com')

    def test_token_refresh_invalid(self):
        """Test token refresh with invalid token"""
        data = {
            'refresh': 'invalid_token'
        }
        response = self.client.post('/auth/refresh/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
