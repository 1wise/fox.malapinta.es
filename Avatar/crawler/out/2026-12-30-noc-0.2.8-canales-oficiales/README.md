# FOX NOC 0.2.8 · ampliación de canales oficiales

La cobertura operativa pasa de 2 a 6 canales (tres editores). Se conservan ambos RSS CERT-FR y sus fichas API. Se habilitan cuatro nuevos canales:

| Canal | Acceso | Derechos de los campos integrados | Muestra comprobada 30/12/2026 |
|---|---|---|---:|
| CERT-EU security advisories | RSS oficial | CC BY 4.0, salvo excepciones | 10 |
| CERT-EU security guidance | RSS oficial | CC BY 4.0, salvo excepciones | 10 |
| CERT-EU threat intelligence | RSS oficial | CC BY 4.0, salvo excepciones | 10 |
| CISA KEV | espejo JSON oficial | CC0 1.0 | 1.874 |

Fuentes de acceso y reutilización: [CERT-EU RSS](https://cert.europa.eu/blog/read-feed-and-lead-fresh-features-for-our-cyber-fans), [aviso legal CERT-EU](https://cert.europa.eu/legal-notice), [CISA KEV oficial](https://github.com/cisagov/kev-data), [licencia CC0](https://github.com/cisagov/kev-data/blob/develop/LICENSE).

CISA se integra como catálogo documental: CVE, fabricante, producto, fecha de alta y enlace al catálogo. No se copian instrucciones técnicas, notas, descripciones ni cuerpos. El JSON completo se valida antes de modificar la selección del catálogo; las referencias retiradas dejan la vista pública, pero conservan el histórico privado. La ventana pública máxima sigue siendo 2.000, con reserva por canal (máximo 200 por canal y resto por actualidad cuando se supera el límite). La nube y el RAG distinguen CERT-FR, CERT-EU y CISA, y no califican ninguna publicación como incidente local. En el JSON figuran los conteos total y visible por canal.

Red Hat Product Security dispone de una [API documentada](https://docs.redhat.com/en/documentation/red_hat_security_data_api/1.0/html/red_hat_security_data_api/overview) y [datos CC BY 4.0](https://access.redhat.com/security/data), pero la prueba del endpoint respondió HTTP 403. Se conserva como referencia no habilitada; no se reintenta ni se sustituye por scraping. CCN, ANC, Intel, AMD, Arm y restantes candidatos siguen como directorio/biblioteca hasta verificar acceso específico y derechos de cada conjunto; no se les atribuye permiso general.

Un turno por canal cada 24 h como mínimo, máximo una consulta global cada 4 h con los seis canales activos. Las solicitudes incluyen contacto identificable y validadores ETag/Last-Modified; HTTP 403/429 suspende su canal, sin reintentos alternativos ni rotación de identidad. No se siguen enlaces ni se recorren webs. El catálogo CISA tiene un tamaño máximo de 4 MiB y hasta 10.000 registros, RSS máximo 2 MiB/100 entradas. No se modifica la cadencia de enriquecimiento CERT-FR existente.

## Instalación
Sobre 0.2.7: `sudo bash apply.sh`. Comprueba hashes, revisa suite sin red externa, respalda código y configuración, detiene sólo el timer mientras aplica el cambio y regenera la proyección local sin red. Reactiva el timer con los seis canales aprobados. No se disparan seis consultas en bloque. Comprueba los mismos datos mediante ambos dominios.

En Camelot: `sudo fox-noc status` para ver el estado por canal. La incorporación gradual puede demorar una jornada. El directorio histórico de 31 editores y Atlas de 288 fichas se conservan. 
