# Fox Ask-Jeeves · Crawler/Assembler documental mundial
**Encargo preliminar para Avatar · v0.1 · 2026-12-28**

## Propósito
Crear el futuro `fox.ask-jeeves.pro` como herramienta editorial multilingüe de Fox Malapinta IT Breach Intelligence Guild / OpenMinds. Su función es descubrir documentación pública de prevención, mantenimiento de software y avisos defensivos; no buscar objetivos, auditar sistemas ajenos, descargar exploits, recopilar datos personales ni ejecutar acciones sobre infraestructuras. No representa a ningún CERT/CSIRT. No se presupone permiso de acceso, adaptación o redistribución.

El Guild mantiene su catálogo formativo y AlaWise su Core editorial; el crawler aporta propuestas verificables que ambos podrán consumir tras revisión. No modificar ni regenerar el Atlas 144+144 fijado a `81df00ca87cc54decaca58a013abca5211271adc`, los generadores de Camelot ni partidas selladas. Una nueva edición se publicará de forma independiente.

## Reparto
- **Avatar (ahora):** directorio mundial de fuentes primarias, identificación de canales de publicación oficiales y alcance de derechos, adaptadores de ingesta y pruebas con datos sintéticos. Proponer fuentes equivalentes no anglófonas y canales de mantenimiento.
- **María:** contrato de intercambio, integridad, revisión editorial y tratamiento de permisos, interfaz privada de revisión; integración posterior al Guild/Core.
- **Ei:** recomendaciones técnicas, arquitectura, revisión de interoperabilidad. No desplegar sin validación conjunta.
- **Henri:** responsable de decidir las fuentes habilitadas y de solicitar permisos cuando proceda.

## 1. Cobertura mundial
No limitar a OCDE, UE, Norteamérica ni al inglés. Construir el directorio incremental utilizando [lista mundial CIRT de la UIT](https://www.itu.int/en/ITU-D/Cybersecurity/Pages/CIRTs/List-of-National-CIRTs.aspx) y [equipos FIRST](https://www.first.org/members/teams/) / [documentación del directorio automatizado FIRST](https://www.first.org/global/irt-database) **como referencias de descubrimiento, no como licencia global ni permiso para recorrer enlaces**. No recopilar contactos de personas o números de emergencia. Identificar entidades (oficiales y no gubernamentales) con dominio institucional y URL primaria confirmada, sin inferir afiliación ni aval.

Cobertura por región: África; Américas (Norte, Centro, Caribe y Sur por separado); región árabe; Asia-Pacífico; Asia Central/CIS; Europa. Registrar territorios/países, idiomas de publicación, tipo de organización (CERT/CSIRT nacional, regional, sectorial, organismo público, fundación/proyecto libre, fabricante) y lagunas. Listar incluso fuentes aún no habilitadas. Una fuente puede pertenecer a varios idiomas/territorios. Nunca clasificar un país por "peligrosidad" ni interpretar falta de fuente como falta de actividad. No copiar un directorio completo sin verificar sus condiciones.

La primera ampliación debe localizar, por región, canales de acceso abierto de los que se pueda verificar revisión y licencia. Priorizar RSS, Atom y APIs de datos públicos documentadas; no usar scraping generalista como mecanismo por defecto. Además de alertas, buscar boletines de mantenimiento, ciclos de soporte y notas de versión de proyectos libres. Red Hat no equivale a Fedora; una versión upstream no determina automáticamente el soporte de distribución.

## 2. Registro de fuentes y derechos
Formato XML UTF-8 de partida: [fuentes-v0.1.xml](fuentes-v0.1.xml). Semillas de todo el mundo, no catálogo exhaustivo. Campos futuros: ID estable, denominación oficial, país/región/cobertura, idiomas BCP47, recurso y canal exacto, evidencia oficial de acceso automatizado, derechos por operación y ámbito, licencia/versión/fecha de consulta, exclusiones, revisión humana y fecha de caducidad. Los enlaces para consulta no habilitan red.

Dos decisiones **independientes** por fuente y documento:
- **Acceso automatizado:** pendiente, permitido de forma documentada, autorizado específicamente, suspendido/revocado. Frecuencia, alcance, método y condiciones exactas. RSS publicado para lectura automática es evidencia de ese uso, no autorización para rastrear el portal completo.
- **Uso del contenido:** enlace/metadatos, reproducción, indexación RAG privada, traducción/adaptación, redistribución offline, federación. Cada operación tiene alcance y prueba propia. Términos ambiguos, materiales de terceros, datos personales, reservas ND/NC y falta de evidencia se remiten al editor. No traducir ni adaptar ND; no extender una licencia a todo un dominio. TLP u otras restricciones se revisan separadamente.

Toda fuente se entrega inicialmente deshabilitada para producción. CCN-CERT, ANC-AD y otros titulares pendientes: no realizar solicitudes automatizadas hasta autorización documentada. A los organismos se les solicitará acceso automatizado y derechos por separado, con identificación y contacto del servicio, método, límites, usos y retirada. No afirmar concesión por silencio.

Piloto:
- [CERT-FR RSS](https://cert.cyber.gouv.fr/flux-rss/) + [aviso legal](https://cert.cyber.gouv.fr/mentions-legales/): RSS expresamente documentado y Licence Ouverte 2.0 salvo excepciones. Probar adaptador con fixture, luego lectura de feed acotada cuando se apruebe la activación; revisar cada documento.
- [Red Hat Security Data API](https://docs.redhat.com/en/documentation/red_hat_security_data_api/1.0/html/red_hat_security_data_api/overview) + [nota legal](https://docs.redhat.com/en/documentation/red_hat_security_data_api/1.0/html/red_hat_security_data_api/legal-notice): CC BY 4.0 para datos de esa API, no todo el portal.
- [CERT.br Cartilha](https://cartilha.cert.br/cc/): los fascículos CC BY-NC-ND 4.0 ilustran por qué conocer una licencia no implica poder adaptar.
- Fuente pendiente de permiso: fixture de CCN-CERT, demostrar que se bloquea antes de red. No descargar ningún documento por ese mecanismo durante el piloto.

## 3. Arquitectura (Python + XML; no TypeScript obligatorio)
Aprovechar el enfoque de aux.ask-jeeves.pro sin compartir credenciales, colecciones ni dependencias de ejecución. Código Python modular, XML como registro y formato documental canónico, JSON/JSONL como contrato de intercambio; SQLite opcional y regenerable para búsqueda/cola, nunca fuente única. Mantener Unicode y lengua original exactos; normalización solamente en índice auxiliar. No traducciones automáticas de material sin permiso; interfaz futura ES/CA/FR/EN ampliable, independientemente del idioma del documento.

Flujo: Directorio → permiso → adaptador de feed/API → normalización → deduplicación/versionado → propuesta de ficha → revisión humana → exportación autorizada. Separar observación documental, interpretación y caso ficticio. Correcciones/retiradas versionadas; metadatos sin confirmar = null, no inventar fechas, títulos, nombres, vulnerabilidades o productos. Las categorías del Guild son Datos, Sistemas, Monitorización y Análisis de riesgos; disciplina no equivale a perfil personal.

El proceso no ejecuta comandos, scripts o instrucciones recibidas de fuentes. El motor nunca recupera enlaces descubiertos automáticamente: sólo canales HTTPS exactos habilitados por el operador, límites por origen, sin conexiones a redes privadas ni acceso autenticado. No saltar restricciones, no resolver CAPTCHA, no rastrear usuarios, ni recolectar PoC, indicadores operativos o expedientes reales. Respetar las condiciones del canal, límites, respuestas 429/403 y parada manual. Identificación institucional propuesta: FoxMalapinta-Documental/0.1 + URL de contacto realmente operativa. Sin API externas ni modelos en la ingesta inicial.

## 4. Contrato provisional de entrega
Cada propuesta: JSONL UTF-8, ID estable, versión, fuente ID, URL canónica y editor; idioma original (o und si desconocido), fechas publicada/actualizada/consultada UTC (null si no consta), título original si permitido, licencia y evidencia, autorización de cada uso, hash SHA-256 de los campos normalizados de la ficha (hash del documento original sólo si se autorizó su obtención), tipo recurso, disciplina propuesta o null, estado documental, estado de revisión, cambios y referencias. Contenido textual opcional sólo cuando se permita; no guardar el cuerpo completo si sólo se autorizaron metadatos. Mantener las citas originales separadas de resúmenes y traducciones. En primera versión toda propuesta queda `pending_review`. Ni una salida de Avatar ni un manifiesto válido conceden derechos. 

Entrega: `manifest.json` con esquema, versión del catálogo y registro, fecha de generación, entradas por fuente e idioma, tamaño y SHA-256 de cada fichero; `propuestas.jsonl`; `fuentes.xml`; `informe.md` de fuentes omitidas/motivo y métricas de cobertura. Sin datos personales, contraseñas, topologías privadas o claves. Alcance de derechos vigente se vuelve a verificar al exportar; retirada bloquea nuevas distribuciones y genera evento registrado. No importar directamente al Top144 o a AlaWise.

## 5. Entrega de Avatar v0.1
Trabajar sólo en `Avatar/crawler/in/` de esta rama, bajo carpeta fechada. Entregar:
1. `fuentes-propuestas.xml`: ampliación inicial del directorio mundial. Para cada región, fuentes verificables con idioma original, condiciones y evidencia; no rellenar huecos con suposiciones. Incluir informe de cobertura y lagunas; expansión iterativa, no cuota artificial de alertas.
2. `README.md`: propuesta de arquitectura y adaptadores; dependencias mínimas, sin credenciales.
3. `schema-propuesta.json`, `fixtures/` sintéticos, `tests/`: contrato y ejemplos de fuente abierta, enlace/consulta, permiso pendiente, corrección, retirada, multilingüe (incluyendo Unicode no latino).
4. Primer módulo Python de normalización y manifiesto reproducible, **sin activar tráfico de red** hasta revisión de permisos y piloto. Documentar comando de prueba sin API.
5. Criterios de aceptación: misma entrada → mismos bytes salvo fecha explícita; URL/id duplicados, derechos ausentes, cambios de licencia, origen no autorizado, campos no válidos y retirada se rechazan o quedan en cuarentena; ninguna publicación automática; ningún catálogo previo modificado.

María revisará una entrega coherente, no docenas de microentregas. No pedir a Avatar que contacte organismos ni que ejecute rastreos reales durante esta fase. El servicio se implementará y desplegará después de aprobar el contrato y los permisos correspondientes. La presente rama constituye un preliminar de trabajo, no una declaración institucional ni un servicio operativo.
