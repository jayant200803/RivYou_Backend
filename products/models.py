from django.db import models


class Product(models.Model):
    """Represents a single product in the catalog."""

    CATEGORY_CHOICES = [
        ('Smartphones', 'Smartphones'),
        ('Chargers', 'Chargers'),
        ('Back Covers', 'Back Covers'),
    ]

    product_name = models.CharField(max_length=255, db_index=True)
    product_description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES, db_index=True)
    # Tags stored as comma-separated string; indexed for filtering
    tags = models.CharField(max_length=500, blank=True, default='', db_index=True)

    class Meta:
        db_table = 'products'
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['tags']),
        ]

    def __str__(self):
        return f"[{self.id}] {self.product_name} ({self.category})"

    def get_tags_list(self):
        """Return tags as a Python list."""
        if not self.tags:
            return []
        return [t.strip().lower() for t in self.tags.split(',') if t.strip()]
