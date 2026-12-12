# Mi Moto 1.07

- Calendario: navegación de mes/año agrupada, conteo y botón Hoy en una fila independiente. Sin cambiar los festivos ni los pasos para consultarlos.
- Presupuesto: edición por alcance, vista previa del CSV y borradores conservados al cambiar de mes o restablecer otra categoría. No se agrega un desglose de bonos a Movimientos ni al CSV.
- Comisiones: se evita inferir de nuevo la comisión fija cuando otra fila de esa app/jornada contiene evidencia explícita del mismo cargo. No hay migración de importes ya guardados.
- Cobro: banco usado por última vez en este perfil/dispositivo, retiro confirmado, pantalla limpia para cobrar y lector bajo demanda. Los QR siguen locales.
- Cuadre, agenda, turnos, bono por app, filtros y gráfica más compactos.
- Fechas y hora de trabajo de Colombia. Reintento manual de sincronización si hay un guardado local pendiente y la red está de vuelta, sin saltarse el control de conflictos.
- Interfaz sin red después de una apertura con conexión y una preparación exitosa: la caché guarda solo recursos de interfaz verificados. No guarda respuestas de cuenta, movimientos, QR ni respaldos. Si Safari elimina la caché, no sustituye un respaldo ni garantiza un arranque.

## Segunda ronda de auditoría
- Calendario sin recuadros compitiendo, leyenda y detalle alineados, navegación al año anterior y selección reversible. Barra inferior opaca con cinco zonas iguales.
- Meta, seis tarjetas, ficha de Mi Moto, filtros, Reserva y Lista secreta organizados para pantalla estrecha.
- Se conserva la última selección de rango válida cuando hay una fecha invertida. Disponible muestra un desglose exacto separado de las cifras redondeadas.
- Alerta de Presupuesto con recuperación tras fallo local. Último mantenimiento por fecha y posibilidad de registrar servicios de cortesía sin cargos.
- Los borradores de Lista secreta no se descartan sin aviso. Reserva abre Gasolina o Mantenimiento según el botón elegido. Cuadre evita nombres visualmente duplicados nuevos y conserva los saldos anteriores.
