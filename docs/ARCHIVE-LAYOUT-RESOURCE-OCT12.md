# Archive layout resource attribution — October12

Scope: verified backup-copy experiment only. Production archive and configuration unchanged. RAM acceptance remains OPEN.

## Established observation

Fresh isolated DatabaseOwner stages: imports38105088resident; opened48668672; schema51638272; thread repair53039104; run recovery152625152bytes. DuckDB BASE_TABLE rises5505024→103284736bytes during recovery.

Statement isolation: SELECT run_id with active-status predicate returns zero rows but increases BASE_TABLE4980736→91226112bytes. Video fetching-status read returns zero rows and increases it to102760448. The subsequent zero-match UPDATE adds no comparable allocation. The observation concerns disk layout, not the number of returned Python records.

Backup263runs have170physical row groups. Official DuckDB COPY FROM DATABASE produces a fresh compacted copy. References: [reclaiming space](https://duckdb.org/docs/current/operations_manual/footprint_of_duckdb/reclaiming_space), [COPY schema/data contract](https://duckdb.org/docs/current/sql/statements/copy).

## Full source preservation

Backup388771840bytes → compacted copy117977088bytes. Independently read each archive at256MB/2threads, eight natural keys per projection. Canonical SHA256 includes every complete row field, nested vector, full JSON and source text. All eight table counts and hashes match:

| Table | Rows | Original groups | Copy groups | Complete-row SHA256 |
|---|---:|---:|---:|---|
| articles |12|28|1|c2ab4e51a7414691e6d7295f6537a9c2f93b248cdce48bb7a52921613143501f|
| authors |93|2|1|9bf21c543366920cd57abe3a067e3dd1f3977a6876486ec2f2f56d85a44fb703|
| runs |263|170|1|8df1375a4c324233a33d6ebca045ed056913296aa2d0b8ea4c2ede484d94c46a|
| threads |48|1|1|616a09639f9550d63e56779458e15feea30ae1f0e160ba261b25e622ecbbc1b0|
| transcripts |177|4|1|311631fb6c5e13a56ef39d3b9970af4cd02ae4a1f4fcfcca123cc1de180596c2|
| tweets |506|110|1|bb383758861aed16aa2e0352bd029a1d7b8abc116bdcf4581ca9667ae12b2559|
| videos |236|39|1|e3d7dd017c4a4c70ddf2b2c5c85b92171af29c9585e45c986c06427225bded79|
| youtube_channels |4|1|1|05b91dd85ce48b83f672b2e76a0182700dec2f8b896fb47329444351056f7a14|

## Actual Core workload on copies

Both runs retain256MB production-shaped DB limits, the identical model, and full source. All eight response digests match: blank/outbound/workflow searches, four100-video channel pages, complete jdCKiEJpwf4 transcript.

| Measurement | Original copy | Compacted copy |
|---|---:|---:|
| Ready resident bytes |383225856|278728704|
| Workload peak resident bytes |592031744|469692416|
| After workload resident bytes |546205696|397619200|
| BASE_TABLE after workload |193200128|89128960|
| BASE_TABLE after diagnostic8MB cache shrink |87818240|6553600|

Compaction materially reduces this workload's memory. It does not meet idle150MiB/active350MiB targets.

## Failures and boundaries

- ATTACH parameter syntax was rejected before copying; explicit quoted SQL path corrected it.
- Whole COPY at256MB failed a12MiB allocation. Offline512MB copy completed; production settings remain256MB.
- Whole-table EXCEPT ALL verification hit allocation failure. Separate eight-key complete-row hashing at256MB subsequently verified all data.
- Diagnostic8MB shrink succeeds on compacted copy, unlike original; no production eviction loop was added.
- Probe backup has177transcripts/506tweets. Current live owner has182/547. Never install this stale probe copy.

## Remaining feature work

Source-preserving production compaction needs a fresh idle-owner snapshot, bounded copying/verification, retained recovery source, and tested failure handling. Model lifecycle and active-query peaks also require evidence before changes.

## Remaining gates

Actual installed maintenance/recovery, complete idle/active RAM compliance, and retained-source semantic equivalence after production maintenance remain NOTRUN.

## Raw evidence locations

Session folder: C:\Users\mohit\Documents\Codex\2026-09-22\all-right-in-another-codex-conversation

startup-db-attribution.log; startup-db-statements.log; resource-compaction-copy.json; db-buffer-256.log; db-buffer-compact.log. Retained experimental copy: resource-compacted-copy512-oct12.duckdb. No production write was performed.
