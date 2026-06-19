from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Event, EventAttendee, Enrollment


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class EventAttendeeSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = EventAttendee
        fields = ['id', 'user', 'joined_at']
        read_only_fields = ['id', 'joined_at']


class EnrollmentSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_starts_at = serializers.DateTimeField(source='event.starts_at', read_only=True)
    event_ends_at = serializers.DateTimeField(source='event.ends_at', read_only=True)
    seeker_email = serializers.CharField(source='seeker.email', read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'event', 'event_title', 'event_starts_at', 'event_ends_at',
            'seeker', 'seeker_email', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EventSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    attendees = EventAttendeeSerializer(many=True, read_only=True)
    attendee_count = serializers.SerializerMethodField()
    total_enrollments = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'language', 'location',
            'starts_at', 'ends_at', 'capacity', 'created_by',
            'created_at', 'updated_at', 'attendees', 'attendee_count',
            'total_enrollments', 'available_seats'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at', 'attendees']

    def get_attendee_count(self, obj):
        return obj.attendees.count()

    def get_total_enrollments(self, obj):
        return obj.enrollments.filter(status='enrolled').count()

    def get_available_seats(self, obj):
        if obj.capacity is None:
            return None
        active_enrollments = obj.enrollments.filter(status='enrolled').count()
        return obj.capacity - active_enrollments


