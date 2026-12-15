# Entrega 5 · Módulo de visualización (Power BI)

Informe de Power BI construido sobre la bodega propia del ETL
(`adventureworks_etl`) y, para las páginas complementarias, sobre la bodega
oficial migrada (`adventureworks_dw`, entrega 3). El detalle completo está en
[`../INFORME_ETL_VISUALIZACION.md`](../INFORME_ETL_VISUALIZACION.md), §5.

## Páginas del informe (`AdventureWorks.pbix`)

| Página | Contenido |
|---|---|
| Resumen | Filtros (año, trimestre, canal, país y ciudad de envío), KPI (ventas netas, pedidos, unidades, ticket promedio), tendencia mensual y ventas por país, categoría y canal |
| Productos y destinos | Subcategorías, principales ciudades, días promedio a despacho y detalle por categoría |
| Promociones | Descuento total y % de descuento por promoción, principales revendedores y comparación por canal |
| Inventario y servicio | Entradas/salidas y saldo de inventario (semiaditivo, al cierre de cada mes) y centro de llamadas |
| Finanzas y metas | Ingresos reales vs. presupuesto por organización y cumplimiento de cuotas por vendedor |
| Motivos, encuestas y moneda | Motivos de compra en Internet, encuestas, catálogo internacional y tasas de cambio |
| ETL y conciliación | Auditoría: cobertura de la migración y conciliación OLTP vs. ETL vs. bodega oficial por canal |

## Generar y verificar

```powershell
python entrega5/preparar_datos.py      # agregados analíticos desde PostgreSQL
python entrega5/crear_powerbi.py       # definición PBIP
python entrega5/conectar_informe.py --servidor localhost:5432 --base NOMBRE_BASE
python entrega5/verificar.py           # contraste SSMS <-> Power BI -> verificacion.json
```

El `.pbix` que acompaña esta entrega lleva los datos **importados**
(instantánea de la carga del ETL), por lo que abre sin conexión a los
servidores. Las consultas de control directas contra la OLTP están en
`control_ssms.sql`.
