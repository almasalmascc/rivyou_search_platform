from django.db import models
from django.contrib.postgres.indexes import GinIndex


class Product(models.Model):
    product_name = models.CharField(max_length=255)
    product_description = models.TextField()
    category = models.CharField(max_length=100)
    tags = models.JSONField(default=list)

    class Meta:
        indexes = [
            models.Index(fields=['category']),
            GinIndex(fields=['tags']),
        ]

    def __str__(self):
        return self.product_name


class BlacklistedToken(models.Model):
    jti = models.CharField(max_length=255, unique=True, db_index=True)
    token = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def __str__(self):
        return f"Blacklisted {self.jti}"