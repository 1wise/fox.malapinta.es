# NVD Historical · shard 2002-000001 · mechanical processing

- inputCommit: 4faa9fe030c6d92729d692ab149356c6245863a9
- source: nvd
- shard: 2002-000001
- recordsProcessed: 6771
- status: processed_pending_review
- taxonomy: 1.6.0 (explicit evidence only)
- script: process_nvd_shard.py (reproducible, no per-record inference)
- proposals SHA-256: 9a4b729e9cc1ae4aea3429edfeb17c93f174c607c571f50911be3430e9afcf77
- Derived recordId = SHA256(id|rowSha256) for schema compliance. Original id and rowSha256 conserved in orientation and fields.

## To continue on Camelot
1. Clone the proposals branch.
2. Download remaining shards from the fixed cut.
3. Run: python3 process_nvd_shard.py <shard.jsonl> nvd <year-shard>
4. Commit results with manifests. Resumable by shard.
5. All proposals remain pending_human_review. Do not touch main.

Full 57 shards process follows the same mechanical pattern.
