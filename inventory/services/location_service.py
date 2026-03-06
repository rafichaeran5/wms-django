from django.db import transaction
from django.core.exceptions import ValidationError
from inventory.models import Batch, Bin, Inventory


@transaction.atomic
def assign_batch_to_bin(batch_id: int, bin_id: int, quantity: int):

    batch = Batch.objects.select_for_update().get(id=batch_id)
    bin_obj = Bin.objects.select_for_update().get(id=bin_id)

    if batch.quantity_remaining < quantity:
        raise ValidationError("Not enough batch quantity remaining.")

    # assign product to bin if empty
    if not bin_obj.product:
        bin_obj.product = batch.product
        bin_obj.save()

    if bin_obj.product != batch.product:
        raise ValidationError("Bin already contains different product.")

    inventory, created = Inventory.objects.get_or_create(
        batch=batch,
        bin=bin_obj,
        defaults={'quantity': 0}
    )

    inventory.quantity += quantity
    inventory.save()

    return inventory