from django.conf import settings
from django.db import models


class SearchLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='search_logs',
    )
    query = models.CharField(max_length=255, db_index=True)
    results_count = models.IntegerField(default=0)
    category_filter = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'search_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['query']),
        ]

    def __str__(self):
        return f"[{self.user.username}] '{self.query}' → {self.results_count} results"
