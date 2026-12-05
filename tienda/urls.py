from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('productos/', views.productos, name='productos'),
    path('productos/nuevo/', views.producto_form, name='producto_nuevo'),
    path('productos/<int:pk>/editar/', views.producto_form, name='producto_editar'),
    path('movimientos/', views.movimientos, name='movimientos'),
    path('movimientos/nuevo/', views.movimiento_nuevo, name='movimiento_nuevo'),
    path('ventas/', views.ventas, name='ventas'),
    path('ventas/nueva/', views.venta_nueva, name='venta_nueva'),
    path('ventas/<int:pk>/', views.venta_detalle, name='venta_detalle'),
    path('reportes/ventas.csv', views.ventas_csv, name='ventas_csv'),
]
