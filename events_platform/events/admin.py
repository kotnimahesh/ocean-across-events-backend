from django.contrib import admin
from .models import Event, EventAttendee


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_by', 'start_time', 'location', 'created_at']
    list_filter = ['created_at', 'start_time']
    search_fields = ['title', 'description', 'location']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(EventAttendee)
class EventAttendeeAdmin(admin.ModelAdmin):
    list_display = ['user', 'event', 'joined_at']
    list_filter = ['joined_at', 'event']
    search_fields = ['user__username', 'event__title']
