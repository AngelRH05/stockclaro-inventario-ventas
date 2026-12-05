# StockClaro · Inventario y ventas

Proyecto personal de aprendizaje de **Ángel Gabriel Reyes Huayta**, estudiante de Ingeniería de Sistemas. La implementación inicial se preparó con asistencia de Codex. Está en desarrollo y se estudia y amplía por etapas.

## Qué hace esta primera versión

- Inicio de sesión para personal de la tienda.
- Catálogo con código SKU único, categoría, precio, stock mínimo y desactivación de productos.
- Entradas de mercadería y salidas por ajuste con motivo y responsable.
- Ventas de varios productos que descuentan existencias y registran movimientos.
- Control de stock insuficiente, cantidades positivas y precios calculados en el servidor.
- Totales con `Decimal`, conservación del precio histórico y transacciones: una venta se registra completa o se revierte.
- Resumen de ventas del día, productos más vendidos y alertas de reposición.
- Exportación de ventas en CSV con protección frente a fórmulas en campos de texto.

## Tecnologías y estado

Python 3.14 y Django 6.0. La demostración local usa **SQLite**. Existe configuración para **MySQL** con `mysqlclient`; la conexión y las pruebas sobre MySQL quedan pendientes. No afirmar que esa integración ya fue validada.

## Abrir en tu laptop

Desde PowerShell, en esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py datos_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8011
```

Abre http://127.0.0.1:8011/ e ingresa con el usuario `demo` y la contraseña aleatoria que imprime `datos_demo`. Guárdala localmente. Este comando solo funciona sobre un catálogo vacío: no reemplaza datos existentes ni contraseñas. Si ya se ejecutó, no lo repitas.

Para volver a abrirlo después: ejecuta `iniciar.ps1` desde PowerShell o usa el último comando. No necesitas reinstalar ni cargar datos nuevamente.

Para crear tu propia cuenta, sin compartir su contraseña:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

En PyCharm abre esta carpeta y selecciona `.venv/Scripts/python.exe` como intérprete. No contiene tu otro proyecto de citas médicas.

## Probar el flujo principal

1. Consulta los productos de demostración.
2. En **Movimientos**, registra una entrada de 5 unidades de un producto.
3. En **Ventas**, vende 2 unidades del mismo producto.
4. Comprueba que el stock neto aumentó en 3 y que aparece la venta en los movimientos.
5. Intenta vender más unidades de las disponibles: debe mostrar un error sin registrar parcialmente la venta.

Los clientes y las ventas de demostración son ficticios. Las cifras de inicio corresponden a la fecha de carga; al día siguiente el indicador de ventas de hoy vuelve a cero si no hay nuevas operaciones.

## Conectar MySQL (pendiente)

Necesitas un servidor MySQL activo y una base vacía llamada `stockclaro`, con un usuario exclusivo para esta aplicación y permisos sobre esa base. No reutilices la base de otro proyecto. Usa tablas InnoDB para transacciones y bloqueos. Configura los datos en tu entorno local; no subas contraseñas al repositorio.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mysql.txt
$env:DB_ENGINE = 'mysql'
$env:DB_NAME = 'stockclaro'
$env:DB_USER = 'stockclaro_app'
$env:DB_PASSWORD = Read-Host 'Contraseña local de MySQL' -MaskInput
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py datos_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8011
```

La configuración de referencia está en `.env.example`; Django **no lo lee automáticamente**. El cambio de motor usa otra base y no copia los datos de SQLite. Conviene preparar MySQL juntos en la siguiente etapa.

## Cómo está organizado

| Archivo | Responsabilidad |
| --- | --- |
| `tienda/models.py` | Productos, ventas, detalles y movimientos; relaciones y restricciones. |
| `tienda/services.py` | Reglas de stock y ventas con operaciones atómicas. |
| `tienda/forms.py` | Validación de la información de los formularios. |
| `tienda/views.py` | Recibe solicitudes y prepara las respuestas. |
| `templates/` | Pantallas HTML de la aplicación. |
| `static/` | Estilos y cálculo visual del total. El servidor recalcula siempre. |

## Verificación

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Las pruebas verifican totales decimales, precio histórico, reversión completa de una venta sin stock, líneas repetidas, cantidades inválidas, productos inactivos, autenticación, formularios y exportación. El descuento usa actualización condicional para impedir stock negativo y bloqueo de filas cuando el motor lo admite. No hay prueba de carga ni de concurrencia real en MySQL todavía.

## Alcance y siguientes etapas

Es una aplicación local de aprendizaje. Los usuarios autenticados tienen el mismo acceso operativo. No incluye comprobantes SUNAT, cobros reales, devoluciones, anulación de ventas, costos o cálculo de ganancias, proveedores ni roles diferenciados. Los importes de venta son registros internos: no se calcula IGV por separado ni se emiten facturas.

Las ventas guardadas no se editan ni eliminan desde la aplicación; los productos se desactivan conservando su historial. El panel de administración expone estos registros solo para consulta. La lista muestra los 200 registros recientes; el CSV incluye todas las ventas. La interfaz evita pulsar dos veces al enviar, pero aún falta idempotencia del lado del servidor para reintentos de red.

Siguientes etapas sugeridas: revisar y explicar el código, configurar y probar MySQL, añadir proveedores y compras, roles de administrador/vendedor, idempotencia y reportes por fecha. El repositorio permite revisar y ejecutar la demostración local. Antes de desplegar hay que completar la configuración de producción, pruebas de concurrencia y gestión de permisos.

La tipografía usa Google Fonts con fuentes del sistema como alternativa: funciona sin descargarla. El servidor de desarrollo se limita a `127.0.0.1`, accesible desde esta laptop. No publiques la base de datos, `.local-secret`, contraseñas o el entorno virtual.

