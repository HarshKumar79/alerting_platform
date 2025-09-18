from abc import ABC, abstractmethod
from django.utils import timezone
from .models import NotificationDelivery, UserAlertState

class DeliveryStrategy(ABC):
    """Strategy Pattern: Abstract for delivery channels. Extensible for Email/SMS."""
    @abstractmethod
    def deliver(self, alert, user):
        pass

class InAppDelivery(DeliveryStrategy):
    """MVP: In-app 'delivery' (logs + updates state). No real push."""
    def deliver(self, alert, user):
        # In future: add to user's in-app queue/session
        pass  # Virtual delivery

class ReminderService:
    """SRP: Handles all reminder logic. Injectable strategy for extensibility."""
    def __init__(self, delivery_strategy=InAppDelivery()):
        self.delivery_strategy = delivery_strategy

    def get_or_create_state(self, user, alert):
        return UserAlertState.objects.get_or_create(user=user, alert=alert)[0]

    def should_remind(self, state, alert):
        if not alert.reminders_enabled or not alert.is_active:
            return False
        now = timezone.now()
        if state.last_snoozed_date == now.date():
            return False  # Snoozed today
        if now < alert.start_time or now > alert.expiry_time:
            return False
        if state.last_reminded_at is None:
            return True  # First reminder
        delta = now - state.last_reminded_at
        return delta >= alert.reminder_frequency

    def check_and_deliver(self, alert, user):
        state = self.get_or_create_state(user, alert)
        if not self.should_remind(state, alert):
            return False
        self.deliver(alert, user, state)
        return True

    def deliver(self, alert, user, state):
        self.delivery_strategy.deliver(alert, user)
        NotificationDelivery.objects.create(alert=alert, user=user)
        state.last_reminded_at = timezone.now()
        state.save()