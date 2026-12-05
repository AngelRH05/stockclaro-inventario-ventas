from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from .models import DetalleVenta, Movimiento, Producto, Venta
from .services import registrar_movimiento, registrar_venta


class OperacionesTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('prueba', password='UnaClaveDePrueba!')
        self.a = Producto.objects.create(sku='A', nombre='Mouse', categoria='TI', precio='10.10')
        self.b = Producto.objects.create(sku='B', nombre='Cable', categoria='TI', precio='5.25')
        registrar_movimiento(producto_id=self.a.pk, tipo='ENTRADA', cantidad=5, motivo='Inicial', usuario=self.user)
        registrar_movimiento(producto_id=self.b.pk, tipo='ENTRADA', cantidad=1, motivo='Inicial', usuario=self.user)

    def test_venta_calcula_total_y_conserva_precio_historico(self):
        venta = registrar_venta(cliente='Ejemplo', lineas=[(self.a.pk, 2)], usuario=self.user)
        self.a.refresh_from_db()
        self.assertEqual(self.a.stock, 3)
        self.assertEqual(venta.total, Decimal('20.20'))
        self.a.precio = Decimal('99.00')
        self.a.save()
        self.assertEqual(venta.detalles.get().precio_unitario, Decimal('10.10'))
        self.assertEqual(Movimiento.objects.filter(venta=venta).count(), 1)

    def test_venta_incompleta_revierte_todo(self):
        with self.assertRaises(ValidationError):
            registrar_venta(cliente='Ejemplo', lineas=[(self.a.pk, 1), (self.b.pk, 2)], usuario=self.user)
        self.a.refresh_from_db()
        self.assertEqual(self.a.stock, 5)
        self.assertFalse(Venta.objects.exists())
        self.assertFalse(DetalleVenta.objects.exists())
        self.assertEqual(Movimiento.objects.count(), 2)

    def test_lineas_repetidas_se_agrupan_y_no_evaden_stock(self):
        with self.assertRaises(ValidationError):
            registrar_venta(cliente='', lineas=[(self.a.pk, 3), (self.a.pk, 3)], usuario=self.user)
        venta = registrar_venta(cliente='', lineas=[(self.a.pk, 1), (self.a.pk, 2)], usuario=self.user)
        self.assertEqual(venta.detalles.get().cantidad, 3)
        self.assertEqual(venta.total, Decimal('30.30'))

    def test_salida_insuficiente_y_cantidad_invalida_no_cambian_stock(self):
        for cantidad in [6, 0, -1]:
            with self.assertRaises(ValidationError):
                registrar_movimiento(producto_id=self.a.pk, tipo='SALIDA', cantidad=cantidad,
                                     motivo='Prueba', usuario=self.user)
        self.a.refresh_from_db()
        self.assertEqual(self.a.stock, 5)

    def test_producto_inactivo_no_se_vende(self):
        self.a.activo = False
        self.a.save()
        with self.assertRaises(ValidationError):
            registrar_venta(cliente='', lineas=[(self.a.pk, 1)], usuario=self.user)

    def test_vistas_requieren_login_y_renderizan(self):
        for nombre in ['inicio', 'productos', 'producto_nuevo', 'movimientos', 'movimiento_nuevo', 'ventas', 'venta_nueva', 'ventas_csv']:
            url = reverse(nombre)
            self.assertEqual(self.client.get(url).status_code, 302)
            self.client.force_login(self.user)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.client.logout()

    def test_post_venta_valida_y_stock_insuficiente(self):
        self.client.force_login(self.user)
        datos = {'cliente': 'Prueba', 'lineas-TOTAL_FORMS': '1', 'lineas-INITIAL_FORMS': '0',
                 'lineas-MIN_NUM_FORMS': '1', 'lineas-MAX_NUM_FORMS': '30',
                 'lineas-0-producto': str(self.a.pk), 'lineas-0-cantidad': '2'}
        response = self.client.post(reverse('venta_nueva'), datos)
        venta = Venta.objects.get()
        self.assertRedirects(response, reverse('venta_detalle', args=[venta.pk]))
        datos['lineas-0-cantidad'] = '10'
        response = self.client.post(reverse('venta_nueva'), datos)
        self.assertContains(response, 'Stock insuficiente')
        self.assertEqual(Venta.objects.count(), 1)

    def test_csv_neutraliza_formulas(self):
        registrar_venta(cliente='=1+1', lineas=[(self.a.pk, 1)], usuario=self.user)
        self.client.force_login(self.user)
        response = self.client.get(reverse('ventas_csv'))
        self.assertIn("'=1+1", response.content.decode('utf-8-sig'))

    def test_formulario_no_admite_cantidad_negativa(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('movimiento_nuevo'), {
            'producto': self.a.pk, 'tipo': 'ENTRADA', 'cantidad': -2, 'motivo': 'Prueba'})
        self.assertEqual(response.status_code, 200)
        self.a.refresh_from_db()
        self.assertEqual(self.a.stock, 5)
