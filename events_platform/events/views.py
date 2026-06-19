from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q, Count
from django.utils import timezone
from django.shortcuts import get_object_or_404
from accounts.permissions import IsFacilitator, IsSeeker, IsOwnerOrReadOnly
from .models import Event, Enrollment
from .serializers import EventSerializer, EnrollmentSerializer
from .tasks import schedule_enrollment_followup


class EventPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = EventPagination

    def get_permissions(self):
        if self.action in ['create']:
            permission_classes = [IsAuthenticated, IsFacilitator]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [IsAuthenticated, IsFacilitator, IsOwnerOrReadOnly]
        elif self.action in ['enroll', 'cancel_enrollment']:
            permission_classes = [IsAuthenticated, IsSeeker]
        elif self.action in ['my_events']:
            permission_classes = [IsAuthenticated, IsFacilitator]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = Event.objects.filter(starts_at__gte=timezone.now()).select_related('created_by')

        # Filter by location (case-insensitive)
        location = self.request.query_params.get('location')
        if location:
            queryset = queryset.filter(location__iexact=location)

        # Filter by language (case-insensitive)
        language = self.request.query_params.get('language')
        if language:
            queryset = queryset.filter(language__iexact=language)

        # Filter by starts_after
        starts_after = self.request.query_params.get('starts_after')
        if starts_after:
            try:
                queryset = queryset.filter(starts_at__gte=starts_after)
            except:
                pass

        # Filter by starts_before
        starts_before = self.request.query_params.get('starts_before')
        if starts_before:
            try:
                queryset = queryset.filter(starts_at__lte=starts_before)
            except:
                pass

        # Search in title and description
        q = self.request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) | Q(description__icontains=q)
            )

        return queryset.order_by('starts_at')

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Validate starts_at < ends_at
        if serializer.validated_data['starts_at'] >= serializer.validated_data['ends_at']:
            return Response(
                {'error': 'starts_at must be before ends_at'},
                status=status.HTTP_400_BAD_REQUEST
            )

        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def enroll(self, request, pk=None):
        event = self.get_object()

        # Check if event has ended
        if event.ends_at <= timezone.now():
            return Response(
                {'error': 'Cannot enroll in past events'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check capacity
        if event.capacity:
            active_enrollments = Enrollment.objects.filter(
                event=event,
                status='enrolled'
            ).count()
            if active_enrollments >= event.capacity:
                return Response(
                    {'error': 'Event is at full capacity'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Check for duplicate active enrollment
        existing_enrollment = Enrollment.objects.filter(
            event=event,
            seeker=request.user,
            status='enrolled'
        ).first()

        if existing_enrollment:
            return Response(
                {'error': 'You are already enrolled in this event'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create enrollment
        enrollment = Enrollment.objects.create(
            event=event,
            seeker=request.user,
            status='enrolled'
        )
        # Schedule followup email (1 hour after enrollment)
        schedule_enrollment_followup(enrollment.id)

        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def cancel_enrollment(self, request, pk=None):
        event = self.get_object()

        try:
            enrollment = Enrollment.objects.get(
                event=event,
                seeker=request.user,
                status='enrolled'
            )
        except Enrollment.DoesNotExist:
            return Response(
                {'error': 'No active enrollment found'},
                status=status.HTTP_404_NOT_FOUND
            )

        enrollment.status = 'canceled'
        enrollment.save()
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def my_events(self, request):
        facilitator = request.user
        events = Event.objects.filter(created_by=facilitator).annotate(
            total_enrollments=Count('enrollments', filter=Q(enrollments__status='enrolled'))
        ).select_related('created_by')

        page = self.paginate_queryset(events)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)


class EnrollmentListView(generics.ListAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsSeeker]
    pagination_class = EventPagination

    def get_queryset(self):
        return Enrollment.objects.filter(
            seeker=self.request.user,
            status='enrolled'
        ).select_related('event')


class UpcomingEnrollmentsView(generics.ListAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsSeeker]
    pagination_class = EventPagination

    def get_queryset(self):
        now = timezone.now()
        return Enrollment.objects.filter(
            seeker=self.request.user,
            status='enrolled',
            event__ends_at__gt=now
        ).select_related('event').order_by('event__starts_at')


class PastEnrollmentsView(generics.ListAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsSeeker]
    pagination_class = EventPagination

    def get_queryset(self):
        now = timezone.now()
        return Enrollment.objects.filter(
            seeker=self.request.user,
            event__ends_at__lte=now
        ).select_related('event').order_by('-event__ends_at')
