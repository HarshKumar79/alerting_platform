from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import Alert, UserAlertState, TeamMembership
from .serializers import AdminAlertSerializer, UserAlertSerializer
from .services import ReminderService, InAppDelivery, NotificationDelivery

def get_relevant_alerts(user):
    """Helper: Query relevant active alerts for a user."""
    now = timezone.now()
    q_active = Q(start_time__lte=now, expiry_time__gte=now, is_active=True)
    
    # base query for org and user-specific alerts
    qs = Alert.objects.filter(
        q_active & (
            Q(visibility_type='org') |
            Q(visibility_type='user', users=user)
        )
    )

    # add team-based alerts if user has a team
    try:
        user_team = user.team_membership.team
        team_alerts = Alert.objects.filter(
            q_active & Q(visibility_type='team', teams=user_team)
        )
        qs = qs | team_alerts  # union with team alerts
    except TeamMembership.DoesNotExist:
        pass  # user has no team, skip team alerts

    return qs.distinct()

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-start_time')
    serializer_class = AdminAlertSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = super().get_queryset()
        severity = self.request.query_params.get('severity')
        if severity:
            qs = qs.filter(severity=severity)
        status_param = self.request.query_params.get('status')
        now = timezone.now()
        if status_param == 'active':
            qs = qs.filter(start_time__lte=now, expiry_time__gte=now, is_active=True)
        elif status_param == 'expired':
            qs = qs.filter(expiry_time__lt=now)
        return qs

    @action(detail=False, methods=['get'])
    def analytics(self, request):
        total_alerts = Alert.objects.count()
        total_delivered = NotificationDelivery.objects.count()
        total_read = UserAlertState.objects.filter(is_read=True).count()
        total_snoozed = UserAlertState.objects.filter(last_snoozed_date__isnull=False).count()  # Total ever snoozed
        
        # breakdown by severity
        severity_breakdown = dict(Alert.SEVERITY_CHOICES)
        for choice in Alert.SEVERITY_CHOICES:
            severity_breakdown[choice[0]] = Alert.objects.filter(severity=choice[0]).count()
        
        # snoozed counts per alert (current day)
        today = timezone.now().date()
        snoozed_per_alert = {}
        for alert in Alert.objects.all():
            snoozed_count = UserAlertState.objects.filter(
                alert=alert, last_snoozed_date=today
            ).count()
            snoozed_per_alert[alert.id] = snoozed_count
        
        data = {
            'total_alerts': total_alerts,
            'delivered_vs_read': {'delivered': total_delivered, 'read': total_read},
            'total_snoozed': total_snoozed,
            'snoozed_per_alert': snoozed_per_alert,
            'by_severity': severity_breakdown,
        }
        return Response(data)

class MyAlertsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        alerts = get_relevant_alerts(user)
        service = ReminderService(InAppDelivery())
        for alert in alerts:
            service.check_and_deliver(alert, user)
        serializer = UserAlertSerializer(alerts, many=True, context={'request': request})
        return Response(serializer.data)

class ReadAlertView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        user = request.user
        alert = get_object_or_404(Alert, pk=pk)
        if not _is_relevant(alert, user):
            return Response(status=status.HTTP_403_FORBIDDEN)
        state = UserAlertState.objects.get_or_create(user=user, alert=alert)[0]
        state.is_read = True
        state.save()
        return Response({'status': 'read'})

class SnoozeAlertView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        user = request.user
        alert = get_object_or_404(Alert, pk=pk)
        if not _is_relevant(alert, user):
            return Response(status=status.HTTP_403_FORBIDDEN)
        state = UserAlertState.objects.get_or_create(user=user, alert=alert)[0]
        state.last_snoozed_date = timezone.now().date()
        state.save()
        return Response({'status': 'snoozed_for_today'})

def _is_relevant(alert, user):
    # helper: Check if alert targets this user.
    if alert.visibility_type == 'org':
        return True
    if alert.visibility_type == 'user' and user in alert.users.all():
        return True
    try:
        team = user.team_membership.team
        if alert.visibility_type == 'team' and team in alert.teams.all():
            return True
    except TeamMembership.DoesNotExist:
        pass
    return False