# Auditoría de la entrega de Avatar · commit `0d1a5b1`

- **Commit auditado:** `0d1a5b1e4defdd5c267852741e3e438a0f94f043`
- **Ruta:** `Avatar/out/2026-12-31-autocompletado-v1.6/nvd-historical/2002-000001/`
- **Veredicto técnico:** **No aceptable como entrega verificable**; requiere sustitución por motor con `compileMechanical(map)` oficial y publicación de los bytes reales.

## Hallazgos verificados

1. **Ausencia total de los bytes JSONL anunciados (fallo de integridad de entrega):**
   - `PARTS.txt` lista 8 partes (`proposals-part-aa..ad` y `tags-part-aa..ad`) y `MANIFEST.sha256` referencia `proposals-nvd-2002-000001.jsonl` y `tags-branches-nvd-2002-000001.jsonl`.
   - En el árbol real del commit `0d1a5b1` **sólo existen 6 archivos** (`MANIFEST.sha256`, `PARTS.txt`, `README.md`, `checkpoint.json`, `manifest.json`, `process_nvd_shard.py`); ninguno de los 8 JSONL ni los 2 agregados está presente. Sus hashes no constituyen prueba de entrega.
2. **Mapa abreviado incrustado que diverge del contrato oficial 1.6.0:**
   - `process_nvd_shard.py` incrusta un diccionario `TAG_TO_BRANCHES` que deja `primary: []` en las 180 etiquetas (0 etiquetas primarias), alcanza únicamente 20 ramas en lugar de las 48 del mapa oficial y diverge del índice inverso real en 135 etiquetas.
   - No importa `compileMechanical(map)` de `mechanical/mechanical-intelligence.ts` ni valida anclas hardware (`layer: hardware` → `fundamentos` misma disciplina).
3. **Fuga de facetas hacia ramas semánticas:**
   - Asigna `"alertas": {"related": ["alertas-silencios", "hw-disco-salud"]}` e `"intel"/"amd"/"nvidia": {"related": ["hw-arquitectura"]}` pese a que todas son `facetOnly` en `fox-mechanical-map-v1.6.json`. Consecuencia: cualquier registro NVD con `alertas` termina asociado a `hw-disco-salud`.
4. **Inferencia indebida de hardware y sistema operativo:**
   - `if "intel" in product_names: tags.extend(["intel", "hardware", "silicio", "cpu"])` (idem `amd`): infiere `cpu` desde un proveedor aislado (p. ej., `CVE-1999-1566` `intel/iparty`, software de mensajería) y usa coincidencia por subcadena sin límites de palabra.
   - `if any(x in product_names for x in ["linux", "kernel"]): tags.extend(["linux", "sistemas", "kernel"])`: infiere `linux` ante cualquier mención a `kernel` (incluidos kernels no Linux).
5. **Disciplina forzada por defecto (`"data"`):**
   - `choose_discipline()` termina con `return "data"`, clasificando a la fuerza en `"data"` registros sin evidencia semántica (como `CVE-1999-0001`).
6. **Pines faltantes y formato de evidencia incompatible:**
   - `manifest.json` omite `derivationManifestSha256` (`42f3389f...`) y `mapSha256` (`dcfc224b...`).
   - `evidence` se emite como `Record<string, string>` libre en lugar de `Record<string, string[]>` con razones estructuradas verificables aceptadas por `qualifies()`.
