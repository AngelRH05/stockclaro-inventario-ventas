from django.contrib import admin
from .models import Producto, Venta, Movimiento, DetalleVenta


@admin.register(Producto, Venta, Movimiento, DetalleVenta)
class RegistroSoloLectura(admin.ModelAdmin):
    """Las operaciones se hacen desde la app para no saltarse el control de stock."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
