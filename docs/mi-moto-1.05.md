# Mi Moto 1.05: auditoría y QR

Base: 1.03 en producción, con el ícono QR de la 1.04 incorporado.
No se migran los movimientos ni los códigos de cobro existentes.

- Jornadas: no se registran fechas futuras ni se incluyen jornadas futuras antiguas en totales reales. El historial y el respaldo las conservan. Las bonificaciones sin jornada se distinguen de los datos incompletos.
- Guardado: Ajustes y ficha/odómetro conservan la edición al fallar el almacenamiento local. Se validan cotizaciones, ficha pegada, jornadas/bonos de respaldos y nombres equivalentes.
- Presupuesto: valor de mes y valor habitual son independientes. Se puede quitar el ajuste sin cambiar el habitual. El alcance de la fecha habitual es explícito y requiere confirmación cuando se modifica.
- Interfaz: gráfica con fechas y escala, nombres completos en Cuadre, próximos pagos y Agenda, calendario, tabla de Gastos, jerarquía tipográfica y bono adaptable.
- QR: el selector sigue debajo del código. Las imágenes nuevas se validan localmente antes de guardar. Detectar un QR no verifica la titularidad.

El archivo `public/jsqr-1.4.0.js` es la distribución de jsQR 1.4.0
(<https://www.npmjs.com/package/jsqr/v/1.4.0>), Apache-2.0. Licencia original:
`public/vendor/jsqr-LICENSE.txt`. El decodificador no hace peticiones de red.
