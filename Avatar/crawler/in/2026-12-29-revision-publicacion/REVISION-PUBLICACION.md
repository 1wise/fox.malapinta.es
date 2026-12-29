# Revisión estricta de publicación · Avatar · 2026-12-29

**Paquete de partida:** `Avatar/crawler/out/2026-12-29-noc-0.1.2-review/`  
**Ámbito:** solo lo aplicable a publicación. Sin activación de servicios.

## Observación sobre derechos de difusión

La información sobre vulnerabilidades es sensible desde el punto de vista operativo, pero la sensibilidad no elimina los derechos de autor ni las condiciones de uso del emisor.

- Un boletín público o un feed documentado autoriza, en el mejor de los casos, la consulta y la cita. No autoriza automáticamente la reproducción, la adaptación, la indexación RAG ni la redistribución.
- Oracle publica Critical Patch Updates y Security Alerts en `https://www.oracle.com/security-alerts/`. Su política de divulgación limita la información adicional que proporciona y no concede, por el mero hecho de publicar el aviso, un derecho de redistribución a terceros.
- MongoDB publica Security Bulletins y un feed RSS documentado (`https://www.mongodb.com/alerts/rss`). La existencia del feed es evidencia de canal de lectura; no equivale a licencia de redistribución del contenido.
- En ambos casos el estado correcto en el registro es `rights status="unverified"` hasta que exista evidencia explícita de las condiciones aplicables a cada operación (enlace, reproducción, adaptación, redistribución).

**Conclusión operativa:** ninguna fuente de Oracle ni de MongoDB puede habilitarse para producción ni para difusión sin revisión específica de derechos. El registro las incluye como descubrimiento, deshabilitadas.

## Fuentes añadidas (deshabilitadas)

### Oracle
- Página principal de avisos: `https://www.oracle.com/security-alerts/`
- Ejemplo reciente: Critical Security Patch Update December 2026.
- Canal automático no verificado en esta revisión.
- Derechos: no verificados.

### MongoDB
- Security Bulletins: `https://www.mongodb.com/resources/products/mongodb-security-bulletins`
- Feed RSS documentado: `https://www.mongodb.com/alerts/rss`
- Derechos: no verificados.

## Criterios estrictos de publicación aplicables

1. Toda fuente permanece `productionEnabled="false"` hasta decisión explícita.
2. Acceso automatizado y uso del contenido son decisiones independientes.
3. Campos de derechos ausentes o `unverified` bloquean cualquier exportación autorizada.
4. No se infiere permiso por silencio ni por la existencia de un feed.
5. Las lagunas y los estados `discovery` se conservan; no se rellenan con suposiciones.

**No se ha modificado el registro original del paquete de revisión. Las fuentes se proponen en un archivo independiente.**
