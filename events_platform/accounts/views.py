from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import (
    SignUpSerializer, VerifyEmailSerializer, LoginSerializer, UserDetailSerializer,
    CustomTokenObtainPairSerializer
)
from .models import EmailOTP


@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    serializer = SignUpSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(
            {'message': 'OTP sent to email'},
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email(request):
    serializer = VerifyEmailSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data['email']
    otp = serializer.validated_data['otp']

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response(
            {'message': 'User not found'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        email_otp = EmailOTP.objects.get(user=user)
    except EmailOTP.DoesNotExist:
        return Response(
            {'message': 'No OTP found. Please sign up again.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Check if max attempts exceeded
    if email_otp.is_attempts_exceeded():
        return Response(
            {'message': 'Too many attempts. Please request a new OTP.'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )

    # Check if OTP expired
    if email_otp.is_expired():
        email_otp.delete()
        return Response(
            {'message': 'OTP has expired, request a new one'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Increment attempts
    email_otp.increment_attempts()

    # Check if OTP matches
    if email_otp.otp_code != otp:
        return Response(
            {'message': 'Invalid OTP'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # OTP verified successfully
    user.is_active = True
    user.save()
    email_otp.delete()

    return Response(
        {'message': 'Email verified successfully'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        # Check if error is about unverified email
        if 'Email not verified.' in str(serializer.errors):
            return Response(
                {'message': 'Email not verified'},
                status=status.HTTP_403_FORBIDDEN
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.validated_data['user']

    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    # Serialize user data
    user_serializer = UserDetailSerializer(user)

    return Response(
        {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user_serializer.data
        },
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token(request):
    from rest_framework_simplejwt.views import TokenRefreshView
    from rest_framework_simplejwt.serializers import TokenRefreshSerializer

    serializer = TokenRefreshSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    refresh_token_str = serializer.validated_data['refresh']
    try:
        refresh = RefreshToken(refresh_token_str)
        access_token = str(refresh.access_token)
        new_refresh_token = str(refresh)

        return Response(
            {
                'access_token': access_token,
                'refresh_token': new_refresh_token
            },
            status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response(
            {'message': 'Invalid or expired refresh token'},
            status=status.HTTP_401_UNAUTHORIZED
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer



