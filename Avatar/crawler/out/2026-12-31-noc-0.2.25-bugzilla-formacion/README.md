# FOX 0.2.25 · Bugzilla bajo demanda + lecturas transversales
Candidata sobre 0.2.24 de Camelot. Las dos webs comparten la misma API y SQLite en /srv mediante el montaje existente. **No cambia Nginx, la cola de fuentes, los derechos de publicación, las 140 etiquetas activas ni Git CC.**

## Uso
1. Abrir Referencias y tendencias en cualquiera de los dos dominios. Las referencias Bugzilla Red Hat ya detectadas por Fedora Bodhi aparecen en la ficha.
2. Pulsar **Solicitar ficha oficial Bugzilla**. El GET solo consulta la base; el POST explícito y deduplicado encola una referencia ya documentada. No permite URLs arbitrarias ni números no vinculados a una fuente pública.
3. El timer independiente consume una solicitud como máximo cada 11 min, secuencial por proveedor; 403/429/401 detienen ese canal. No se descargan tickets por barrido. El primer intento real debe cotejarse desde Camelot; el staging oficial no respondió en el entorno de preparación, por tanto no se acredita captura viva.
4. Al recibir un ticket público, muestra producto, componente, versión reportada, estado, resolución, prioridad/severidad declaradas y fechas/alias CVE. Los CVE enlazan los tickets por sus alias expresos, no por conjeturas. Versiones de metadatos diferentes se conservan de forma local, deduplicadas; no hay un tope de fichas acumuladas, solo de solicitudes pendientes. Un registro se muestra hasta 7 días desde cotejo; al caducar puede solicitar una nueva comprobación. Fallo de acceso deja de mostrar datos almacenados; si pasa a privado o se retira purga versiones y relaciones activas.
5. Taller RAG y consulta monomodel admiten la nueva colección **Bugzilla**; la exportación local cita el ticket y la política de reutilización. El archivo Git CC no incorpora caché ni los modelos reciben datos registrados. El contrato privado de Puck/Mariane anterior no se modifica; la integración del nuevo corpus en el juego exige una revisión de contrato independiente.
6. En los dossiers formativos hay enlaces transversales y referencias exactas cuando constan, preguntas ampliadas y lagunas explícitas; fichas Bugzilla relevantes como lecturas separadas, no alteran el Atlas ni su lógica.

## Derechos y almacenamiento
La [FAQ de Red Hat Bugzilla, Data Reuse Policy](https://bugzilla.redhat.com/page.cgi?id=faq.html) distingue datos accesibles públicamente, confidenciales y personales; recomienda cacheo, campos mínimos y llamadas en serie. [API oficial](https://bugzilla.redhat.com/docs/en/html/api/core/v1/bug.html). Solo Bug.get con campos estructurados mediante JSONRPC, sin autenticar, sin comentarios, summaries, adjuntos, identificadores de personas, búsquedas masivas ni credenciales. Se exige groups=[] explícito y respuesta coincidente; nada de licenciamiento CC de terceros automático.
La tabla de tickets/relaciones/versiones vive en reference-cache.sqlite, base privada existente en /var/lib/fox-ask-jeeves (montaje /srv). La caché no se exporta al publicador Git, ni los cuerpos originales se conservan. Las fichas proyectadas visibles son únicamente metadatos públicos y frescos. Si un editor solicita retirar un registro, el operador puede usar:
    sudo -u fox-crawler /opt/fox-ask-jeeves/0.2.0/.venv/bin/python -m fox_crawler.bugzilla_cache withdraw BUGZILLA-REDHAT-ID
Desde el directorio /opt/fox-ask-jeeves/0.2.0. Sustituir ID por identificador válido; los respaldos privados conservan su política de retención y deben tratarse conforme a solicitudes de retirada. Reanudar un proveedor pausado solo tras revisar su disponibilidad/autorización, mediante el subcomando resume. 

## Entrega académica
- [Revisión completa de 24 subramas](PROGRAMA-FORMATIVO.md): cuatro disciplinas, 144 itinerarios y 288 fichas Atlas conservadas; enlaces entre temas sin mezclarlos ni imponer desenlaces.
- [Propuesta taxonómica 1.4](PROPUESTAS-ETIQUETAS.md) · [JSON para revisión](propuestas-etiquetas-v1.4.json): tres prioridades con reglas de evidencia, no se activa la propuesta hasta revisar clasificación y reindexación.
- 163 pruebas locales (6 nuevas), con fixtures de JSONRPC, revocación, aislamiento presupuestos, enlaces, RAG y dossiers. Staging Bugzilla no accesible desde la máquina de pruebas; la primera consulta real se verifica en una ficha solicitada por el usuario.

## Instalación
Aplicar el script apply.sh solamente sobre 0.2.24 existente, copia y preflight SHA, rollback de código, no toca instantáneas/archivo/VM/configuración ni acelera fuentes. Reinicia API y consulta monomodel si está activa; elegir un momento sin una consulta de modelo en curso. Usa /srv para staging y backup. Conserva timer de índice anterior y añade uno independiente; pruebas de solo lectura en ambas webs; no solicita ticket automáticamente. 
