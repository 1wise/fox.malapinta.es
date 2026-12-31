# FOX 0.2.26 · tres gestores de mantenimiento
Candidata desde FOX 0.2.25 estable. Fedora/Red Hat, Debian BTS y Alpine Aports comparten la misma caché SQLite privada en /srv, con espacio de nombres independiente, presupuesto por proveedor (una solicitud por 11 minutos), cola deduplicada y paralelismo entre gestores. Se conserva la tabla y el presupuesto Red Hat anteriores, sin perder fichas. No se modifican los permisos de Git CC ni el juego.

## Navegación y fuentes
- Fedora Bodhi → Red Hat Bugzilla: conserva el comportamiento anterior.
- Debian → [BTS](https://www.debian.org/Bugs/) y [API SOAP](https://wiki.debian.org/DebbugsSoapInterface), consulta `get_status` de un ticket, no el log. La [licencia general WWW](https://www.debian.org/license) no acredita expresamente la reutilización de la base BTS.
- Alpine → [aports en GitLab](https://gitlab.alpinelinux.org/alpine/aports/-/issues), [API de ticket individual](https://docs.gitlab.com/api/issues/#retrieve-a-project-issue). Se comprobó el proyecto público id=1 y una ficha pública por API anónima; no hay licencia específica de fichas confirmada. Se exige `confidential=false` y coincidencia de IID, proyecto y URL.

Los vínculos se incorporan únicamente cuando el NVD actualizado cita exactamente una URL de esos gestores; no se infieren relaciones CVE a partir de etiquetas, títulos o co-citaciones. No se reconsulta todo el histórico de NVD ni se rastrean tickets de forma masiva. Entrada en web `/noc-referencia.html`, nombres `BUGZILLA-REDHAT-N`, `DEBIAN-BUG-N`, `ALPINE-APORTS-N`. Un GET no activa red. Solo un POST explícito para referencia ya documentada puede encolar, y los errores 401/403/429 pausan únicamente el canal correspondiente. La edición Git de observatorio actual conserva su formato; el contenido de las fichas de gestores jamás se incluye automáticamente.

## Revisión local y derechos
Las fichas Debian y Alpine se cotejan y conservan localmente, sin cuerpo, títulos libres, comentarios, adjuntos ni identidad personal. Los resultados quedan en revisión editorial privada: la web ofrece referencia y estado de revisión, no sus campos; no se incorporan al RAG público mientras los derechos no estén confirmados. No se atribuye CC a estos datos. Fedora conserva el comportamiento y la política verificada de Red Hat.
El operador puede encolar de manera explícita un ID Debian/Alpine previamente identificado en el gestor oficial, incluso si aún no está citado en la instantánea, e inspeccionar el resultado factual privado:
```bash
cd /opt/fox-ask-jeeves/0.2.0
sudo -u fox-crawler .venv/bin/python -m fox_crawler.bugzilla_cache enqueue-local DEBIAN-BUG-N
sudo -u fox-crawler .venv/bin/python -m fox_crawler.bugzilla_cache inspect DEBIAN-BUG-N
```
Sustituir N por el número real del ticket oficial. `inspect` requiere una ficha vigente, no inicia consultas. `resume debian` o `resume alpine` solo después de revisar motivo de pausa; `withdraw <referencia>` retira metadatos y bloquea futuras solicitudes. Sin tope de fichas almacenadas, límite de seguridad de 1000 solicitudes pendientes por proveedor.

## Despliegue
`apply.sh` exige 0.2.25 con hashes exactos, usa /srv, ejecuta la suite completa, pausa brevemente solo los timers de consulta documental y gestores, espera procesos en curso, guarda copia, reinicia API/modelos si activos y verifica los dos vhosts. Sin peticiones externas de prueba, sin migración de bases destructiva ni reinicio Nginx. Restore en caso de fallo. Las pruebas SOAP Debian son con fixtures; la primera petición real se verifica desde Camelot por referencia seleccionada. 
