"""
Signals for cache invalidation when data changes.
"""
import logging
from django.core.cache import cache
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Submission, Employee

logger = logging.getLogger(__name__)

DASHBOARD_CACHE_KEYS = [
    "dashboard:summary",
    "dashboard:departments",
    "dashboard:themes",
    "dashboard:tracker",
]


def _invalidate_dashboard_cache():
    """Clear all dashboard cache keys."""
    cache.delete_many(DASHBOARD_CACHE_KEYS)
    logger.debug("Dashboard cache invalidated")


@receiver(post_save, sender=Submission)
def invalidate_on_submission_save(sender, instance, **kwargs):
    _invalidate_dashboard_cache()


@receiver(post_delete, sender=Submission)
def invalidate_on_submission_delete(sender, instance, **kwargs):
    _invalidate_dashboard_cache()


@receiver(post_save, sender=Employee)
def invalidate_on_employee_save(sender, instance, **kwargs):
    _invalidate_dashboard_cache()
