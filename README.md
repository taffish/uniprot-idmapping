# uniprot-idmapping

`uniprot-idmapping` is a TAFFISH first-party tool app for submitting UniProt
ID Mapping REST API jobs and saving the returned TSV records as CSV. It keeps
the old TAFFISH Hub command surface while making the client self-contained,
documented, and smoke-testable without the live UniProt service.

Package identity:

- name: `uniprot-idmapping`
- command: `taf-uniprot-idmapping`
- TAFFISH version: `0.1.0-r1`
- kind: `tool`
- container image: `ghcr.io/taffish/uniprot-idmapping:0.1.0-r1`
- implementation: TAFFISH first-party Python client
- original TAFFISH client author: `ShishiYuan`
- live service: `https://rest.uniprot.org`
- license: Apache-2.0

## Usage

Install and run with TAFFISH:

```sh
taf install uniprot-idmapping
taf-uniprot-idmapping --help
```

Map a file of UniProt accessions, one identifier per line:

```sh
taf-uniprot-idmapping \
  --input ids.txt \
  --output idmapping_results.csv \
  --from UniProtKB_AC-ID \
  --to UniParc
```

Query UniProtKB annotations and choose return fields:

```sh
taf-uniprot-idmapping \
  --input ids.txt \
  --output annotations.csv \
  --task query \
  --from UniProtKB_AC-ID \
  --to UniProtKB \
  --fields accession,id,gene_names,protein_name,organism_name
```

Use a one-column field file:

```sh
taf-uniprot-idmapping \
  -i ids.txt \
  -o annotations.csv \
  --task query \
  --to UniProtKB \
  --fields fields.txt
```

Show bundled field and database snapshots:

```sh
taf-uniprot-idmapping --info fields
taf-uniprot-idmapping --info databases
```

The app preserves the old options:

- `--info fields|databases`
- `-i, --input`
- `-o, --output`
- `--task mapping|query`
- `--from`
- `--to`
- `--fields`
- `--stream True|False`
- `--compressed True|False`
- `--size`

It also adds:

- `--metadata-output FILE`: write UniProt release/API metadata and failed IDs.
- `--base-url URL`: use a UniProt-compatible REST endpoint, mirror, or local mock.
- `--include-isoform True|False`: request isoform results when UniProt supports it.
- `--poll-interval`, `--max-wait`, `--timeout`: tune asynchronous job handling.

## Output

The main output is CSV. The column names come from the UniProt TSV response, so
they depend on the selected target database and fields.

When available, the client prints UniProt release metadata from response headers
to stderr. For reproducible analyses, use `--metadata-output` and keep the JSON
sidecar with the CSV result.

## Reproducibility Boundary

TAFFISH fixes the client code, container environment, command interface, and
bundled field/database snapshots. It cannot freeze the live UniProt service.
Results may change with UniProt data releases, API deployments, network
availability, removed accessions, or changed cross-reference rules.

For strict reproducibility:

1. Save the output CSV.
2. Save `--metadata-output`.
3. Record the input IDs, `--from`, `--to`, `--fields`, and the date.
4. Avoid treating a later live API run as byte-identical replay.

## Smoke Coverage

The default TAFFISH smoke is offline and deterministic. It checks:

- command presence and version binding;
- command help and legacy option names;
- bundled field and database info;
- Python syntax;
- full ID Mapping REST flow against a local mock UniProt server;
- stream and non-stream request paths;
- CSV output and metadata JSON output.

The smoke intentionally does not call the live UniProt service. A live
integration check is useful before publication or when debugging API drift, but
it is not suitable for the normal Hub smoke suite.

## Implementation Notes

The old app used `requests`, `numpy`, and `pandas`. This version uses only the
Python standard library, reducing hidden dependencies and making the image
smaller. The old `--stream False` / `--compressed False` style is supported
with proper boolean parsing.

For `--task query`, custom fields are only sent when the target is `UniProtKB`
or `UniProtKB-Swiss-Prot`. For other targets, UniProt generally returns the
mapping records for that dataset and field selection is omitted.

## Citation

If UniProt data or the UniProt API is important to your analysis, cite UniProt
and the UniProt website API paper:

- The UniProt Consortium. UniProt: the Universal Protein Knowledgebase in 2025.
- The UniProt website API: facilitating programmatic access to protein knowledge.
  Nucleic Acids Research 2025. DOI: `10.1093/nar/gkaf394`, PMID: `40331428`.
