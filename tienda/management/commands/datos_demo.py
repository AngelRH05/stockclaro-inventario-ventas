import secrets
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from tienda.models import Producto
from tienda.services import registrar_movimiento, registrar_venta


class Command(BaseCommand):
    help = 'Crea una demostración ficticia una sola vez, sin borrar ni modificar registros existentes.'

    @transaction.atomic
    def handle(self, *args, **options):
        if Producto.objects.exists():
            raise CommandError('Ya hay productos. No se modificó la información existente.')
        User = get_user_model()
        if User.objects.filter(username='demo').exists():
            raise CommandError('El usuario demo ya existe. No se modificó su contraseña.')
        clave = secrets.token_urlsafe(12)
        usuario = User.objects.create_user(username='demo', password=clave)
        catalogo = [
            ('TEC-001', 'Mouse inalámbrico', 'Accesorios', '45.90', 24, 5),
            ('TEC-002', 'Teclado compacto', 'Accesorios', '89.00', 15, 4),
            ('TEC-003', 'Cable USB-C', 'Conectividad', '25.00', 6, 8),
            ('TEC-004', 'Soporte para laptop', 'Oficina', '79.90', 12, 4),
            ('TEC-005', 'Hub USB 4 puertos', 'Conectividad', '59.00', 3, 5),
            ('TEC-006', 'Audífonos con micrófono', 'Audio', '115.00', 18, 5),
            ('TEC-007', 'Mousepad de escritorio', 'Oficina', '35.00', 22, 5),
            ('TEC-008', 'Memoria USB 64 GB', 'Almacenamiento', '32.90', 30, 8),
        ]
        productos = []
        for sku, nombre, categoria, precio, cantidad, minimo in catalogo:
            producto = Producto.objects.create(sku=sku, nombre=nombre, categoria=categoria,
                                              precio=Decimal(precio), stock_minimo=minimo)
            registrar_movimiento(producto_id=producto.pk, tipo='ENTRADA', cantidad=cantidad,
                                 motivo='Carga inicial de demostración', usuario=usuario)
            productos.append(producto)
        for cliente, lineas in [
            ('Cliente de demostración 01', [(productos[0].pk, 2), (productos[1].pk, 1)]),
            ('Cliente de demostración 02', [(productos[3].pk, 1), (productos[6].pk, 2)]),
            ('Cliente de demostración 03', [(productos[5].pk, 1), (productos[7].pk, 3)]),
        ]:
            registrar_venta(cliente=cliente, lineas=lineas, usuario=usuario)
        self.stdout.write(self.style.SUCCESS('Demostración creada con 8 productos y 3 ventas ficticias.'))
        self.stdout.write(f'Usuario: demo\nContraseña local: {clave}\nGuárdala para ingresar. No se publica en GitHub.')
