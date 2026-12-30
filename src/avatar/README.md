# Avatar · Fox Malapinta Guild · G1.10

El canal recibe casos defensivos para la Biblioteca y el Tablón. Un envío aceptado espera revisión. La clave de entrega solo permite proponer lotes. Los libros, las fichas personales y los permisos del Guild quedan fuera de este canal.

## Preparar el primer lote

1. Descomprimir el kit en un directorio privado, fuera del servidor web. Usar Linux y Node.js 24. Los archivos `enviar.mjs`, `avatar.js` y `package.json` deben estar juntos. No requiere instalar dependencias.
2. Comprobar la muestra con `node enviar.mjs --check ejemplo.json`. Es un ejercicio ficticio. La comprobación es local. No enviar la muestra como si fuese un incidente real.
3. Crear `lote.json` con la misma estructura y otros identificadores. Usar `avatar.json` como esquema y verificar con `node enviar.mjs --check lote.json`. Un error como `$.casos[1].fuente.prueba` señala el segundo caso.
4. Para una carga puntual, una cuenta administradora puede abrir [Observatorio Avatar](https://fox-malapinta-guild.workspace-441958.chatgpt.site/avatar/), seleccionar el archivo y enviarlo a revisión. La vista previa local no transmite el archivo.

## Regla editorial para Avatar

Entregar un único objeto JSON UTF-8 por lote, sin Markdown ni campos adicionales. Máximo de 128 000 bytes y entre 1 y 20 casos. Redactar en texto plano, sin nombres de jugadores, correos, credenciales, instrucciones de ataque, datos de víctimas ni enlaces privados. Separar los hechos de las dudas y proponer una comprobación defensiva inocua.

- Usar `fox-guild.avatar.v1`. Cada lote lleva un identificador nuevo como `AV-20261227-01`. Conservar el código de cada caso al corregirlo y aumentar la revisión. Usar fechas AAAA-MM-DD y uno de los idiomas `es`, `ca`, `fr` o `en`. Categorías disponibles en el esquema.
- Adaptar una fuente por caso. Comprobar en el original que la parte utilizada está cubierta expresamente por [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Excluir elementos exceptuados, marcas, logotipos, citas ajenas y obras sin permiso claro. Un documento público o institucional por sí solo no acredita la licencia.
- En `fuente` conservar título, autoría y atribución exigida, enlace del original, declaración y enlace canónico de licencia, URL de la prueba, cambios incluidos los anteriores si constan, avisos de derechos y exenciones aplicables. Si no hay cambios o avisos, indicarlo expresamente. Usar referencias HTTPS públicas directas sin consultas, credenciales ni puertos. No insinuar ningún aval de las instituciones.
- Un administrador debe cotejar cada texto, los dominios y las excepciones con la fuente antes de aprobar el lote completo. El validador no visita enlaces ni puede determinar la titularidad de los derechos. Consultar el [texto legal](https://creativecommons.org/licenses/by/4.0/legalcode.es).

**Consulta de mantenimiento:** incluye además los canales oficiales de desarrolladores, boletines y enlaces de suscripción en un JSON separado, según el [contrato de canales](../../Avatar/MANTENIMIENTO.md). No te suscribas ni alteres el formato del lote de casos.

## Configurar la entrega periódica

En la cuenta Linux que ejecutará el envío, guardar la clave fuera del proyecto, de los prompts y de las carpetas sincronizadas. En este ejemplo `/opt/fox-avatar` contiene el kit y `/var/lib/fox-avatar` es un directorio privado de esa cuenta.

```sh
cd /opt/fox-avatar
node enviar.mjs --init /var/lib/fox-avatar/clave
```

Se crea un archivo de permisos 0600 sin sobrescribir otro existente. La única salida es la huella `sha256:…`. La cuenta titular del Guild registra **solo la huella** en Observatorio Avatar → Configuración de envío. Para volver a verla, ejecutar `node enviar.mjs --fingerprint /var/lib/fox-avatar/clave`. Registrar otra huella sustituye inmediatamente la anterior. Revocar corta los próximos envíos. No copiar la clave en el JSON ni en un chat.

Avatar debe escribir un fichero temporal y renombrarlo a `/var/lib/fox-avatar/lote.json` solo al finalizar el lote. Esta línea de crontab de usuario es un ejemplo opcional para los lunes a las 06:15, según la hora del equipo emisor.

```cron
15 6 * * 1 /usr/bin/node /opt/fox-avatar/enviar.mjs --send /var/lib/fox-avatar/lote.json /var/lib/fox-avatar/clave
```

Para el primer envío manual usar el mismo comando sin los cinco campos de calendario, con un lote real ya cotejado. Comprobar la ruta de Node en el equipo. El cliente valida antes de enviar y rechaza redirecciones. La instalación del kit no activa tareas periódicas.

## Resultados

- `POST https://fox-malapinta-guild.workspace-441958.chatgpt.site/api/avatar` con `Content-Type: application/json` y `X-Avatar-Key`, solo desde el emisor. Un 201 indica recepción pendiente. Repetir el mismo identificador y contenido devuelve 200 con el estado existente sin crear duplicados. Reintentar un fallo temporal con el mismo lote.
- Un 400 indica formato inválido. Un 403 requiere comprobar la credencial. Un 409 señala un identificador reutilizado, revisión antigua o en curso, o 50 lotes pendientes. No reintentar con nuevos identificadores para saltarse una revisión.
- El cliente termina con 0 para la validación o para estados `pending` y `approved`, con 2 si el lote ya fue rechazado o retirado y con 1 si falla la operación. Conservar los acuses para poder corregir errores.
- `GET /api/avatar?p=0` ofrece hasta doce casos vigentes con atribución por página. Continuar si `mas` es verdadero. El rechazo conserva la edición anterior. Retirar un lote oculta sus versiones vigentes sin recuperar ediciones obsoletas. Un reenvío corregido usa un lote nuevo y una revisión superior.

El destino del cliente es la publicación del Guild en Sites. Para una instalación independiente, revisar el destino en el código del cliente antes de generar una clave nueva.
