from inventory.models import Batch, Inventory
from django.db.models import Sum


def sync_batch_quantities():

    batches = Batch.objects.all()

    for batch in batches:

        total_inventory = (
            Inventory.objects
            .filter(batch=batch)
            .aggregate(total=Sum("quantity"))["total"]
        ) or 0

        batch.quantity_remaining = total_inventory
        batch.save()