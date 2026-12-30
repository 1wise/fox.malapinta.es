# FOX · Motor de etiquetado 1.0 / NOC 0.2.7

Una taxonomía común, aditiva y versionada, basada en la aportación Avatar 1.3 (6b0063a087580f52a783b9ee01f607e8ad50772d). Cuatro disciplinas: Datos, Sistemas, Monitorización y Análisis de riesgos. Los temas, tecnologías, canales, procedencia y estados documentales son facetas complementarias, no diagnósticos de personas ni sistemas.

* Primero se conservan las etiquetas editoriales y de origen; después se aplican reglas verificables multilingües ES/CA/FR/EN con límites de palabra. Las coincidencias sobre título y campos públicos de ficha se proyectan en ambas webs y el RAG. Ejemplo: «cryptographie post-quantique» → PostQuantum, criptografía; «PostgreSQL» → PostgreSQL, bases de datos, Datos.
* Cada etiqueta lleva su procedencia en JSON: editorial/origen, canal, regla léxica (campo y alias), relación o estado documental. No se interpretan menciones como vulnerabilidades confirmadas, gravedad, ni autorización. No se lee texto privado, no se rastrean enlaces ni se consultan modelos. Los términos genéricos del Atlas permanecen intactos.
* Un único motor genera las etiquetas y nubes del observatorio y biblioteca; el mismo índice alimenta el Guild. Los conteos son independientes por colección. Las fichas bibliográficas tienen enlaces por cada etiqueta; las fichas del observatorio muestran la evidencia de la regla. Una caché reutiliza la clasificación del snapshot hasta que cambia; no hay segunda base ni segundo crawler.
* Para ampliarlo, editar los alias e implicaciones de `data/tag-rules.json` y los identificadores/labels de `data/rag-tags-v1.3.json`, validar y reiniciar API. Sin expresiones regulares aportadas por la fuente, reglas remotas, ni escritura pública. Los alias multilingües conservan una etiqueta canónica única. La inferencia opcional puede recomendar nuevas reglas, nunca aprobarlas automáticamente.
* No modifica permisos, fuentes activas, timer, SQLite, snapshot original, catálogo Atlas 144+144 ni fichas editoriales de origen. Se genera una proyección enriquecida al leer: un cambio en el vocabulario reclasifica también referencias anteriores. Los boletines y sus derechos continúan bajo el régimen de cada editor.

## Vista previa local sin inferencia
```bash
cd /opt/fox-ask-jeeves/0.2.0
.venv/bin/python tag_preview.py --title 'Cryptographie post-quantique et HNDL'
.venv/bin/python tag_preview.py --snapshot /var/lib/fox-ask-jeeves/public/observatorio.json
```
El segundo comando muestra antes/después y evidencia por referencia, sin escribir. Para desplegar: sobre 0.2.6, `sudo bash apply.sh`. Comprueba hashes, ejecuta suite sin red externa, respalda y verifica ambas webs. No cambia la política de acceso a los modelos.

Aportaciones propias CC BY 4.0; atribución Avatar / FOX Malapinta Guild y AlaWise / María. Los originales de terceros conservan sus derechos.
