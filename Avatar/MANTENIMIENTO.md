# Avatar · consulta de mantenimiento y canales oficiales · G1.15

Al consultar una pieza de mantenimiento Linux, añade la **comunicación con su comunidad**. Esto es investigación de fuentes públicas, no una petición de suscripción, envío de correo o acceso a comunidades privadas. Conserva las medidas y comprobaciones defensivas existentes; los canales no certifican la salud, el soporte ni la sucesión del proyecto.

## Consulta adicional

> Identifica el proyecto concreto (no lo deduzcas de un concepto genérico). Busca, en su web oficial o documentación de colaboradores, su boletín de desarrollo/anuncios, lista de correo técnica, foro de desarrolladores y, cuando exista, RSS o canal de avisos. Distingue la página de lectura de la URL de alta. Prioriza canales del proyecto y señala los de usuarios aparte. Abre la página oficial que enlaza el canal; solo registra una URL de alta si consta el mecanismo. Devuelve una fecha de cotejo, el enlace oficial que sustenta cada dato y una nota sobre alcance o requisitos. Si no existe una correspondencia exacta, no inventes un proyecto ni extrapoles de un nombre vecino. Si el proyecto está identificado pero no encuentras canales verificados, usa `sin_canal_verificado` y `canales: []`; para un canal confirmado sin alta localizada, usa `urlSuscripcion: null` y `metodoSuscripcion: "no_verificado"`.

Entrega un JSON **separado** con formato `fox-guild.mantenimiento-canales.v1`. Usa el [esquema](../src/esquemas/mantenimiento-canales.json) y el [directorio inicial](../src/datos/canales-mantenimiento.json) como ejemplos. No metas estos campos en los lotes `fox-guild.avatar.v1` (el canal de casos sigue intacto).

- Conserva los códigos Top144/Top20 y sus títulos; el directorio se cruza por `coincidenciasExactas` (títulos completos, no subcadenas). Una ficha de varios proyectos puede enlazar varios proyectos distintos. Un concepto genérico sin proyecto identificado queda sin correspondencia.
- `urlCanal`: acceso público al foro, lista, boletín o directorio oficial donde se lee o localiza el canal. `urlSuscripcion`: formulario/directorio de altas o página oficial que explica la suscripción por correo; puede ser nulo. Si usa instrucciones por correo, no inventes un formulario: usa el método `instrucciones_correo`.
- `urlFuente` debe documentar el canal y su mecanismo; `verificadoEl` significa cotejo documental, no alta completada. Las URL HTTPS deben ser públicas y no contener tokens, credenciales ni parámetros personalizados.
- No envíes formularios, no te suscribas, no abras cuentas, no escribas a mantenedores ni copies datos de miembros. La persona puede seguir el enlace y decidir. En los foros lee las normas antes de participar. Un enlace no equivale a licencia para copiar o adaptar el contenido. Los casos formativos mantienen su revisión independiente de CC BY 4.0.
- Revisar enlaces en las próximas consultas; si un enlace dejó de estar documentado, no lo sustituyas por una URL imaginada.

Las propuestas de actualización del directorio deben ser cotejadas por el operador antes de publicarse. No modifican las 144 entradas originales, sus estadísticas ni el canal de recepción de casos.
