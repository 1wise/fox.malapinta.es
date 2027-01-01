# Muestra de contraste reproducible · `nvd/2002/000001`

Todos los casos proceden del corte inmutable `4faa9fe030c6d92729d692ab149356c6245863a9` (`feeds/fox-archivo/current/records/nvd/2002/000001.jsonl`, SHA-256 `6be5ddc044b1d6dee4276b70dc8c0d69afc1998b80c0d0d1ab74709c5049de56`).

## 1. Contraste obligatorio: `CVE-1999-0001` y `CVE-1999-0002`

### `CVE-1999-0001`
- **Entrada original:** `rowSha256=e88a6621d9c4db18ecf42e8675194a02e491660451642dc4cd682b1692284a99`, `cwe=["CWE-20"]`, `cvss=[{version:"2.0", score:5.0, severity:"MEDIUM"}]` (sin proveedor CVSS en el corte), `products=[bsdi/bsd_os, freebsd/freebsd, openbsd/openbsd]`.
- **`recordId` provisional (`SHA256(id|rowSha256)`):** `d8c094f340a1020099145d00a29f1b7bdc90b2c5b5591f054d10646957aa993f`.
- **Salida Ei:** `classificationOutcome="pending_unclassifiable"`, `editorialDiscipline=null`, `candidates=[]`. Solo se asignan facetas documentales (`archivo-historico`, `cve`, `cvss`, `cwe`, `derechos`, `nvd`, `observado`, `procedencia`, `referencia`, `severidad-media`).
- **Por qué mejora a Avatar:** no fuerza `discipline="data"` ni contamina `hw-disco-salud` por `alertas`.

### `CVE-1999-0002`
- **Entrada original:** `rowSha256=c1581ef29a64af5ea5e7d6e9aa2edd923c1accf11b10087aa7f594302ceef12f`, `cwe=["CWE-119"]`, `cvss=[{version:"2.0", score:10.0, severity:"HIGH"}]`, `products=[bsdi/bsd_os, caldera/openlinux, redhat/linux]`.
- **`recordId` provisional:** `69be04715b9612292cdc8859b8c06eb99ce13de322fc7e468dbd709d47f9ac93`.
- **Salida Ei:** `classificationOutcome="pending_unclassifiable"`, `editorialDiscipline=null`.
- **Evidencia estructurada:** `redhat` (`structured:nvd.vendor:redhat`, `facetOnly`), `linux` (`structured:nvd.product:redhat/linux` + `related:redhat`; `caldera/openlinux` NO dispara `linux` por límite de palabra), `sistemas` (`related:linux`, `facetOnly`).
- **Candidata mecánica:** `actualizacion-sistema` en estado `requires_review` (porque `linux` es `relatedTag`, no `primaryTag`, en el contrato 1.6.0). Al no existir `direct_semantic_candidate`, se separa a `pending` en lugar de forzar propuesta editorial.

## 2. Muestra variada reproducible del shard

| CVE | Entidades explícitas (`vendor/product`) | Resultado Ei | Disciplina editorial | Rama(s) directa(s) / nota de contraste |
| --- | --- | --- | --- | --- |
| `CVE-1999-1566` | `intel/iparty` | `pending_unclassifiable` | `null` | **Negativo proveedor aislado:** `intel` queda en `facetOnly`; **no** se infiere `cpu`; `hardware`/`silicio` sólo `related:intel` → 0 candidatas directas. |
| `CVE-2002-1826` | `grsecurity/grsecurity_kernel_patch` | `pending_unclassifiable` | `null` | **Negativo kernel sin Linux:** `kernel` empareja por producto explícito sin inferir `linux`; queda en `requires_review`. |
| `CVE-1999-0784` | `oracle/database_server` | `proposal_emitted` | `data` | `esquemas-datos` (`direct_semantic_candidate`, `primary: bases-de-datos`, razón `structured:nvd.product:oracle/database_server`). |
| `CVE-1999-1152` | `compaq/microcom_6000_firmware` | `proposal_emitted` | `systems` | `hw-arranque` y `hw-confianza-firmware` (`direct_semantic_candidate`, `primary: firmware`, razón `structured:nvd.product:compaq/microcom_6000_firmware`). |
| `CVE-2002-0214` | `intel/intel_pro_wireless_2011b_lan_usb_device_driver` | `proposal_emitted` | `penetration` | `hw-aislamiento` y `hw-perifericos` (`direct_semantic_candidate`, `primary: usb`, razón `structured:nvd.product:...`). |
| `CVE-2002-1211` | `jason_orcutt/prometheus` | `proposal_emitted` (`pending_human_review`) | `monitor` | `observabilidad-panel` (`direct_semantic_candidate`, `primary: prometheus`). **Alerta para revisión humana:** homónimo histórico (librería PHP de 2002, no Prometheus CNCF); demuestra por qué las reglas léxicas puras requieren `pending_human_review`. |
