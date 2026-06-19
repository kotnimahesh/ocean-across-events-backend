from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from .models import Enrollment, Event


@shared_task
def send_enrollment_followup_email(enrollment_id):
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id, status='enrolled')
        subject = f'Thank You for Enrolling: {enrollment.event.title}'
        message = f'''
Hello {enrollment.seeker.first_name or enrollment.seeker.username},

Thanks for enrolling in {enrollment.event.title}!

Event Details:
- Title: {enrollment.event.title}
- Date & Time: {enrollment.event.starts_at}
- Location: {enrollment.event.location}
- Description: {enrollment.event.description}

We're excited to see you there!

Best regards,
Events Platform Team
        '''
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [enrollment.seeker.email],
            fail_silently=False,
        )
        return f'Email sent to {enrollment.seeker.email}'
    except Enrollment.DoesNotExist:
        return f'Enrollment {enrollment_id} not found'
    except Exception as e:
        return f'Error sending email: {str(e)}'


@shared_task
def send_event_reminder_email():
    now = timezone.now()
    one_hour_later = now + timedelta(hours=1)

    # Find events starting in the next hour
    events = Event.objects.filter(
        starts_at__gte=now,
        starts_at__lte=one_hour_later
    )

    for event in events:
        # Find active enrollments that haven't been reminded
        enrollments = Enrollment.objects.filter(
            event=event,
            status='enrolled',
            reminder_sent=False
        )

        for enrollment in enrollments:
            try:
                subject = f'Reminder: {event.title} starts in 1 hour!'
                message = f'''
Hello {enrollment.seeker.first_name or enrollment.seeker.username},

Reminder: {event.title} starts in 1 hour!

Event Details:
- Title: {event.title}
- Date & Time: {event.starts_at}
- Location: {event.location}

Don't forget to join us!

Best regards,
Events Platform Team
                '''
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [enrollment.seeker.email],
                    fail_silently=False,
                )
                # Mark reminder as sent
                enrollment.reminder_sent = True
                enrollment.save()
            except Exception as e:
                print(f'Error sending reminder to {enrollment.seeker.email}: {str(e)}')

    return 'Reminders sent successfully'


def schedule_enrollment_followup(enrollment_id):
    from celery import current_app

    enrollment = Enrollment.objects.get(id=enrollment_id)
    eta = enrollment.created_at + timedelta(hours=1)

    current_app.send_task(
        'events.tasks.send_enrollment_followup_email',
        args=[enrollment_id],
        eta=eta
    )
