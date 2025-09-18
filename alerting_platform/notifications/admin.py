from django.contrib import admin
from .models import Team, TeamMembership, Alert, NotificationDelivery, UserAlertState

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ['user', 'team']

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['title', 'severity', 'visibility_type', 'start_time', 'expiry_time', 'is_active']
    list_filter = ['severity', 'visibility_type', 'is_active']
    filter_horizontal = ['teams', 'users'] 

admin.site.register([NotificationDelivery, UserAlertState])