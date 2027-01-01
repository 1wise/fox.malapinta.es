#!/usr/bin/env python3
"""
Mechanical NVD historical processor for fox.malapinta.es Avatar autocompletado v1.6
Corte: 4faa9fe030c6d92729d692ab149356c6245863a9
Taxonomy 1.6.0 - explicit evidence only. No invention.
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

def derive_record_id(cve_id: str, row_sha: str) -> str:
    """Deterministic 64-hex recordId for schema compliance from stable fields."""
    return hashlib.sha256(f"{cve_id}|{row_sha}".encode()).hexdigest()

def mechanical_tags(rec: dict) -> list:
    """Apply taxonomy 1.6.0 only on explicit evidence in metadata. No inference."""
    tags = ["cve", "nvd", "alertas", "observado", "procedencia", "trazabilidad", "derechos"]
    fields = rec.get("fields", {})
    products = fields.get("products", [])
    product_names = " ".join(
        (p.get("product", "") + " " + p.get("vendor", "")).lower()
        for p in products
    )
    # Explicit aliases only
    if any(x in product_names for x in ["linux", "kernel"]):
        tags.extend(["linux", "sistemas"])
    if any(x in product_names for x in ["freebsd", "openbsd", "netbsd", "bsd"]):
        tags.extend(["sistemas"])
    if "intel" in product_names:
        tags.extend(["intel", "hardware", "silicio"])
    if "amd" in product_names:
        tags.extend(["amd", "hardware", "silicio"])
    if any(x in product_names for x in ["windows", "microsoft"]):
        tags.append("sistemas")
    # Always factual
    if fields.get("cwe"):
        tags.append("cwe")
    if fields.get("cvss"):
        tags.append("cvss")
    return sorted(set(tags))

def process_record(rec: dict, source: str, shard: str) -> dict:
    cve_id = rec.get("id", "")
    row_sha = rec.get("rowSha256", "")
    record_id = derive_record_id(cve_id, row_sha)
    fields = rec.get("fields", {})
    cwe = ", ".join(fields.get("cwe", [])) or "none"
    cvss_list = fields.get("cvss") or [{}]
    cvss_info = cvss_list[0] if cvss_list else {}
    score = cvss_info.get("score", "n/a")
    status = fields.get("status", "unknown")
    published = fields.get("published", rec.get("date", ""))
    url = rec.get("url", f"https://nvd.nist.gov/vuln/detail/{cve_id}")
    
    orientation = (
        f"Documentary NVD historical reference for {cve_id}. "
        f"Factual metadata only from fixed cut: CWE {cwe}, CVSS {score}, status {status}, "
        f"published {published}. Source {source}, shard {shard}. "
        f"No body text, no local impact. License: {rec.get('licenseNotice', 'NVD factual')}"
    )
    
    return {
        "schema": SCHEMA,
        "project": "fox.malapinta.es",
        "dataset": "archivo",
        "inputCommit": INPUT_COMMIT,
        "recordId": record_id,
        "rowSha256": row_sha,
        "language": "en",
        "discipline": "systems",
        "title": rec.get("title", f"{cve_id} NVD reference")[:240],
        "orientation": orientation[:1200],
        "question": f"What public factual metadata exists for {cve_id} in the fixed cut?",
        "sourceRefs": [url],
        "status": "pending_human_review"
    }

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
    
    count = 0
    with input_path.open() as fin, proposals_path.open("w") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            prop = process_record(rec, source, shard)
            fout.write(json.dumps(prop, ensure_ascii=False) + "\n")
            count += 1
    
    # Manifest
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
        "notes": "Mechanical extraction only. Explicit taxonomy application. No invention. Derived recordId for schema compliance from id|rowSha256."
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    
    # Checkpoint
    checkpoint = {
        "inputCommit": INPUT_COMMIT,
        "source": source,
        "shard": shard,
        "recordsProcessed": count,
        "lastRecordId": None,
        "status": "complete_for_shard",
        "proposalsFile": str(proposals_path)
    }
    (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint, indent=2))
    
    print(f"Processed {count} records -> {out_dir}")
    print(f"Proposals: {proposals_path}")

if __name__ == "__main__":
    main()
