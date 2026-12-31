# FOX · Cátedra — mapa mental, edición 1 (31/12/2026)

![Plano de la cátedra: Datos al norte, Sistemas al este, Monitorización al sur y Análisis de riesgos al oeste](FOX-Catedra-vista-general.png)

## Tres niveles de lectura
- [Guía íntegra Markdown](FOX-Catedra-mindmap.md) y [HTML autónomo](FOX-Catedra-mindmap.html): 4 disciplinas, 24 ramas, 144 itinerarios, 288 referencias originales de Atlas. Las fichas describen ejercicios conceptuales, no incidentes observados.
- [Plano de 29 nodos en formato FreeMind/Freeplane](fox-catedra-plano-v1.mm): es un árbol editable con notas y enlaces; la disposición concreta se muestra en el plano visual. Las aplicaciones de edición pueden distribuir automáticamente los nodos.
- [Mapa JSON compacto](fox-catedra-map-v1.json) (33.700 bytes): 4 disciplinas con posición cardinal, dos ejes de contraste, 24 ramas con obligación, tendencia y práctica complementaria, 144 referencias a pasos y 288 códigos de fichas. Contiene los identificadores y preguntas de rama, no los títulos reiterados, el texto completo de las fichas ni sus boletines. Para desarrollar un itinerario, resolver sus identificadores en los catálogos originales. Consultar la guía para las preguntas completas.

### Uso por un generador RAG
El plano es un índice editorial determinista, no un modelo de clasificación de personas. Seleccionar explícitamente una disciplina o rama a partir de la consulta formativa; recuperar la rama pertinente, y, cuando proceda, una lectura complementaria. Los códigos del Atlas conservan el enlace y la procedencia al resolverlos; no equivalen a alertas reales, ni sirven como prueba de una vulnerabilidad. El RAG documental permanece separado. Los perfiles indican áreas de estudio, no rasgos inferidos del comportamiento del jugador.

El mapa emplea el esquema `fox.catedra-map.v1`; `layout` presenta los ejes, `disciplines` la jerarquía, `branches` las obligaciones y conexiones, `steps` los identificadores y pares de fichas, `stepLabels` el vocabulario común; `sourceSha256` fija las fuentes en el paquete NOC 0.2.26. Ejemplo de selección local:
```bash
jq -c '.disciplines[] | select(.id=="datos") | .branches[] | select(.id=="integridad-copia")' fox-catedra-map-v1.json
```
No es necesario enviar todo el índice a un modelo. Enviar solo la rama seleccionada y la documentación autorizada que responda a la consulta. Los formatos orales, escritos o asíncronos son equivalentes si demuestran las mismas competencias. La edición no modifica los juegos, el triaje de acceso ni los desenlaces, tampoco cambia el código desplegado en Camelot.

## Derechos y verificación
Aportación editorial formativa original de OpenMinds/1wise, CC BY 4.0; referencias de terceros conservan sus respectivas condiciones. Inspiración en la teoría de Jung, sin equivalencias psicométricas o clínicas. Referencias y fuentes con huellas en el mapa completo. [Integridad de esta edición](SHA256SUMS).
