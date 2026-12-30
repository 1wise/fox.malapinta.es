# FOX · Ask-Jeeves NOC — 0.2.0 · observatorio documental
1wise / Fox Malapinta · 30 de diciembre de 2026.

## Qué cambia
- La matriz de permisos 0.1.7 documenta cinco vías abiertas, pero el trabajador actual solamente implementa los dos RSS de CERT-FR. No se autoactivan orígenes nuevos.
- En Camelot el observatorio es la portada. Python actualiza automáticamente el índice, fichas, etiquetas y JSON tras cada turno. Se muestra título, fecha, procedencia, licencia, enlace y huella, sin cuerpos. No son hallazgos propios ni análisis técnico verificado; el Atlas formativo sigue separado. No se sigue ningún enlace.
- La ventana pública deduplica por URL y conserva la versión más reciente, hasta 2.000 referencias paginadas. El histórico de propuestas queda en SQLite privado. La nube cuenta entradas de esa ventana, clasificadas por el origen, no severidad ni frecuencia de incidentes.
- Un cambio de configuración que invalide la instantánea suspende su publicación hasta regenerarla. Deshabilitar un origen lo retira de la vista. Para retirar una entrada concreta, añadir su URL oficial exacta a `withheldUrls` en config.json y ejecutar `sudo fox-noc init`. El resto de contenidos y la incorporación de fuentes requieren revisión.
- El colector aplica intervalos fijos bajos, ETag/Last-Modified y detención durante 403/429; no intenta eludir limitaciones. Cada origen al menos 24h entre peticiones y, con dos habilitados, una petición global como máximo cada 12h.

## Prueba offline, sin red
```sh
python3 build.py
python3 simulate.py
```
El HTML de `dist/observatorio.html` no muestra datos sintéticos como si fueran reales. Las pruebas de simulación se ejecutan con FastAPI instalado y bloquean la red.

## Instalar en Camelot (primera instalación)
Paquete preparado; no se ha instalado ni probado contra Nginx/systemd reales. Requiere Python 3.12+, venv/pip, systemd, Nginx, puerto local 8790 libre y conectividad hacia el repositorio de dependencias. No cambia Nginx, DNS, certificados, SELinux ni cortafuegos. Si ya existen unidades, cuenta o estado, no sobreescribe: parar y revisar migración.
```sh
sudo ./install.sh
sudo fox-noc status
curl -fsS http://127.0.0.1:8790/health
curl -fsS http://127.0.0.1:8790/observatorio.json
```
Inicialmente ningún origen está habilitado. Cuando corresponda iniciar la recogida de los dos RSS con licencia general:
```sh
sudo fox-noc enable-pilot
```
El timer consulta turnos cada cinco minutos y el trabajador aplica su cadencia. Para detener y retirar las referencias de la vista pública (conserva histórico):
```sh
sudo fox-noc disable-pilot
```
`sudo fox-noc status`, `sudo fox-noc proposals` y `sudo journalctl -u fox-ask-jeeves-tick.service -n 30 --no-pager` sirven para inspección local; no se exponen públicamente. `sudo fox-noc resume fr-cert-avis` solo tras revisar una suspensión legítima.

## Vhost
Validar DNS A/AAAA antes de publicar. `deploy/nginx-preview.conf` es un ejemplo de prueba en localhost:8096. `deploy/nginx-production.conf.example` es el ejemplo TLS de fox.ask-jeeves.pro, sólo después de obtener certificado por webroot y confirmar ruta, nombres y puertos. La portada redirige al observatorio, los módulos estáticos siguen en /index.html. Solo /observatorio.html y /observatorio.json están accesibles en el proxy, nunca /api/.
En SELinux enforcing, verificar etiquetas del directorio estático y si el puerto local 8790 pertenece al tipo http_port_t; comprobar AVC si existe un 502. No desactivar SELinux ni ampliar acceso global. Validar `sudo nginx -t` antes de recargar; mantener rollback de la configuración existente. No copiar este vhost a ciegas.
Antes del anuncio público, comprobar 200 para portada/observatorio, 404 para /api/v1/status desde el dominio público, y revisar el primer resultado si se activa el piloto.

## Proveniencia
Registro 31 fuentes, 288 fichas conceptuales de Avatar, 36 facetas; se preservan las colecciones, cobertura y licencia del proyecto. Fuentes de terceros no quedan relicenciadas como CC BY 4.0. Consultar LICENCIA.md, SALVAGUARDAS.md y AVATAR.md.
