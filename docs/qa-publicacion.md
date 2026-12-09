# Puerta de calidad de Mi Moto

## Ejecutar en local

Requiere Node 24, Python 3.12 y WebKit de Playwright. En una máquina Linux nueva:

```sh
python -m pip install -r scripts/requirements-moto-qa.txt
python -m playwright install --with-deps webkit
bash scripts/qa-moto.sh
```

El comando ejecuta pruebas de Node, reproduce el build de Vercel (HTML portátil y CSS consolidado) en una copia temporal, prueba que el HTML abre sin pedir recursos externos y ejecuta WebKit sobre la copia con datos ficticios. Cubre cálculos, fechas, flujos de guardado y recuperación, pagos, reanudación y navegación móvil. Los flujos usados en la matriz cubren 320, 390 y 430 px y oscuro/claro. Un fallo termina con código distinto de 0 y conserva el diagnóstico en `.moto-qa-logs/`. Los archivos generados y los diagnósticos no van al repositorio.

## Antes de pasar una versión a mi-moto.vercel.app

1. Subir el código a una rama de vista previa, sin introducir respaldos, registros ni credenciales.
2. Verificar que el estado **Mi Moto QA / Pruebas de publicación** esté aprobado para el SHA exacto. Usar `bash scripts/check-moto-release.sh <SHA completo>`: falla si falta la ejecución del push o la última no terminó con éxito. Un resultado viejo, omitido o «compila en Vercel» no lo sustituye.
3. Abrir la vista previa protegida de ese SHA. Verificar que muestra el identificador correcto de versión; completar una prueba de navegación sin usar ni escribir registros reales.
4. Con autorización para publicar, mover únicamente el dominio previsto a la versión verificada, sin cambiar la protección de acceso. Comprobar la versión en el dominio y que una visita sin sesión exige autenticación.
5. Si algo falla después del cambio, volver a la asignación anterior documentada, manteniendo el mismo control de acceso.

### Activar el bloqueo

El workflow reporta un resultado y no contiene credenciales ni publica. Para que GitHub haga obligatorio el check, un administrador debe crear una regla de repositorio en **Settings → Rules → Rulesets** para las ramas de promoción protegidas, exigir un PR y agregar el check **Pruebas de publicación** después de que aparezca en una ejecución. No habilitar bypasses rutinarios. Un push a una rama que ya tenga dominio en Vercel puede desplegar automáticamente; no usar esas ramas como prueba.

El cambio manual de alias de Vercel **no queda bloqueado por GitHub**. Aplicar allí el requisito 2 como control explícito de promoción (o configurar un mecanismo de promoción separado, con permisos restringidos). Hasta que se configure la regla en GitHub, el workflow es verificable pero no bloquea merges por sí mismo. Para Safari real, repetir al menos un guardado y la reanudación desde el acceso directo del iPhone en una cuenta de prueba.
