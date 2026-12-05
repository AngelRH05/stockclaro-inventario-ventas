import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import OperationalError
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import LineasVenta, MovimientoForm, ProductoForm, VentaForm
from .models import DetalleVenta, Movimiento, Producto, Venta
from .services import registrar_movimiento, registrar_venta


@login_required
def inicio(request):
    hoy = timezone.localdate()
    catalogo = Producto.objects.filter(activo=True)
    ventas_hoy = Venta.objects.filter(fecha__date=hoy)
    populares = DetalleVenta.objects.values('nombre_producto').annotate(unidades=Sum('cantidad')).order_by('-unidades')[:5]
    return render(request, 'inicio.html', {
        'seccion': 'inicio', 'productos_count': catalogo.count(),
        'unidades': catalogo.aggregate(total=Sum('stock'))['total'] or 0,
        'ingresos': ventas_hoy.aggregate(total=Sum('total'))['total'] or 0,
        'ventas_count': ventas_hoy.count(), 'alertas': catalogo.filter(stock__lte=F('stock_minimo')),
        'ultimas_ventas': Venta.objects.select_related('usuario')[:5], 'populares': populares, 'hoy': hoy,
    })


@login_required
def productos(request):
    consulta = request.GET.get('q', '').strip()
    qs = Producto.objects.all()
    if consulta:
        qs = qs.filter(Q(nombre__icontains=consulta) | Q(sku__icontains=consulta) | Q(categoria__icontains=consulta))
    return render(request, 'productos.html', {'seccion': 'productos', 'productos': qs, 'q': consulta})


@login_required
def producto_form(request, pk=None):
    producto = get_object_or_404(Producto, pk=pk) if pk else None
    form = ProductoForm(request.POST or None, instance=producto)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Producto guardado. Registra sus existencias desde Movimientos.')
        return redirect('productos')
    return render(request, 'form.html', {'seccion': 'productos', 'form': form,
                  'titulo': 'Editar producto' if pk else 'Nuevo producto',
                  'descripcion': 'El stock cambia mediante movimientos y ventas para conservar su trazabilidad.', 'volver': 'productos'})


@login_required
def movimientos(request):
    return render(request, 'movimientos.html', {'seccion': 'movimientos',
                  'movimientos': Movimiento.objects.select_related('producto', 'usuario', 'venta')[:200]})


@login_required
def movimiento_nuevo(request):
    form = MovimientoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        datos = form.cleaned_data
        try:
            registrar_movimiento(producto_id=datos['producto'].pk, tipo=datos['tipo'], cantidad=datos['cantidad'],
                                 motivo=datos['motivo'], usuario=request.user)
        except (ValidationError, Producto.DoesNotExist) as exc:
            form.add_error(None, exc if isinstance(exc, ValidationError) else 'Producto no disponible.')
        except OperationalError:
            form.add_error(None, 'Hay otra operación en curso. Vuelve a intentarlo.')
        else:
            messages.success(request, 'Movimiento registrado y stock actualizado.')
            return redirect('movimientos')
    return render(request, 'form.html', {'seccion': 'movimientos', 'form': form, 'titulo': 'Registrar movimiento',
                  'descripcion': 'Toda entrada o salida deja un registro con su motivo y responsable.', 'volver': 'movimientos'})


@login_required
def ventas(request):
    return render(request, 'ventas.html', {'seccion': 'ventas', 'ventas': Venta.objects.select_related('usuario')[:200]})


@login_required
def venta_nueva(request):
    form = VentaForm(request.POST or None)
    lineas = LineasVenta(request.POST or None, prefix='lineas')
    if request.method == 'POST' and form.is_valid() and lineas.is_valid():
        try:
            venta = registrar_venta(cliente=form.cleaned_data['cliente'], usuario=request.user,
                    lineas=[(f.cleaned_data['producto'].pk, f.cleaned_data['cantidad']) for f in lineas if f.cleaned_data])
        except ValidationError as exc:
            form.add_error(None, exc)
        except OperationalError:
            form.add_error(None, 'Hay otra operación en curso. Revisa las ventas antes de volver a registrar.')
        else:
            messages.success(request, f'{venta} registrada correctamente.')
            return redirect('venta_detalle', pk=venta.pk)
    precios = [{'id': p.pk, 'precio': str(p.precio), 'stock': p.stock} for p in Producto.objects.filter(activo=True)]
    return render(request, 'venta_nueva.html', {'seccion': 'ventas', 'form': form, 'lineas': lineas, 'precios': precios})


@login_required
def venta_detalle(request, pk):
    venta = get_object_or_404(Venta.objects.select_related('usuario').prefetch_related('detalles'), pk=pk)
    return render(request, 'venta_detalle.html', {'seccion': 'ventas', 'venta': venta})


def celda_segura(valor):
    # Evita interpretar nombres de clientes como fórmulas al abrir un CSV en Excel.
    valor = str(valor)
    return "'" + valor if valor.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else valor


@login_required
def ventas_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="reporte_ventas.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Venta', 'Fecha Perú', 'Cliente', 'Total PEN', 'Responsable'])
    for venta in Venta.objects.select_related('usuario').iterator():
        writer.writerow([str(venta), timezone.localtime(venta.fecha).isoformat(), celda_segura(venta.cliente),
                         str(venta.total), celda_segura(venta.usuario.get_username())])
    return response
