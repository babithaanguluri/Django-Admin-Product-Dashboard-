from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    managed_category = models.CharField(
        max_length=50,
        choices=[('Electronics', 'Electronics'), ('Books', 'Books')],
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile ({self.managed_category})"


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Electronics', 'Electronics'),
        ('Books', 'Books'),
    ]
    name = models.CharField(max_length=255)
    sku = models.CharField(
        max_length=100,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Z]{3,10}\d{4,6}$',
                message="SKU must be in the format 'AAAA1234' (3 to 10 uppercase letters followed by 4 to 6 digits)."
            )
        ]
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)

    def __str__(self):
        return self.name


class StockAudit(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='audit_logs')
    delta = models.IntegerField(default=0)
    reason = models.TextField()
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Audit for {self.product.name} at {self.created_at}"
