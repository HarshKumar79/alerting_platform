from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class Team(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class TeamMembership(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='team_membership')
    team = models.ForeignKey(Team, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} - {self.team.name}"

class Alert(models.Model):
    SEVERITY_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    ]
    VISIBILITY_CHOICES = [
        ('org', 'Organization'),
        ('team', 'Team'),
        ('user', 'User'),
    ]

    title = models.CharField(max_length=200)
    message = models.TextField()
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    start_time = models.DateTimeField()
    expiry_time = models.DateTimeField()
    reminder_frequency = models.DurationField(default=timedelta(hours=2))
    is_active = models.BooleanField(default=True)
    reminders_enabled = models.BooleanField(default=True)  # Enable/disable reminders
    visibility_type = models.CharField(max_length=10, choices=VISIBILITY_CHOICES)
    teams = models.ManyToManyField(Team, blank=True)
    users = models.ManyToManyField(User, blank=True)

    def __str__(self):
        return self.title

    def get_target_users(self):
        #helper for analytics: Get users who should receive this alert.
        if self.visibility_type == 'org':
            return User.objects.all()
        elif self.visibility_type == 'team':
            user_ids = TeamMembership.objects.filter(team__in=self.teams.all()).values_list('user_id', flat=True).distinct()
            return User.objects.filter(id__in=user_ids)
        elif self.visibility_type == 'user':
            return self.users.all()
        return User.objects.none()

    def get_snoozed_percentage(self):
        # for admin view: % of target users who snoozed today.
        target_users = self.get_target_users()
        if not target_users.exists():
            return 0
        today = timezone.now().date()
        snoozed_count = UserAlertState.objects.filter(
            alert=self,
            last_snoozed_date=today,
            user__in=target_users
        ).count()
        return round((snoozed_count / target_users.count()) * 100, 2)

class NotificationDelivery(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    delivered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-delivered_at']

    def __str__(self):
        return f"{self.user.username} - {self.alert.title}"

class UserAlertState(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE)
    is_read = models.BooleanField(default=False)
    last_snoozed_date = models.DateField(null=True, blank=True)
    last_reminded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'alert')

    def __str__(self):
        return f"{self.user.username} - {self.alert.title}"