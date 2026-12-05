const datos = document.getElementById('datos-productos');
if (datos) {
  const productos = new Map(JSON.parse(datos.textContent).map(p => [String(p.id), p]));
  const lineas = document.getElementById('lineas');
  const moneda = new Intl.NumberFormat('es-PE', {style: 'currency', currency: 'PEN'});
  function actualizar() {
    let totalCentimos = 0;
    lineas.querySelectorAll('.sale-line').forEach(linea => {
      const producto = productos.get(linea.querySelector('select').value);
      const cantidad = Number(linea.querySelector('input[type=number]').value || 0);
      const info = linea.querySelector('.line-info');
      if (producto) {
        info.textContent = `S/ ${producto.precio} · Stock: ${producto.stock}`;
        if (cantidad > 0) totalCentimos += Math.round(Number(producto.precio) * 100) * cantidad;
      } else info.textContent = '';
    });
    document.getElementById('total-venta').textContent = moneda.format(totalCentimos / 100);
  }
  lineas.addEventListener('input', actualizar);
  lineas.addEventListener('change', actualizar);
  document.getElementById('agregar-linea').addEventListener('click', () => {
    const total = document.getElementById('id_lineas-TOTAL_FORMS');
    const index = Number(total.value);
    if (index >= 30) return;
    const contenido = document.getElementById('linea-vacia').innerHTML.replaceAll('__prefix__', String(index));
    lineas.insertAdjacentHTML('beforeend', contenido);
    total.value = index + 1;
  });
  document.getElementById('venta-form').addEventListener('submit', () => {
    const boton = document.getElementById('confirmar-venta');
    boton.disabled = true;
    boton.textContent = 'Guardando…';
  });
  actualizar();
}
