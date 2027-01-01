# Ei · auditoría e integración NVD (`2027-01-01-auditoria-nvd`)

Estado de revisión: **`pending_human_review`** (`countsAsGameplayEvidence: false`).

> **Distinción explícita de estado de publicación:**
> - **Generado y verificado localmente:** sí — motor ejecutado dos veces de forma determinista sobre los `6.771` registros de `nvd/2002/000001.jsonl`, con todos los bytes reales de propuestas, asociaciones/evidencias y pendientes fraccionados en `parts/`, tests oficiales + integración en verde y `MANIFEST.sha256` validado con `sha256sum -c`.
> - **Publicado en GitHub desde este sandbox:** **no** (este entorno no tiene credenciales de escritura Git). No existe ningún proceso automático posterior ni publicación en `main`.

## Resumen verificable del shard `nvd/2002/000001`

| Métrica | Valor verificado |
| --- | --- |
| `inputCommit` | `4faa9fe030c6d92729d692ab149356c6245863a9` |
| Shard de entrada | `feeds/fox-archivo/current/records/nvd/2002/000001.jsonl` (`6.771` registros) |
| SHA-256 del shard de entrada | `6be5ddc044b1d6dee4276b70dc8c0d69afc1998b80c0d0d1ab74709c5049de56` |
| Contrato activo 1.6.0 (`contractCommit`) | `d82aa695783cdb81fcb157e82bd316b5d5de483f` |
| `mechanical/derivation.json` SHA-256 | `42f3389f1c6b93fddc2969b09368ecb045374107faa97d508cc4811af6f499aa` |
| `mapSha256` | `dcfc224b00f3cdf61ca26dad920467b21f12e44e50e74f1e3d22859ab64ead35` |
| `taxonomyConfigurationSha256` | `c2313f1236d7c299020f43d2b322791255058ae3a0264806e4667a4ea20f2995` |
| Ejecución determinista repetida (2x) | **Idéntica byte a byte** en las 3 corrientes (`proposals`, `associations`, `pending`) |
| Contabilidad exacta | `56` propuestas editoriales + `6.715` pendientes = **`6.771`** registros (`0` duplicados, `0` pérdidas, `0` colisiones de `recordId`) |
| Distribución por disciplina editorial | `data: 31`, `systems: 23`, `monitor: 1`, `penetration: 1`, `pending_unclassifiable: 6.715` |
| Identidad provisional `recordId` | `SHA256(id|rowSha256)` conservando `originalId` y `rowSha256` intactos |

## Contenido del directorio

- `engine/nvd_mechanical_engine.ts` — Motor y adaptador de evidencias oficial (importa `compileMechanical(map)` y `data/tag-rules.json`, compila una vez por proceso, sin inferencia por ficha).
- `tests/test_nvd_audit.ts` — Suite de integración, casos negativos, esquema `openminds.editorial-proposal.v1`, contabilidad y verificación `CVE-1999-0001`/`CVE-1999-0002`.
- `AUDITORIA-AVATAR-0d1a5b1.md` — Auditoría completa de la entrega de Avatar en el commit `0d1a5b1`.
- `MUESTRA-CONTRASTE-2002-000001.md` — Contraste de `CVE-1999-0001`, `CVE-1999-0002` y muestra reproducible variada.
- `manifest.json`, `checkpoint.json`, `PARTS.json`, `estadisticas-ramas-disciplinas.json`.
- `parts/proposals/` (1 parte, 56 líneas), `parts/associations/` (14 partes, 6.771 líneas), `parts/pending/` (7 partes, 6.715 líneas) — bytes reales listos para subir.
- `MANIFEST.sha256` — Huellas SHA-256 de todos los archivos del directorio.

## Ejecución reproducible en Camelot (`/srv`, sin reiniciar servicios)

```bash
# 1. Situarse en el clon de trabajo bajo /srv (no tocar servicios ni main)
cd /srv/fox.malapinta.es
git fetch origin
git checkout -B propuestas/ei/4faa9fe030c6d92729d692ab149356c6245863a9 origin/main

# 2. Descomprimir la entrega en la raíz del repositorio
unzip -o /ruta/a/ei-auditoria-nvd-2002-000001.zip -d /srv/fox.malapinta.es

# 3. Verificar integridad byte a byte antes y después del commit
cd /srv/fox.malapinta.es/Ei/out/2027-01-01-auditoria-nvd
sha256sum -c MANIFEST.sha256

# 4. (Opcional) Re-ejecutar motor y tests con Node 22.18+ / 24 (o tsx)
# Ajustar rutas de contrato y shard según árbol local bajo /srv:
node engine/nvd_mechanical_engine.ts /srv/fox-work /srv/fox.malapinta.es/Ei/out/2027-01-01-auditoria-nvd
node tests/test_nvd_audit.ts /srv/fox-work /srv/fox.malapinta.es/Ei/out/2027-01-01-auditoria-nvd

# 5. Publicar SOLO en la rama editorial (no fusionar a main sin Henri)
cd /srv/fox.malapinta.es
git add Ei/out/2027-01-01-auditoria-nvd
git commit -m "Ei: auditoria NVD 2002/000001 con compileMechanical oficial (corte 4faa9fe)"
git push -u origin propuestas/ei/4faa9fe030c6d92729d692ab149356c6245863a9

# 6. Verificar lectura directa desde Git tras el commit
git ls-tree -r HEAD -- Ei/out/2027-01-01-auditoria-nvd/parts/
```
