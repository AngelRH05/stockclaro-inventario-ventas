from django import forms
from django.forms import formset_factory
from .models import Movimiento, Producto


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['sku', 'nombre', 'categoria', 'precio', 'stock_minimo', 'activo']

    def clean_sku(self):
        return self.cleaned_data['sku'].strip().upper()


class MovimientoForm(forms.Form):
    producto = forms.ModelChoiceField(queryset=Producto.objects.filter(activo=True))
    tipo = forms.ChoiceField(choices=[(Movimiento.Tipo.ENTRADA, 'Entrada de mercadería'),
                                      (Movimiento.Tipo.SALIDA, 'Salida por ajuste o merma')])
    cantidad = forms.IntegerField(min_value=1)
    motivo = forms.CharField(max_length=200, widget=forms.TextInput(attrs={'placeholder': 'Ej. Reposición del proveedor'}))


class VentaForm(forms.Form):
    cliente = forms.CharField(max_length=120, required=False, widget=forms.TextInput(attrs={'placeholder': 'Consumidor final'}))


class LineaVentaForm(forms.Form):
    producto = forms.ModelChoiceField(queryset=Producto.objects.filter(activo=True))
    cantidad = forms.IntegerField(min_value=1)


LineasVenta = formset_factory(LineaVentaForm, extra=3, min_num=1, validate_min=True, max_num=30, validate_max=True)
