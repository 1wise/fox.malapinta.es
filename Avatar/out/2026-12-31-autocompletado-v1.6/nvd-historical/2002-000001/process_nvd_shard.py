#!/usr/bin/env python3
"""
Mechanical NVD historical processor for fox.malapinta.es Avatar autocompletado v1.6
Corte: 4faa9fe030c6d92729d692ab149356c6245863a9
Taxonomy 1.6.0 - explicit evidence only. No invention.
Integrates tags + associations to 48 branches.
Author: https://www.alawise.es/1-s
"""
import json
import hashlib
import sys
from datetime import datetime
from pathlib import Path

INPUT_COMMIT = "4faa9fe030c6d92729d692ab149356c6245863a9"
TAXONOMY_SHA = "c2313f1236d7c299020f43d2b322791255058ae3a0264806e4667a4ea20f2995"
SCHEMA = "openminds.editorial-proposal.v1"

# Compact tag-to-branches (extracted from fox-mechanical-map-v1.6.json)
TAG_TO_BRANCHES = json.loads('''{"datos":{"primary":[],"related":[]},"sistemas":{"primary":[],"related":[]},"monitorizacion":{"primary":[],"related":[]},"riesgos":{"primary":[],"related":[]},"cert":{"primary":[],"related":[]},"directorio":{"primary":[],"related":["control-acceso"]},"alertas":{"primary":[],"related":["alertas-silencios","hw-disco-salud"]},"mantenimiento":{"primary":[],"related":["hw-baselines"]},"formacion":{"primary":[],"related":[]},"linux":{"primary":[],"related":["actualizacion-sistema"]},"silicio":{"primary":[],"related":["hw-arquitectura"]},"firmware":{"primary":[],"related":["arranque-configuracion"]},"x86":{"primary":[],"related":["hw-arquitectura"]},"arm":{"primary":[],"related":["hw-arquitectura"]},"gpu":{"primary":[],"related":["hw-arquitectura"]},"csaf":{"primary":[],"related":[]},"rss":{"primary":[],"related":[]},"api":{"primary":[],"related":[]},"respaldo":{"primary":[],"related":["respaldo-datos"]},"integridad":{"primary":[],"related":["integridad-copia"]},"continuidad":{"primary":[],"related":["redundancia-servicio"]},"configuracion":{"primary":[],"related":["arranque-configuracion"]},"actualizaciones":{"primary":[],"related":["actualizacion-sistema"]},"registros":{"primary":[],"related":["registro-cambios"]},"trazabilidad":{"primary":[],"related":["registro-cambios"]},"capacidad":{"primary":[],"related":["capacidad-sistema"]},"metricas":{"primary":[],"related":[]},"disponibilidad":{"primary":[],"related":["redundancia-servicio"]},"dependencias":{"primary":[],"related":["dependencia-nodo"]},"acceso":{"primary":[],"related":["control-acceso"]},"autenticacion":{"primary":[],"related":["control-acceso"]},"control":{"primary":[],"related":["control-acceso"]},"bases-de-datos":{"primary":[],"related":["esquemas-datos"]},"inventario":{"primary":[],"related":[]},"criptografia":{"primary":[],"related":[]},"red":{"primary":[],"related":[]},"procedencia":{"primary":[],"related":[]},"derechos":{"primary":[],"related":[]},"canal":{"primary":[],"related":[]},"cobertura":{"primary":[],"related":[]},"laguna":{"primary":[],"related":[]},"hipotesis":{"primary":[],"related":[]},"observado":{"primary":[],"related":[]},"vendor":{"primary":[],"related":[]},"proyecto-libre":{"primary":[],"related":[]},"hardware":{"primary":[],"related":["hw-arquitectura"]},"oracle":{"primary":[],"related":[]},"mongodb":{"primary":[],"related":[]},"postgresql":{"primary":[],"related":[]},"kernel":{"primary":[],"related":["actualizacion-sistema"]},"debian":{"primary":[],"related":["actualizacion-sistema"]},"redhat":{"primary":[],"related":["actualizacion-sistema"]},"referencia":{"primary":[],"related":[]},"PostQuantum":{"primary":[],"related":[]},"HNDL":{"primary":[],"related":[]},"confidencialidad":{"primary":[],"related":[]},"criptoagilidad":{"primary":[],"related":[]},"derechos-digitales":{"primary":[],"related":[]},"desarrollo-sostenible":{"primary":[],"related":[]},"gobernanza-digital":{"primary":[],"related":[]},"ia-responsable":{"primary":[],"related":[]},"privacidad":{"primary":[],"related":[]},"software-libre":{"primary":[],"related":[]},"licencias":{"primary":[],"related":[]},"infraestructura-publica-digital":{"primary":[],"related":[]},"ciencia":{"primary":[],"related":[]},"multilingue":{"primary":[],"related":[]},"intel":{"primary":[],"related":["hw-arquitectura"]},"amd":{"primary":[],"related":["hw-arquitectura"]},"mysql":{"primary":[],"related":[]},"mariadb":{"primary":[],"related":[]},"openssl":{"primary":[],"related":[]},"openssh":{"primary":[],"related":[]},"nginx":{"primary":[],"related":[]},"kubernetes":{"primary":[],"related":[]},"virtualizacion":{"primary":[],"related":[]},"contenedores":{"primary":[],"related":[]},"cve":{"primary":[],"related":[]},"gestion-parches":{"primary":[],"related":["actualizacion-sistema"]},"denegacion-servicio":{"primary":[],"related":[]},"certificados":{"primary":[],"related":[]},"supply-chain":{"primary":[],"related":[]},"identidad":{"primary":[],"related":[]},"cert-eu":{"primary":[],"related":[]},"cert-fr":{"primary":[],"related":[]},"cisa-kev":{"primary":[],"related":[]},"conjunto-datos":{"primary":[],"related":[]},"eff":{"primary":[],"related":[]},"letsencrypt":{"primary":[],"related":[]},"nvd":{"primary":[],"related":[]},"fedora":{"primary":[],"related":["actualizacion-sistema"]},"alpine":{"primary":[],"related":["actualizacion-sistema"]},"openeuler":{"primary":[],"related":["actualizacion-sistema"]},"altlinux":{"primary":[],"related":["actualizacion-sistema"]},"bosslinux":{"primary":[],"related":["actualizacion-sistema"]},"cnnvd":{"primary":[],"related":[]},"cert-in":{"primary":[],"related":[]},"bdu":{"primary":[],"related":[]},"nvidia":{"primary":[],"related":["hw-arquitectura"]},"edge-ai":{"primary":[],"related":["hw-arquitectura"]},"embedded":{"primary":[],"related":["hw-arquitectura"]},"esquemas-datos":{"primary":[],"related":["esquemas-datos"]},"redundancia":{"primary":[],"related":["redundancia-servicio"]},"arranque":{"primary":[],"related":["arranque-configuracion"]},"retencion":{"primary":[],"related":["hw-retencion"]},"observabilidad":{"primary":[],"related":[]},"anomalias":{"primary":[],"related":[]},"evaluacion-impacto":{"primary":[],"related":[]},"dependencia-critica":{"primary":[],"related":["dependencia-nodo"]},"remediacion":{"primary":[],"related":[]},"priorizacion":{"primary":[],"related":[]},"cvss":{"primary":[],"related":[]},"cwe":{"primary":[],"related":[]},"severidad-critica":{"primary":[],"related":[]},"severidad-alta":{"primary":[],"related":[]},"severidad-media":{"primary":[],"related":[]},"severidad-baja":{"primary":[],"related":[]},"systemd":{"primary":[],"related":["actualizacion-sistema"]},"journald":{"primary":[],"related":["registro-cambios"]},"rsync":{"primary":[],"related":["respaldo-datos"]},"grub":{"primary":[],"related":["arranque-configuracion"]},"glibc":{"primary":[],"related":["actualizacion-sistema"]},"sudo":{"primary":[],"related":["control-acceso"]},"fail2ban":{"primary":[],"related":["control-acceso"]},"auditd":{"primary":[],"related":["registro-cambios"]},"prometheus":{"primary":[],"related":[]},"cron":{"primary":[],"related":[]},"selinux":{"primary":[],"related":["control-acceso"]},"nftables":{"primary":[],"related":[]},"pam":{"primary":[],"related":["control-acceso"]},"certbot":{"primary":[],"related":[]},"wireguard":{"primary":[],"related":[]},"cifrado":{"primary":[],"related":[]},"sistemas-archivos":{"primary":[],"related":[]},"paquetes":{"primary":[],"related":["actualizacion-sistema"]},"archivo-historico":{"primary":[],"related":[]},"lectura-critica":{"primary":[],"related":[]},"evidencia":{"primary":[],"related":[]},"restauracion":{"primary":[],"related":["respaldo-datos"]},"severidad-ninguna":{"primary":[],"related":[]},"memoria-volatil":{"primary":[],"related":["hw-memoria-volatil"]},"memoria-persistente":{"primary":[],"related":["hw-memoria-persistente"]},"vram":{"primary":[],"related":["hw-arquitectura"]},"swap":{"primary":[],"related":["hw-memoria-volatil"]},"particiones":{"primary":[],"related":["hw-particiones"]},"volumenes":{"primary":[],"related":["hw-particiones"]},"ecc":{"primary":[],"related":["hw-integridad-medios"]},"checksum":{"primary":[],"related":["hw-integridad-medios"]},"io-almacenamiento":{"primary":[],"related":["hw-io-datos"]},"sanitizacion-medios":{"primary":[],"related":["hw-integridad-medios"]},"cpu":{"primary":[],"related":["hw-arquitectura"]},"soc":{"primary":[],"related":["hw-arquitectura"]},"risc-v":{"primary":[],"related":["hw-arquitectura"]},"npu":{"primary":[],"related":["hw-arquitectura"]},"numa":{"primary":[],"related":["hw-arquitectura"]},"chipset":{"primary":[],"related":["hw-arquitectura"]},"uefi":{"primary":[],"related":["arranque-configuracion"]},"microcodigo":{"primary":[],"related":["arranque-configuracion"]},"tpm":{"primary":[],"related":["arranque-configuracion"]},"acpi":{"primary":[],"related":["arranque-configuracion"]},"nvme":{"primary":[],"related":["hw-io-datos"]},"sata-sas":{"primary":[],"related":["hw-io-datos"]},"raid":{"primary":[],"related":["hw-io-datos"]},"energia":{"primary":[],"related":[]},"refrigeracion":{"primary":[],"related":[]},"pcie":{"primary":[],"related":["hw-arquitectura"]},"usb":{"primary":[],"related":[]},"nic":{"primary":[],"related":[]},"sensores":{"primary":[],"related":[]},"ras":{"primary":[],"related":["hw-arquitectura"]},"edac":{"primary":[],"related":["hw-integridad-medios"]},"smart-disco":{"primary":[],"related":["hw-disco-salud"]},"desgaste-medios":{"primary":[],"related":["hw-disco-salud"]},"throttling":{"primary":[],"related":[]},"aer-pcie":{"primary":[],"related":["hw-arquitectura"]},"bmc":{"primary":[],"related":[]},"iommu":{"primary":[],"related":["hw-arquitectura"]},"acceso-fisico":{"primary":[],"related":[]},"obsolescencia":{"primary":[],"related":[]},"ups":{"primary":[],"related":[]}}''')

def derive_record_id(cve_id: str, row_sha: str) -> str:
    return hashlib.sha256(f"{cve_id}|{row_sha}".encode()).hexdigest()

def mechanical_tags_and_evidence(rec: dict) -> tuple:
    tags = ["cve", "nvd", "alertas", "observado", "procedencia", "trazabilidad", "derechos", "archivo-historico"]
    evidence = {"base": "source=nvd, historical partition"}
    fields = rec.get("fields", {})
    products = fields.get("products", [])
    product_names = " ".join(
        (p.get("product", "") + " " + p.get("vendor", "")).lower()
        for p in products
    )
    if any(x in product_names for x in ["linux", "kernel"]):
        tags.extend(["linux", "sistemas", "kernel"])
        evidence["linux"] = "product/vendor contains linux/kernel"
    if any(x in product_names for x in ["freebsd", "openbsd", "netbsd", "bsd"]):
        tags.append("sistemas")
        evidence["bsd"] = "product/vendor contains bsd"
    if "intel" in product_names:
        tags.extend(["intel", "hardware", "silicio", "cpu"])
        evidence["intel"] = "product/vendor contains intel"
    if "amd" in product_names:
        tags.extend(["amd", "hardware", "silicio", "cpu"])
        evidence["amd"] = "product/vendor contains amd"
    if any(x in product_names for x in ["windows", "microsoft"]):
        tags.append("sistemas")
        evidence["windows"] = "product/vendor contains windows/microsoft"
    if fields.get("cwe"):
        tags.append("cwe")
        evidence["cwe"] = "fields.cwe present"
    if fields.get("cvss"):
        tags.append("cvss")
        evidence["cvss"] = "fields.cvss present"
    for cv in fields.get("cvss", []):
        sev = str(cv.get("severity", "")).lower()
        if sev in ("critical", "critica"):
            tags.append("severidad-critica")
        elif sev in ("high", "alta"):
            tags.append("severidad-alta")
        elif sev in ("medium", "media"):
            tags.append("severidad-media")
        elif sev in ("low", "baja"):
            tags.append("severidad-baja")
    return sorted(set(tags)), evidence

def get_branches(tags: list) -> list:
    branches = set()
    for t in tags:
        info = TAG_TO_BRANCHES.get(t, {})
        branches.update(info.get("primary", []))
        branches.update(info.get("related", []))
    return sorted(branches)

def choose_discipline(tags: list) -> str:
    if any(t in tags for t in ["datos", "bases-de-datos", "esquemas-datos"]):
        return "data"
    if any(t in tags for t in ["monitorizacion", "metricas", "observabilidad", "registros"]):
        return "monitor"
    if any(t in tags for t in ["riesgos", "evaluacion-impacto", "priorizacion"]):
        return "penetration"
    if "sistemas" in tags or "linux" in tags or "hardware" in tags:
        return "systems"
    return "data"

def process_record(rec: dict, source: str, shard: str) -> tuple:
    cve_id = rec.get("id", "")
    row_sha = rec.get("rowSha256", "")
    record_id = derive_record_id(cve_id, row_sha)
    fields = rec.get("fields", {})
    tags, evidence = mechanical_tags_and_evidence(rec)
    branches = get_branches(tags)
    discipline = choose_discipline(tags)
    cvss_full = fields.get("cvss", [])
    cwe = ", ".join(fields.get("cwe", [])) or "none"
    status = fields.get("status", "unknown")
    published = fields.get("published", rec.get("date", ""))
    url = rec.get("url", f"https://nvd.nist.gov/vuln/detail/{cve_id}")
    orientation = (
        f"Documentary NVD historical reference for {cve_id}. "
        f"Factual metadata only from fixed cut: CWE {cwe}, status {status}, "
        f"published {published}. Source {source}, shard {shard}. "
        f"CVSS entries conserved separately. No body text, no local impact. "
        f"License: {rec.get('licenseNotice', 'NVD factual')}"
    )
    proposal = {
        "schema": SCHEMA,
        "project": "fox.malapinta.es",
        "dataset": "archivo",
        "inputCommit": INPUT_COMMIT,
        "recordId": record_id,
        "rowSha256": row_sha,
        "language": "en",
        "discipline": discipline,
        "title": rec.get("title", f"{cve_id} NVD reference")[:240],
        "orientation": orientation[:1200],
        "question": f"What public factual metadata exists for {cve_id} in the fixed cut?",
        "sourceRefs": [url],
        "status": "pending_human_review"
    }
    complementary = {
        "originalId": cve_id,
        "recordId": record_id,
        "rowSha256": row_sha,
        "inputCommit": INPUT_COMMIT,
        "source": source,
        "shard": shard,
        "tags": tags,
        "evidence": evidence,
        "branches": branches,
        "cvss": cvss_full,
        "cwe": fields.get("cwe", []),
        "status": "pending_human_review"
    }
    return proposal, complementary

def main():
    if len(sys.argv) < 2:
        print("Usage: process_nvd_shard.py <input.jsonl> [source] [shard]", file=sys.stderr)
        sys.exit(1)
    input_path = Path(sys.argv[1])
    source = sys.argv[2] if len(sys.argv) > 2 else "nvd"
    shard = sys.argv[3] if len(sys.argv) > 3 else input_path.stem
    out_dir = Path(f"out-{source}-{shard}")
    out_dir.mkdir(exist_ok=True)
    proposals_path = out_dir / f"proposals-{source}-{shard}.jsonl"
    tags_path = out_dir / f"tags-branches-{source}-{shard}.jsonl"
    count = 0
    with input_path.open() as fin, proposals_path.open("w") as fprop, tags_path.open("w") as ftags:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            prop, comp = process_record(rec, source, shard)
            fprop.write(json.dumps(prop, ensure_ascii=False) + "\n")
            ftags.write(json.dumps(comp, ensure_ascii=False) + "\n")
            count += 1
    manifest = {
        "schema": "fox.avatar.editorial-batch.v1",
        "inputCommit": INPUT_COMMIT,
        "taxonomy": "1.6.0",
        "taxonomyConfigurationSha256": TAXONOMY_SHA,
        "source": source,
        "shard": shard,
        "recordsProcessed": count,
        "status": "processed_pending_review",
        "generatedAt": datetime.utcnow().isoformat() + "Z",
        "notes": "Mechanical extraction. Tags + 48 branches associations in complementary JSONL. Full CVSS conserved. Discipline not forced. Derived recordId = SHA256(id|rowSha256)."
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    checkpoint = {
        "inputCommit": INPUT_COMMIT,
        "source": source,
        "shard": shard,
        "recordsProcessed": count,
        "status": "complete_for_shard",
        "proposalsFile": str(proposals_path),
        "tagsBranchesFile": str(tags_path)
    }
    (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint, indent=2))
    print(f"Processed {count} records -> {out_dir}")

if __name__ == "__main__":
    main()
