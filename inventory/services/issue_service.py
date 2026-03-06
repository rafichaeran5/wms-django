from django.db import transaction
from django.utils import timezone
from inventory.models import Batch, Issue, IssueAllocation, InventoryTransaction, Inventory, Bin
from django.core.exceptions import ValidationError

def get_fifo_batches(product, required_qty):
    batches = Batch.objects.filter(
        product=product,
        quantity_remaining__gt=0,
        status='ACTIVE'
    ).order_by('received_date')

    allocation_plan = []
    remaining = required_qty

    for batch in batches:
        if remaining <= 0:
            break

        take_qty = min(batch.quantity_remaining, remaining)
        allocation_plan.append((batch, take_qty))
        remaining -= take_qty

    if remaining > 0:
        raise Exception("Insufficient stock for FIFO allocation")

    return allocation_plan


@transaction.atomic
def execute_issue(product, total_quantity):

    remaining = total_quantity

    # create issue record
    issue = Issue.objects.create(
        product=product,
        total_quantity=total_quantity
    )

    batches = Batch.objects.select_for_update().filter(
        product=product,
        status='ACTIVE',
        quantity_remaining__gt=0
    ).order_by('received_date')

    if not batches.exists():
        raise ValidationError("No available stock.")

    for batch in batches:

        if remaining <= 0:
            break

        inventories = Inventory.objects.select_for_update().filter(
            batch=batch,
            quantity__gt=0
        ).order_by('bin__level', 'bin__row', 'bin__column')

        for inv in inventories:

            if remaining <= 0:
                break

            take_qty = min(inv.quantity, remaining)

            # reduce inventory
            inv.quantity -= take_qty
            inv.save()

            # reduce batch quantity
            batch.quantity_remaining -= take_qty
            batch.save()

            # save allocation
            IssueAllocation.objects.create(
                issue=issue,
                batch=batch,
                quantity_taken=take_qty
            )

            # save transaction
            InventoryTransaction.objects.create(
                batch=batch,
                transaction_type="OUT",
                quantity=take_qty
            )

            remaining -= take_qty

            # delete empty inventory
            if inv.quantity == 0:
                inv.delete()

            # cleanup empty bin
            if not inv.bin.inventories.exists():
                inv.bin.product = None
                inv.bin.save()

    if remaining > 0:
        raise ValidationError("Stock not sufficient.")

    return issue