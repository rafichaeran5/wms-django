from django.db import transaction
from inventory.models import Batch, InventoryTransaction
from inventory.services.location_service import assign_batch_to_bin


@transaction.atomic
def inbound_product(product, batch_number, received_date, quantity, bin_id):
    batch = Batch.objects.create(
        product=product,
        batch_number=batch_number,
        received_date=received_date,
        quantity_initial=quantity,
        quantity_remaining=quantity
    )

    assign_batch_to_bin(
        batch_id=batch.id,
        bin_id=bin_id,
        quantity=quantity
    )

    InventoryTransaction.objects.create(
        batch=batch,
        transaction_type="IN",
        quantity=quantity
    )

    return batch
