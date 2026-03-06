from django.urls import path
from . import views

urlpatterns = [

    path("", views.dashboard, name="dashboard"),

    path("inbound/", views.inbound_view, name="inbound"),

    path("issue/", views.issue_view, name="issue"),

    path("transactions/", views.transaction_history, name="transactions"),

    path("import-sap/", views.import_sap_excel, name="import_excel"),

    # INVENTORY NAVIGATION

    path("inventory/", views.inventory_view, name="inventory"),

    path(
        "inventory/rack/<str:rack_code>/",
        views.rack_view,
        name="rack_view"
    ),

    path(
        "inventory/bin/<int:bin_id>/",
        views.bin_detail,
        name="bin_detail"
    ),

    path(
    "product/<int:product_id>/upload-image/",
    views.upload_product_image,
    name="upload_product_image"
    ),
    path(
    "transactions/delete/<int:transaction_id>/",
    views.delete_transaction,
    name="delete_transaction"
    ),
     path(
    "transactions/delete-all/",
    views.delete_all_transactions,
    name="delete_all_transactions"
    ),
    path(
    "product/<str:part_number>/",
    views.product_stock_summary,
    name="product_stock_summary"
    ),
    path(
    "product/<int:product_id>/upload-image/",
    views.upload_product_image,
    name="upload_product_image"
    )
]