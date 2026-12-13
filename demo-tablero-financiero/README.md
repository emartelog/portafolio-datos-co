# Tablero de control financiero para propiedad horizontal (demo)

**Todos los datos de esta carpeta son ficticios.** Las 240 unidades, los proveedores y las cifras se generan por simulación con una semilla fija.

Demostración pública de un tablero que construí para el Consejo de Administración de una copropiedad. La versión real lee el auxiliar contable del conjunto; sus datos no se publican.

## Qué muestra

- **Resumen:** indicadores clave del corte y hallazgos generados por reglas.
- **Estados financieros:** situación financiera al corte frente a un mes de comparación, y resultados acumulados del año frente al año anterior.
- **Flujo de caja:** método directo, flujo neto mensual y saldo de efectivo, con conciliación contra el balance.
- **Liquidez:** razón corriente, prueba ácida, días de cartera frente a días de proveedores y meses de cobertura del efectivo.
- **Cartera:** edades de la deuda, recaudo frente a facturación y unidades con mayor saldo.
- **Ingresos:** facturación frente a recaudo, ingresos por concepto y comparación con el mismo período del año anterior.
- **Proveedores:** pagos por proveedor en los últimos 12 meses, concentración, cuentas por pagar, días de proveedores y marca de posibles pagos duplicados.
- **Presupuesto:** ejecución acumulada por rubro con semáforo (icono y texto).
- **Alertas:** pagos duplicados, gasto atípico, tendencias sostenidas del gasto (último trimestre más de 15 % por encima del mismo trimestre del año anterior, tres meses seguidos), deterioro de la liquidez, deterioro acelerado de la cartera (la de más de 90 días sube 3 puntos o más en tres meses y más rápido que en los tres anteriores), recaudo y sobreejecución presupuestal (agrupada en una sola alerta).

## Archivos

| Archivo | Qué hace |
|---|---|
| `generar_datos.py` | Simula 22 meses de operación con partida doble y cartera unidad por unidad; verifica con aserciones que el balance cuadre y que la cartera agregada sea igual a la suma por unidad. Escribe `datos.json`. |
| `plantilla.html` | Página (HTML, CSS y JavaScript sin librerías externas; gráficos en SVG). |
| `construir.py` | Inserta `datos.json` en la plantilla y produce `index.html`, un solo archivo autocontenido. |

```bash
python generar_datos.py && python construir.py
```

## Limitaciones de la simulación

- El presupuesto se reparte en doceavas; no modela la estacionalidad, por eso la energía aparece sobreejecutada en los meses de mayor consumo.
- Las alertas son reglas simples (por ejemplo, gasto mayor que la media más dos desviaciones estándar y más de 10 % por encima). Son señales para revisar, no conclusiones.
- Se inyectan a propósito una reparación mayor (mayo de 2026) y un pago duplicado (agosto de 2026) para que las alertas tengan algo que mostrar.
