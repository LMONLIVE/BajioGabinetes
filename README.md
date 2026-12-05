# Gabinetes Eléctricos del Bajío

Proyecto final de Análisis de Procesos de la Industria.
Equipo 6 - Universidad La Salle Bajío.

## Descripción

Backend desarrollado en Python que integra los tres parciales
del semestre mediante un sistema de inventario, producción,
pedidos y logística con persistencia en archivos CSV.

## Módulos

### P1 - Inventario

- Operaciones CRUD de materiales.
- Ingresos y retiros de existencias.
- Alertas de stock mínimo.
- Validación de disponibilidad de materia prima.

### P2 - Pedidos y logística

- CRUD de clientes, rutas y pedidos.
- Validación de referencias entre entidades.
- Máquina de estados del pedido.
- Asignación de rutas.
- Importación de pedidos por lote.

### P3 - Producción y calidad

- CRUD de órdenes de producción.
- Consulta de estaciones de ensamblaje.
- Cálculo de capacidad y cuello de botella.
- Cálculo de requerimientos de materia prima.
- Liberación de órdenes mediante la regla de todo o nada.
- Máquina de estados de producción.
- Identificación de estaciones que requieren inspección.

## Integración

Las órdenes de producción pueden vincularse a pedidos.
Al liberar una orden se descuenta la materia prima necesaria.
Los pedidos de gabinetes requieren una orden terminada
antes de pasar al estado en_transito.

## Requisitos

- Python 3.13.
- Biblioteca estándar de Python.

## Ejecución

Desde la carpeta raíz del proyecto:

    python main.py
    python demo_produccion.py
    python demo_validaciones.py
    python demo_integracion.py

Las demostraciones utilizan copias temporales de los CSV,
por lo que no modifican los datos originales.

## Resultados del caso PED-0101

- Producto: GAB-400.
- Cantidad: 20 gabinetes.
- Tiempo de ciclo: 12 minutos.
- Cuello de botella: EST-03.
- Capacidad: 5 gabinetes por hora.
- Tiempo estimado de producción: 278 minutos.
- Materia prima suficiente.
- Alerta de reposición: MP-003.
- Despacho anticipado rechazado correctamente.

## Limitaciones

- Registro individual de inspecciones pendiente.
- Inventario de producto terminado pendiente.
- Despacho y entrega final sin demostración de ejecución.
- Sin transacciones atómicas entre múltiples archivos CSV.
- Sin coordinación entre procesos concurrentes.
- Suite formal de pytest pendiente de integración.

## Código reutilizado

El módulo de pedidos y logística se recuperó del proyecto
Rutas del Bajío desarrollado durante el segundo parcial:

https://github.com/ricardorivasr123/rutas-del-bajio
