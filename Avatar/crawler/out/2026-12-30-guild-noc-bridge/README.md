# FOX Malapinta Guild · enlace vivo al NOC (G1.14-noc1 / API 0.2.5)

Integra las publicaciones reales del observatorio FOX Ask-Jeeves en el Guild sin mezclar sus referencias con el catálogo conceptual de Avatar. No crea una segunda base de datos, no activa fuentes y no cambia cron ni cuotas. El backend documental sigue siendo la única autoridad de publicación y de retirada. El sitio Guild conserva su backend nativo de cuentas y sus datos de juego.

- Resumen vivo en portada, tablón, biblioteca, alertas y mantenimiento, en las cuatro lenguas del Guild; lee JSON de su propio dominio al abrir la sección. No usa cookies ni autenticación del jugador.
- Vista de solo lectura **https://fox.malapinta.es/noc-observatorio.html**, legible también sin JavaScript, con navegación por etiquetas, paginación, ficha y enlaces al editor original; distingue explícitamente publicaciones externas e incidentes locales.
- Endpoints GET públicos de metadata `/noc-observatorio.json` y `/noc-biblioteca.json` mediante Nginx al backend documental de loopback. No reenvía cookies o cabeceras de autenticación ni cuerpos de petición.
- Enlace recíproco al Guild desde la consola FOX NOC, su biblioteca, su observatorio y el menú de texto.

Desplegar en Camelot con `sudo bash apply.sh`. Precondiciones: versión FOX NOC 0.2.4 y Guild G1.14 comprobada (app.js e índice y manifiesto verificados, vhost TLS y symlink guild-native-current). Prepara copia de la web, modifica sólo su presentación y renueva hashes. Conserva el root anterior y respalda vhost y código. Al fallar, restaura symlink, backend documental y Nginx. No modifica unidades de cuentas, login o base de datos. No se replica ni reetiqueta la biblioteca documental.

Aportaciones nuevas originales 1wise / OpenMinds bajo CC BY 4.0 dentro de su alcance. Fuentes, marcas y documentos de terceros conservan sus derechos.
