from django.contrib import admin
from .models import Profile, EmailOTP


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['user__email', 'user__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ['user', 'otp_code', 'created_at', 'attempts', 'is_expired']
    list_filter = ['created_at', 'attempts']
    search_fields = ['user__email', 'otp_code']
    readonly_fields = ['created_at', 'otp_code']

    def is_expired(self, obj):
        return obj.is_expired()
    is_expired.boolean = True
