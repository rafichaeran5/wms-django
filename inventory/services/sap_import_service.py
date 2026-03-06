import pandas as pd

from django.db import transaction
from django.utils.dateparse import parse_date

from inventory.models import (
    Product,
    Batch,
    Inventory,
    InventoryTransaction
)

from inventory.services.bin_resolver import get_or_create_bin


def safe_int(value):
    """
    Convert SAP numeric format safely
    """
    if pd.isna(value):
        return 0

    try:
        value = str(value).replace(",", "").strip()
        return int(float(value))
    except Exception:
        return 0


def safe_string(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


@transaction.atomic
def process_sap_excel(excel_file):
    """
    Import SAP stock report into WMS.

    Steps:
    1. Detect header
    2. Parse bin code
    3. Auto create rack + bin
    4. Create product if not exist
    5. Create batch
    6. Update inventory
    """

    # ---------------------------
    # LOAD RAW EXCEL
    # ---------------------------

    raw = pd.read_excel(excel_file, header=None)

    header_row = None

    for i, row in raw.iterrows():

        values = [str(v).strip() for v in row.values]

        if "Material" in values and "Storage Bin" in values:
            header_row = i
            break

    if header_row is None:
        raise Exception("SAP header row not found")

    df = pd.read_excel(excel_file, header=header_row)

    df.columns = df.columns.str.strip()

    print("SAP COLUMNS DETECTED:", df.columns.tolist())

    # ---------------------------
    # PROCESS ROWS
    # ---------------------------

    for _, row in df.iterrows():

        part_number = safe_string(row.get("Material"))
        part_name = safe_string(row.get("Material Description"))
        batch_number = safe_string(row.get("GR Number"))
        bin_code = safe_string(row.get("Storage Bin"))

        if not part_number or not bin_code:
            continue

        quantity = safe_int(row.get("Available stock"))

        if quantity <= 0:
            continue

        # ---------------------------
        # CREATE PRODUCT
        # ---------------------------

        product, _ = Product.objects.get_or_create(
            part_number=part_number,
            defaults={
                "part_name": part_name
            }
        )

        # ---------------------------
        # PARSE RECEIVED DATE
        # ---------------------------

        received_date = None

        if "GR Date" in df.columns:
            received_date = pd.to_datetime(
                row.get("GR Date"),
                errors="coerce"
            )

            if pd.isna(received_date):
                received_date = None
            else:
                received_date = received_date.date()

        if not received_date:
            from django.utils import timezone
            received_date = timezone.now().date()

        # ---------------------------
        # CREATE OR UPDATE BATCH
        # ---------------------------

        batch, created = Batch.objects.get_or_create(
            product=product,
            batch_number=batch_number,
            defaults={
                "received_date": received_date,
                "quantity_initial": quantity,
                "quantity_remaining": quantity
            }
        )

        if not created:
            batch.quantity_initial = quantity
            batch.quantity_remaining = quantity
            batch.received_date = received_date
            batch.save()

        # ---------------------------
        # RESOLVE BIN
        # ---------------------------

        bin_obj = get_or_create_bin(bin_code)

        # ---------------------------
        # CREATE / UPDATE INVENTORY
        # ---------------------------

        # ---------------------------
# CREATE / UPDATE INVENTORY
# ---------------------------

        inventory, created = Inventory.objects.get_or_create(
            batch=batch,
            bin=bin_obj,
            defaults={
                "quantity": quantity
            }
        )

        if not created:
            # jika inventory sudah ada → update jumlah sesuai SAP
            inventory.quantity += quantity
            inventory.save()

        # ---------------------------
        # TRANSACTION LOG
        # ---------------------------

        InventoryTransaction.objects.create(
            batch=batch,
            transaction_type="IN",
            quantity=quantity
        )