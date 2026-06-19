from django.urls import path
from .views import signup, verify_email, login, refresh_token

urlpatterns = [
    path('signup/', signup, name='signup'),
    path('verify-email/', verify_email, name='verify_email'),
    path('login/', login, name='login'),
    path('refresh/', refresh_token, name='refresh_token'),
]
