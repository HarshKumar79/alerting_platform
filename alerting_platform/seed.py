import os
import django
from django.utils import timezone
from datetime import timedelta

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "alerting_platform.settings")
django.setup()

from django.contrib.auth.models import User
from notifications.models import Team, TeamMembership, Alert

def run():
    # Create teams
    eng_team = Team.objects.create(name='Engineering')
    mkt_team = Team.objects.create(name='Marketing')

    # Create users
    user1 = User.objects.create_user(username='eng_user', email='eng@example.com', password='pass')
    user2 = User.objects.create_user(username='mkt_user', email='mkt@example.com', password='pass')
    user3 = User.objects.create_user(username='solo_user', email='solo@example.com', password='pass')  # No team

    # Assign teams
    TeamMembership.objects.create(user=user1, team=eng_team)
    TeamMembership.objects.create(user=user2, team=mkt_team)

    # Create alerts
    now = timezone.now()
    Alert.objects.create(
        title='Org-Wide Info Alert',
        message='This is for everyone! (Info severity)',
        severity='info',
        start_time=now - timedelta(hours=1),
        expiry_time=now + timedelta(days=7),
        visibility_type='org'
    )

    Alert.objects.create(
        title='Engineering Warning Alert',
        message='Team-specific warning for Engineering.',
        severity='warning',
        start_time=now,
        expiry_time=now + timedelta(days=3),
        visibility_type='team'
    ).teams.add(eng_team)

    Alert.objects.create(
        title='User-Specific Critical Alert',
        message='Direct to solo_user (Critical).',
        severity='critical',
        start_time=now,
        expiry_time=now + timedelta(days=1),
        visibility_type='user'
    ).users.add(user3)

    print("Seed data created! Test with API calls.")

if __name__ == "__main__":
    run()
