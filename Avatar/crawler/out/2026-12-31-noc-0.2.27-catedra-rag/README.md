# FOX NOC 0.2.27 — Cátedra RAG (candidata, no desplegada)
Parte de FOX 0.2.26. Colección `catedra` optativa, independiente de `all` y del contrato privado del Laberinto. Mapa aprobado en `docs/formacion` (33.700 bytes). Verifica SHA-256, fuentes, 4/24/144/288 y relaciones. El JSON de salida de una rama aporta 6 pasos y 12 identificadores Atlas; su origen sigue siendo conceptual. Sin inferencia remota automática, sin evaluación de personas ni cambio del juego. No se altera estado, Nginx, rastreo, VM, timer ni publicación Git.

En el Taller RAG elegir **Cátedra**, disciplina y subrama opcional. Si no se elige subrama, buscar por consulta. En consulta monomodel se podrá seleccionar Cátedra y buscar por texto; el contador conserva el presupuesto del operador. La selección expresa áreas de estudio, no rasgos de personalidad del jugador.

Ruta de prueba, válida tras desplegar: `/rag-export.html?collection=catedra&theme=integridad-copia`. El export de una rama no necesita observatorio ni realiza consultas externas.

Instalación en Camelot: aplicar `sudo bash apply.sh` desde este directorio. Se requiere 0.2.26 con huellas exactas; preflight y copia en /srv, reversión ante fallo de verificación, reinicia solo API y servicio modelos si activo. No modifica el generador privado o el contrato Puck/Mariane. No instalar hasta terminar las consultas activas del NOC.

Preflight compatible con el entorno instalado: las pruebas HTTP ejercitan directamente ASGI, sin httpx/httpx2. No instalar paquetes adicionales.
