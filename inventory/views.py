from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Batch, Product, InventoryTransaction, Bin, Inventory, Rack
from django.contrib import messages
from .forms import IssueForm, InboundForm
from inventory.services.inbound_service import inbound_product
from inventory.services.issue_service import execute_issue
from inventory.services.sap_import_service import process_sap_excel
from .forms import IssueForm, InboundForm
from django.db.models import Sum, Count
from collections import defaultdict
from django.views.decorators.http import require_POST
from inventory.services.rack_config import get_rack_layout


def product_stock_summary(request, part_number):

    product = get_object_or_404(
        Product,
        part_number=part_number
    )

    inventories = Inventory.objects.filter(
        batch__product=product
    ).select_related(
        "bin",
        "bin__rack",
        "batch"
    ).order_by(
        "batch__received_date"
    )

    total_qty = sum(inv.quantity for inv in inventories)

    return render(
        request,
        "inventory/product_stock_summary.html",
        {
            "product": product,
            "inventories": inventories,
            "total_qty": total_qty
        }
    )

@require_POST
def delete_all_transactions(request):

    count = InventoryTransaction.objects.count()

    InventoryTransaction.objects.all().delete()

    messages.success(
        request,
        f"{count} transactions deleted successfully"
    )

    return redirect("transactions")

@require_POST
def delete_transaction(request, transaction_id):

    transaction = get_object_or_404(
        InventoryTransaction,
        id=transaction_id
    )

    transaction.delete()

    messages.success(
        request,
        "Transaction deleted successfully"
    )

    return redirect("transactions")

@require_POST
def upload_product_image(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    image = request.FILES.get("image")

    if image:
        product.image = image
        product.save()

    return redirect(request.META.get("HTTP_REFERER"))

def rack_view(request, rack_code):

    rack = get_object_or_404(Rack, code=str(rack_code))

    rows, cols = get_rack_layout(int(rack_code))

    bins = Bin.objects.filter(rack=rack).prefetch_related("inventories")

    bin_map = {}

    for b in bins:
        key = (str(b.level), b.row, b.column)
        bin_map[key] = b

    levels = sorted({b.level for b in bins})

    rack_layout = []

    for level in levels:

        # convert level number → letter
        level_letter = chr(64 + int(level)) if str(level).isdigit() else level

        level_rows = []

        for r in range(1, rows + 1):

            row_cells = []

            for c in range(1, cols + 1):

                bin_obj = bin_map.get((str(level), r, c))

                if bin_obj:

                    total_qty = sum(
                        inv.quantity for inv in bin_obj.inventories.all()
                    )

                    code = f"{rack.code}{level_letter}{r:02d}{c:02d}"

                    row_cells.append({
                        "code": code,
                        "bin_id": bin_obj.id,
                        "has_stock": total_qty > 0
                    })

                else:

                    code = f"{rack.code}{level_letter}{r:02d}{c:02d}"

                    row_cells.append({
                        "code": code,
                        "bin_id": None,
                        "has_stock": False
                    })

            level_rows.append(row_cells)

        rack_layout.append({
            "level": level_letter,
            "rows": level_rows
        })

    return render(
        request,
        "inventory/rack_view.html",
        {
            "rack": rack,
            "rack_layout": rack_layout
        }
    )

def bin_detail(request, bin_id):

    bin_obj = Bin.objects.get(id=bin_id)

    inventories = Inventory.objects.filter(
        bin=bin_obj
    ).select_related(
        "batch",
        "batch__product"
    ).order_by(
        "batch__received_date"
    )

    return render(
        request,
        "inventory/bin_detail.html",
        {
            "bin": bin_obj,
            "inventories": inventories
        }
    )


def transaction_history(request):
    transactions = InventoryTransaction.objects.select_related('batch', 'batch__product').order_by('-timestamp')

    return render(request, 'transactions.html', {
        'transactions': transactions
    })

def dashboard(request):
    product_count = Product.objects.count()
    batch_count = Batch.objects.count()
    inventory_count = Inventory.objects.count()

    return render(request, "dashboard.html", {
        "product_count": product_count,
        "batch_count": batch_count,
        "inventory_count": inventory_count,
    })


def inbound_view(request):

    if request.method == "POST":

        part_number = request.POST.get("product")
        batch_number = request.POST.get("batch_number")
        quantity = request.POST.get("quantity")
        bin_code = request.POST.get("bin_code")

        # =========================
        # CHECK PRODUCT
        # =========================

        try:
            product = Product.objects.get(part_number=part_number)

        except Product.DoesNotExist:

            messages.error(request, "Product not found")
            return redirect("inbound")

        if not bin_code:

            messages.error(request, "Bin code required")
            return redirect("inbound")

        # =========================
        # CHECK BIN
        # =========================

        try:

            # jika bin sudah ada
            bin_obj = Bin.objects.get(full_bin_code=bin_code)

        except Bin.DoesNotExist:

            # parse bin code example 101A0102
            rack_code = bin_code[:3]
            level = bin_code[3]
            row = int(bin_code[4:6])
            column = int(bin_code[6:8])

            rack, _ = Rack.objects.get_or_create(code=rack_code)

            # buat bin baru
            bin_obj = Bin.objects.create(
                rack=rack,
                level=level,
                row=row,
                column=column,
                full_bin_code=bin_code
            )

            messages.info(
                request,
                f"New bin created: {bin_code}"
            )

        # =========================
        # EXECUTE INBOUND
        # =========================

        inbound_product(
            product=product,
            batch_number=batch_number,
            received_date=timezone.now().date(),
            quantity=int(quantity),
            bin_id=bin_obj.id
        )

        messages.success(request, "Inbound success")

        return redirect("inventory")

    return render(request, "inbound.html")

def inventory_view(request):

    query = request.GET.get("bin_code")

    if query:

        # 1️⃣ coba cari BIN dulu
        try:
            bin_obj = Bin.objects.get(full_bin_code=query)

            return redirect(
                f"/inventory/bin/{bin_obj.id}/"
            )

        except Bin.DoesNotExist:
            pass

        # 2️⃣ jika bukan bin → cari PART NUMBER

        product = Product.objects.filter(
            part_number__iexact=query
        ).first()

        if product:

            inventories = Inventory.objects.filter(
                batch__product=product
            ).select_related(
                "bin",
                "bin__rack",
                "batch"
            )

            if inventories.exists():

                return redirect(
                    f"/product/{product.part_number}/"
                )
            else:

                messages.warning(
                    request,
                    "Product found but no stock available"
                )

        else:

            messages.error(
                request,
                "Bin or Product not found"
            )

    racks = Rack.objects.all().order_by("code")

    return render(
        request,
        "inventory/inventory.html",
        {
            "racks": racks
        }
    )

def issue_view(request):

    if request.method == "POST":

        form = IssueForm(request.POST)

        if form.is_valid():

            part_number = form.cleaned_data["product"]
            quantity = form.cleaned_data["quantity"]

            try:

                product = Product.objects.get(part_number=part_number)

            except Product.DoesNotExist:

                messages.error(request, "Product not found")
                return redirect("issue")

            # =========================================
            # FIFO WARNING CHECK
            # =========================================

            batches = Batch.objects.filter(
                product=product,
                quantity_remaining__gt=0
            ).order_by("received_date")

            if batches.exists():

                oldest_batch = batches.first()

                newest_batch = batches.last()

                if newest_batch.received_date > oldest_batch.received_date:

                    diff_days = (
                        newest_batch.received_date -
                        oldest_batch.received_date
                    ).days

                    messages.warning(
                        request,
                        f"⚠ FIFO Warning: "
                        f"Batch {oldest_batch.batch_number} "
                        f"is {diff_days} days older."
                    )

            # =========================================
            # EXECUTE ISSUE
            # =========================================

            try:

                execute_issue(
                    product=product,
                    total_quantity=quantity
                )

                messages.success(
                    request,
                    "Issue created successfully."
                )

                return redirect("issue")

            except ValidationError as exc:

                messages.error(
                    request,
                    f"Issue failed: {exc}"
                )

    else:

        form = IssueForm()

    return render(
        request,
        "issue.html",
        {
            "form": form
        }
    )

def import_sap_excel(request):

    if request.method == "POST":
        excel_file = request.FILES.get("excel_file")

        if not excel_file:
            messages.error(request, "No file uploaded")
            return redirect("import_excel")

        try:
            process_sap_excel(excel_file)
            messages.success(request, "SAP stock imported successfully")
        except Exception as e:
            messages.error(request, f"Import failed: {e}")

        return redirect("inventory")

    return render(request, "import_excel.html")