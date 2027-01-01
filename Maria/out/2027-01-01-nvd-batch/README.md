# María · motor NVD por manifiesto, corte 4faa9fe

Reutiliza literalmente el motor de Ei validado en `f1a8688c2a824b463b7da5f24e929b14678aa0cd` y el contrato oficial 1.6.0. No modifica sus archivos, el juego, los feeds, los servicios, ni main. Sin inferencia por ficha. Resultados pendientes de revisión humana.

## Pruebas independientes

- Manifiesto de archivo SHA-256 `8ed4f119055e9a24575d407a88b812c2b6034da46265407ed9d14f09b6bafc9e`: 57 shards NVD, 456.182 registros; 56 restantes y 449.411 filas tras el primer shard.
- 2002/000001: 6.771 asociaciones; 56 propuestas. **Golden fixture**: todos los JSONL y PARTS.json coinciden byte a byte con la entrega aceptada de Ei.
- 2003/000001: 1.556 asociaciones; 20 propuestas, 1.536 pendientes. SHA fuente `43114096c41e07e9b58e3f8dff86949c9e900d0a7e35c5548b1accacadb55e57`.
- 2026/000013: 1.396 asociaciones; ninguna propuesta directa, 1.396 pendientes. SHA fuente `4ce55bfcc3c172c8a19a2b8cee72fe6cd7e64e370ad588641156fc81f2e76885`.
- Las tres ejecuciones dobles fueron deterministas. Cotejo exhaustivo de 9.723 filas con id/hash, CWE, todos los CVSS, URL y licencia; identidades distintas, sin pérdidas. Reanudación comprobada en las dos nuevas particiones. Una parte deliberadamente alterada fue rechazada sin sobrescribirla. Un resultado sin evidencia suficiente **no** genera una propuesta artificial.
- `nvd-fixtures-2003-2026.zip` contiene los bytes de las dos nuevas particiones y sus manifiestos. El 2002 original permanece en la rama de Ei.

## Camelot

Copiar ambos scripts juntos a un directorio bajo /srv. Crear área de trabajo separada propiedad de enki (usar una ruta nueva):
```bash
sudo install -d -o enki -g enki -m 750 /srv/fox-nvd-batch-4faa9fe
# Desde enki: prueba de dos shards, sin modificar el checkout
bash run-camelot.sh ~/fox-observatorio-data /srv/fox-nvd-batch-4faa9fe 2003/000001 2026/000013
# Cuando se desee, los 56 restantes; reanuda los ya verificados
bash run-camelot.sh ~/fox-observatorio-data /srv/fox-nvd-batch-4faa9fe
```
Requiere Git, SHA-256, Python 3, flock y Node 22.18+ / 24. Recupera objetos por commit sólo si faltan, con `git fetch --no-tags origin SHA`; no ejecuta checkout, reset, push ni scripts de servicio. Las entradas, contrato y motor se materializan y verifican por hash. La salida queda en `results/YYYY/NNNNNN/`; checkpoint, índice de partes y manifiesto por shard. Si un archivo está alterado se detiene; no elimina ni sobrescribe lotes existentes. Sólo se omite el primer shard por defecto, que ya tiene su entrega íntegra. Se admite selección explícita de cualquier shard, incluido el primero.

La ejecución del motor TypeScript y la reanudación se han probado en un entorno separado Node 24; el shell de Camelot tiene validación sintáctica, no se ha ejecutado aún en ese servidor. No considera la publicación automática: para publicar, revisar estado y derechos, comprimir o subir bytes reales a una rama editorial, cotejar SHA remoto. No mezclar automáticamente con el feed vivo.


SHA-256 del ZIP de fixtures: `6daca315b239e362891c42eaf634bcf9895fa04b4095283905fd1ba54640c649`.
