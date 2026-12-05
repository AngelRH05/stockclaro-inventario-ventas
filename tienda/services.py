"""Operaciones de negocio: stock y documentos se guardan juntos o se revierten."""
from collections import Counter
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from .models import DetalleVenta, Movimiento, Producto, Venta


@transaction.atomic
def registrar_movimiento(*, producto_id, tipo, cantidad, motivo, usuario):
    if tipo not in (Movimiento.Tipo.ENTRADA, Movimiento.Tipo.SALIDA):
        raise ValidationError('Tipo de movimiento inválido.')
    if not isinstance(cantidad, int) or cantidad <= 0:
        raise ValidationError('La cantidad debe ser un entero mayor a cero.')
    producto = Producto.objects.select_for_update().get(pk=producto_id, activo=True)
    if tipo == Movimiento.Tipo.SALIDA:
        actualizado = Producto.objects.filter(pk=producto.pk, stock__gte=cantidad).update(stock=F('stock') - cantidad)
        if not actualizado:
            raise ValidationError(f'Stock insuficiente para {producto.nombre}.')
    else:
        Producto.objects.filter(pk=producto.pk).update(stock=F('stock') + cantidad)
    return Movimiento.objects.create(producto=producto, tipo=tipo, cantidad=cantidad, motivo=motivo, usuario=usuario)


@transaction.atomic
def registrar_venta(*, cliente, lineas, usuario):
    cantidades = Counter()
    for producto_id, cantidad in lineas:
        if not isinstance(cantidad, int) or cantidad <= 0:
            raise ValidationError('Todas las cantidades deben ser enteros mayores a cero.')
        cantidades[int(producto_id)] += cantidad
    if not cantidades:
        raise ValidationError('Agrega al menos un producto.')
    # Orden estable de bloqueo para reducir interbloqueos en MySQL.
    productos = {p.pk: p for p in Producto.objects.select_for_update().filter(
        pk__in=cantidades, activo=True).order_by('pk')}
    if len(productos) != len(cantidades):
        raise ValidationError('Uno de los productos ya no está disponible.')
    venta = Venta.objects.create(cliente=cliente.strip() or 'Consumidor final', usuario=usuario)
    total = Decimal('0.00')
    for producto_id in sorted(cantidades):
        producto, cantidad = productos[producto_id], cantidades[producto_id]
        # El filtro condicional impide stock negativo incluso si otra solicitud vende a la vez.
        actualizado = Producto.objects.filter(pk=producto_id, stock__gte=cantidad).update(stock=F('stock') - cantidad)
        if not actualizado:
            raise ValidationError(f'Stock insuficiente para {producto.nombre}. Disponible: {producto.stock}.')
        detalle = DetalleVenta.objects.create(venta=venta, producto=producto, nombre_producto=producto.nombre,
                                             cantidad=cantidad, precio_unitario=producto.precio)
        Movimiento.objects.create(producto=producto, tipo=Movimiento.Tipo.VENTA, cantidad=cantidad,
                                  motivo=str(venta), usuario=usuario, venta=venta)
        total += detalle.subtotal
    venta.total = total
    venta.save(update_fields=['total'])
    return venta
