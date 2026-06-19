import random
import string
from django.core.mail import send_mail
from django.conf import settings


def generate_otp():
    return ''.join(random.choices(string.digits, k=6))


def send_otp_email(user_email, otp_code):
    subject = 'Your Email Verification OTP'
    message = f'''
Hello,

Your OTP for email verification is: {otp_code}

This OTP will expire in 5 minutes.

Do not share this OTP with anyone.

Best regards,
Events Platform Team
    '''

    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user_email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False


def generate_username_from_email(email):
    username = email.split('@')[0]
    return username
