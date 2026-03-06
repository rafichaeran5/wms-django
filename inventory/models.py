from django.db import models
from django.core.exceptions import ValidationError

class Product(models.Model):

    part_number = models.CharField(max_length=100, unique=True)

    part_name = models.CharField(max_length=255)

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.part_number} - {self.part_name}"

class Rack(models.Model):
    code = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.code


class Bin(models.Model):
    rack = models.ForeignKey(
        Rack,
        on_delete=models.CASCADE,
        related_name='bins'
    )
    level = models.CharField(max_length=2)
    row = models.PositiveIntegerField()
    column = models.PositiveIntegerField()

    storage_type = models.CharField(max_length=50)

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bins'
    )

    full_bin_code = models.CharField(max_length=50, unique=True)

    class Meta:
        unique_together = ('rack', 'level', 'row', 'column')

    def is_empty(self):
        return not self.inventories.exists()

    def __str__(self):
        return self.full_bin_code


class Batch(models.Model):
    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('HOLD', 'Hold'),
        ('SCRAPPED', 'Scrapped'),
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='batches'
    )
    batch_number = models.CharField(max_length=100)
    received_date = models.DateField()

    quantity_initial = models.PositiveIntegerField()
    quantity_remaining = models.PositiveIntegerField()
    quantity_damaged = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    class Meta:
        ordering = ['received_date']

    def __str__(self):
        return f"{self.batch_number} ({self.product.part_number})"
    
class Inventory(models.Model):

    batch = models.ForeignKey(
        "Batch",
        on_delete=models.CASCADE,
        related_name="inventories"
    )

    bin = models.ForeignKey(
        "Bin",
        on_delete=models.CASCADE,
        related_name="inventories"
    )

    quantity = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("batch", "bin")

class Issue(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    total_quantity = models.IntegerField()

    is_standard_flow = models.BooleanField(default=True)
    alasan_pilih_batch_lain = models.CharField(max_length=255, blank=True, null=True)
    selisih_hari_batch = models.IntegerField(default=0)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pengeluaran {self.product.part_number} - {self.total_quantity}"

class IssueAllocation(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="allocations")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    quantity_taken = models.IntegerField()

    def __str__(self):
        return f"{self.batch} - {self.quantity_taken}"


class InventoryTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('IN', 'Inbound'),
        ('OUT', 'Outbound'),
        ('ADJUSTMENT_DAMAGE', 'Damage Adjustment'),
    ]

    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=30, choices=TRANSACTION_TYPES)
    quantity = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_type} - {self.quantity}"
    
