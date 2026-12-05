from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Producto(models.Model):
    sku = models.CharField('Código SKU', max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    categoria = models.CharField('Categoría', max_length=60)
    precio = models.DecimalField('Precio de venta', max_digits=10, decimal_places=2,
                                 validators=[MinValueValidator(Decimal('0.01'))])
    stock = models.PositiveIntegerField(default=0, editable=False)
    stock_minimo = models.PositiveIntegerField('Stock mínimo', default=5)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        constraints = [models.CheckConstraint(condition=models.Q(precio__gt=0), name='precio_positivo')]

    def __str__(self):
        return f'{self.sku} · {self.nombre}'

    @property
    def bajo_stock(self):
        return self.stock <= self.stock_minimo


class Venta(models.Model):
    fecha = models.DateTimeField(auto_now_add=True)
    cliente = models.CharField(max_length=120, default='Consumidor final')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ['-fecha', '-pk']

    def __str__(self):
        return f'VEN-{self.pk:05d}'


class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.PROTECT, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    nombre_producto = models.CharField(max_length=120)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='detalle_cantidad_positiva'),
            models.UniqueConstraint(fields=['venta', 'producto'], name='producto_unico_por_venta'),
        ]

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


class Movimiento(models.Model):
    class Tipo(models.TextChoices):
        ENTRADA = 'ENTRADA', 'Entrada'
        SALIDA = 'SALIDA', 'Salida manual'
        VENTA = 'VENTA', 'Venta'

    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    motivo = models.CharField(max_length=200)
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    venta = models.ForeignKey(Venta, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        ordering = ['-fecha', '-pk']
        constraints = [models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='movimiento_cantidad_positiva')]
