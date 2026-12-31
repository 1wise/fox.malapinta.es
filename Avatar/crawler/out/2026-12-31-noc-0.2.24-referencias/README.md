# FOX NOC 0.2.24 · Crawler híbrido / referencias y tendencias
31 diciembre 2026. Índice relacional derivado de las fichas públicas existentes, sin cambiar el histórico, sus hashes o el corpus del Atlas.

- Ambos dominios: `/noc-referencia.html` y `/noc-referencia.json`. En fichas NVD, CWE y CVSS enlazan a su nodo; CVE y Bugzilla de Fedora enlazan a registros relacionados. Los tickets son nombres acotados al proveedor, no se buscan números aleatorios. Un enlace a una fuente original no certifica que su contenido completo sea público.
- Series por fecha de publicación (mes, fuente, corpus), no fechas de explotación. No contar referencias como incidentes únicos, no sumar corpus, no comparar CVSS 2/3/4 directamente: la evaluación recoge emisor y rol donde constan; la proyección histórica anterior no conserva emisor, rol ni vector. Para el vector, consultar el registro del editor y metodología de FIRST. No se inventa ni recalcula gravedad.
- SQLite derivada independiente `reference-index.sqlite` en el volumen /srv a través del montaje existente. Índice incremental por huella de partición, hasta 10.000 filas por minuto, sin red. Si cambia una partición, se invalida su versión anterior antes de mostrar nueva cobertura. Se excluye Debian histórico privado. Cifras parciales explícitas hasta completar.
- En un CWE ya observado, el formulario **Solicitar cotejo oficial CWE** añade una única solicitud a la caché local. La mera navegación GET no dispara actividad remota. MITRE recomienda caché y documenta API sin registro. Se consulta un identificador ya observado por intervalo de 11 min como máximo, sin URL configurable ni duplicados; 403/429 pausa, errores transitorios se limitan, 404 se recuerda. Se almacena exclusivamente ID, título descriptivo, abstracción y estado; sin ejemplos, XML/JSON original, comentarios, datos privados o payloads. MITRE conserva condiciones propias; la caché no se publica a Git CC. Bugzilla de Red Hat y otros canales permanecen enlaces de referencia, sin cosechar contenido registrado. No se autoriza por ello un canal nuevo.
- El Git factual de próximas ediciones conserva también los identificadores Bugzilla de Fedora y fuente declarada de cada puntuación NVD. La edición CC sigue restringida por la lista y los derechos ya confirmados. No sustituye el informe público ni suma corpus.
- Se mantiene sin cambios el publicador CC independiente de 0.2.23 (modo de usuario existente). La instalación no lo ejecuta, ni forza el crawler, ni altera fuentes o derechos.

Fuentes documentales:
- [MITRE CWE REST API](https://github.com/CWE-CAPEC/REST-API-wg/blob/main/Quick%20Start.md), [condiciones](https://cwe.mitre.org/about/termsofuse.html).
- [FIRST CVSS](https://www.first.org/cvss/v4.0/specification-document), [FAQ y diferencias entre versiones](https://www.first.org/cvss/v4.0/faq).
- [Fedora Bodhi](https://fedoraproject.org/wiki/Bodhi), [Bugzilla Fedora](https://fedoraproject.org/wiki/Bugzilla).
- [NVD API](https://nvd.nist.gov/developers/vulnerabilities).

Para operar: consultando el journal `fox-reference-cache.service` se conoce el estado del cotejo. No reanudar una pausa sin verificar condiciones del proveedor. El índice histórico se amplía solo.
