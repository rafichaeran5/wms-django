from django.contrib import admin
from .models import Product, Rack, Bin, Batch, Inventory, InventoryTransaction


admin.site.register(Product)
admin.site.register(Rack)
admin.site.register(Bin)
admin.site.register(Batch)
admin.site.register(Inventory)
admin.site.register(InventoryTransaction)