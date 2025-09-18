from rest_framework import serializers
from django.utils import timezone
from .models import Alert, UserAlertState, Team, TeamMembership
from django.contrib.auth.models import User

class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ['id', 'name']

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']

class AdminAlertSerializer(serializers.ModelSerializer):
    teams = serializers.PrimaryKeyRelatedField(queryset=Team.objects.all(), many=True, required=False)
    users = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), many=True, required=False)
    snoozed_percentage = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = [
            'id', 'title', 'message', 'severity', 'start_time', 'expiry_time',
            'reminder_frequency', 'is_active', 'reminders_enabled', 'visibility_type',
            'teams', 'users', 'snoozed_percentage'
        ]

    def get_snoozed_percentage(self, obj):
        return obj.get_snoozed_percentage()

    def validate(self, data):
        vtype = data.get('visibility_type')
        teams = data.get('teams', [])
        users = data.get('users', [])
        if vtype == 'team' and not teams:
            raise serializers.ValidationError("Teams are required for 'team' visibility.")
        if vtype == 'user' and not users:
            raise serializers.ValidationError("Users are required for 'user' visibility.")
        if vtype == 'org' and (teams or users):
            raise serializers.ValidationError("No teams/users allowed for 'org' visibility.")
        return data

class UserAlertSerializer(serializers.ModelSerializer):
    is_read = serializers.SerializerMethodField()
    is_snoozed = serializers.SerializerMethodField()
    last_reminded_at = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = ['id', 'title', 'message', 'severity', 'is_read', 'is_snoozed', 'last_reminded_at']

    def get_is_read(self, obj):
        user = self.context['request'].user
        state = UserAlertState.objects.get_or_create(user=user, alert=obj)[0]
        return state.is_read

    def get_is_snoozed(self, obj):
        user = self.context['request'].user
        state = UserAlertState.objects.get_or_create(user=user, alert=obj)[0]
        today = timezone.now().date()
        return state.last_snoozed_date == today

    def get_last_reminded_at(self, obj):
        user = self.context['request'].user
        state = UserAlertState.objects.get_or_create(user=user, alert=obj)[0]
        return state.last_reminded_at