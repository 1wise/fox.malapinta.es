# FOX Cátedra · navegador cardinal, edición 2
La edición pública integra el árbol aprobado y la capa hardware. 4 disciplinas, 24 ramas fundamentales, 24 de hardware, 144 itinerarios Atlas originales, 288 referencias y 67 relaciones bidireccionales de lectura. Las 24 ramas hardware todavía no tienen fichas Atlas propias. No cambia el juego ni genera perfiles de personas.

## Navegación ligera
El motor `render.py` lee dos JSON, valida paridad de identificadores y genera `public/index.html` (mapa cardinal, ramas expandibles, conexiones seleccionables), `public/guia.html` (guía íntegra más hardware), `public/mapa.json` (plano combinado) y `public/edicion.json`. No JavaScript, cookies, librerías externas, iframes, modelos ni llamadas de red automáticas. Pulsar cualquier rama y después una conexión. En pantalla estrecha se conservan los mismos enlaces en texto. El mapa actual es un documento de orientación, no una red de incidentes ni un análisis clínico. La parte de hardware se publica como orientación; no se inventan casos, alertas o enlaces a expedientes de juego.

Fuentes: `../fox-catedra-map-v1.json` y `../FOX-Catedra-mindmap.html` de la edición 1, `hardware-source.json` de la propuesta revisada del 31/12. La salida `mapa.json` es la edición 2. No sustituye el mapa v1 fijado por SHA del taller RAG 0.2.27; ampliar ese RAG requiere una versión posterior y pruebas.

Regenerar desde este directorio:
```bash
python3 render.py --base ../fox-catedra-map-v1.json --hardware hardware-source.json --guide ../FOX-Catedra-mindmap.html --out public
python3 test_web.py
(cd public && sha256sum -c SHA256SUMS)
```

## Publicación
- En Camelot, `sudo bash deploy-camelot/apply.sh`: comprueba el código de FOX 0.2.26/0.2.27, copia el mapa idéntico a FOX NOC y Guild (rutas /catedra/), añade enlaces a observatorio y árboles formativos; no cambia Nginx ni las partidas. Comprueba HTTP y cuerpos SHA. Si falla, restituye los enlaces originales, retira las carpetas recién creadas y conserva el estado.
- Excalibur: misma edición en la presentación FOX V19, paquete de candidato separado. La copia local abre sin cruzar origen ni pasar cookies. Activar únicamente tras verificar el docroot V19 real.

Licencia de elaboración propia CC BY 4.0; fuentes externas referenciadas según sus condiciones. Sin copia de documentación de terceros. Derivación de la edición v1; no se sustituyen sus archivos ni el paquete de recuperación vigente.
