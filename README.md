# UniProt ID Mapping

UniProt ID Mapping converts identifiers between supported databases and saves the results in CSV format.

[TAFFISH](https://taffish.com) develops and maintains this client for the UniProt ID Mapping service and provides its container images.

> If you find TAFFISH useful in your research, please [cite our paper](https://doi.org/10.1093/bioinformatics/btag825).

**TAFFISH Tool** · `uniprot-idmapping` · `0.1.0-r2`

📖 **Documentation** — Find installation instructions and package help on [TAFFISH Hub](https://taffish.github.io/en/apps/uniprot-idmapping/0.1.0-r2/).\
📦 **Container images** — Available on [Docker Hub](https://hub.docker.com/r/taffish/uniprot-idmapping) and [GHCR](https://github.com/taffish/uniprot-idmapping/pkgs/container/uniprot-idmapping).

**[Installation](#installation) · [Data and Databases](#data-and-databases) · [Quick Start](#quick-start) · [Usage](#usage) · [Inputs and Outputs](#inputs-and-outputs) · [Technical Details](#technical-details) · [Citation](#license-and-citation)**

## What's Included

**UniProt ID Mapping client 0.1.0** runs as `uniprot-idmapping` on **Python 3.12.14**. The client submits identifiers to an online service. Records and mappings come from that service and can change independently of this release.

## Installation

New to TAFFISH? [Install TAFFISH](https://github.com/taffish/taffish-docs/blob/main/en/quick-start.en.md#install-taffish) and prepare a supported container backend first.

Container platforms: `linux/amd64`, `linux/arm64`.

```sh
taf update
taf install uniprot-idmapping 0.1.0-r2
```

## Data and Databases

<details>
<summary>Resources, Databases, and Models</summary>

The image contains two small, read-only interface snapshots used only by
`--info`: 296 return-field rows and a grouped list of ID-mapping database names.
They are not a local copy of UniProt data and are not used to answer mapping
jobs. The r2 candidate preserves the r1 snapshot files byte-for-byte:

- `uniprot_return_fields.csv` SHA-256:
  `17a8d495679ba3c80d0a76ca0308c90eca011fc59c2d69af7cb71b73d3cd1ee5`
- `uniprot_crossref_dbs.json` SHA-256:
  `72c9073fd774e7a0c463d83fe578199857eda054074d5cbcd979ca32485aa6a7`

The live service publishes the current valid mapping pairs and biological
content. Remote query results go only to the requested output files, and no
persistent cache is created. A shared resource helper or mount would therefore
add no reusable local asset. Use `--info` as a packaged interface reference and
treat live API validation as authoritative when a catalog entry has changed.

- Personal resource path: N/A because there is no external local resource.
- Site-wide resource path and administrator-once/read-only-user reuse: N/A for
  the same reason.
- Separate resource license: the packaged first-party catalog snapshots are
  distributed with this Apache-2.0 app; live UniProt data and API use remain
  subject to the UniProt service's terms and citation guidance.

</details>

## Quick Start

Supply `ids.txt` in the documented format and an unused output path. This sends identifiers to the UniProt service over the network.

```sh
taf-uniprot-idmapping-v0.1.0-r2  --input ids.txt  --output idmapping_results.csv  --from UniProtKB_AC-ID  --to UniParc
```

Open `idmapping_results.csv` to inspect the returned mappings.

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

### Backend Usage and Capability Matrix

| Capability | Docker | Podman | Apptainer | Validation and boundary |
| --- | --- | --- | --- | --- |
| Live UniProt HTTPS jobs | `TAFFISH_CONTAINER_BACKEND=docker taf-uniprot-idmapping -i ids.txt -o out.csv` | `TAFFISH_CONTAINER_BACKEND=podman taf-uniprot-idmapping -i ids.txt -o out.csv` | `TAFFISH_CONTAINER_BACKEND=apptainer taf-uniprot-idmapping -i ids.txt -o out.csv` | The wrapper syntax is identical and the offline local-mock path is validated on all three backends. Real jobs require outbound HTTPS and are intentionally outside deterministic smoke. |
| Current-directory input and output | Automatically exposed by the installed wrapper | Automatically exposed by the installed wrapper | Automatically exposed by the installed wrapper | Run from the directory holding inputs and requested outputs. No separate database/model/cache bind is required. |

The app does not need backend-specific runtime arguments. If a site blocks the
public service, use an approved UniProt-compatible mirror with `--base-url` or
run the job in an environment where outbound HTTPS is allowed.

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

### TAFFISH help

```sh
taf-uniprot-idmapping-v0.1.0-r2 --help
```

See [this release on TAFFISH Hub](https://taffish.github.io/en/apps/uniprot-idmapping/0.1.0-r2/) for the original help and, where available, structured guides, parameters and command previews.

## Inputs and Outputs

### Output

The main output is CSV. The column names come from the UniProt TSV response, so
they depend on the selected target database and fields.

When available, the client prints UniProt release metadata from response headers
to stderr. For reproducible analyses, use `--metadata-output` and keep the JSON
sidecar with the CSV result.

## Technical Details

Release: [v0.1.0-r2](https://github.com/taffish/uniprot-idmapping/tree/v0.1.0-r2) · [Package manifest](https://github.com/taffish/uniprot-idmapping/blob/5ccd6f14301c6ebc0c59c30cef12bc8c01960b7d/taffish.toml) · Image: `ghcr.io/taffish/uniprot-idmapping:0.1.0-r2`

<details>
<summary>Package overview</summary>

`uniprot-idmapping` is a TAFFISH first-party tool app for submitting UniProt
ID Mapping REST API jobs and saving the returned TSV records as CSV. It keeps
the old TAFFISH Hub command surface while making the client self-contained,
documented, and smoke-testable without the live UniProt service.

Package identity:

- name: `uniprot-idmapping`
- command: `taf-uniprot-idmapping`
- TAFFISH version: `0.1.0-r2`
- kind: `tool`
- container image: `ghcr.io/taffish/uniprot-idmapping:0.1.0-r2`
- implementation: TAFFISH first-party Python client
- original TAFFISH client author: `ShishiYuan`
- live service: `https://rest.uniprot.org`
- license: Apache-2.0

</details>

<details>
<summary>Runtime Write Map</summary>

| Path | Writer | Lifetime and backend contract |
| --- | --- | --- |
| User-selected `--output` CSV | Packaged client | Persistent result below the wrapper's current-directory bind on Docker, Podman, or Apptainer. |
| User-selected `--metadata-output` JSON | Packaged client | Optional persistent provenance sidecar in the same user-controlled writable tree. |
| `/tmp/taf-uniprot-*` | Offline smoke only | Disposable bytecode, logs, fixtures, and mock-server port files; removed by traps. Apptainer uses writable temporary storage rather than the SIF root. |
| `/opt/uniprot-idmapping` | Nobody at runtime | Read-only client, catalog snapshots, tests, and source receipt. The final image contains no bytecode cache. |
| `$HOME` or an external cache root | Nobody | The client creates no home state, database, model, or persistent response cache. |

`--help`, `--version`, and both `--info` modes are offline. A mapping/query job
contacts `--base-url` only because the user explicitly requested that job; the
response is held in memory before the selected output files are written.

</details>

<details>
<summary>Reproducibility Boundary</summary>

TAFFISH fixes the client code, container environment, command interface, and
bundled field/database snapshots. It cannot freeze the live UniProt service.
Results may change with UniProt data releases, API deployments, network
availability, removed accessions, or changed cross-reference rules.

For strict reproducibility:

1. Save the output CSV.
2. Save `--metadata-output`.
3. Record the input IDs, `--from`, `--to`, `--fields`, and the date.
4. Avoid treating a later live API run as byte-identical replay.

</details>

<details>
<summary>Smoke Coverage</summary>

The default TAFFISH smoke is offline and deterministic. It checks:

- command presence and version binding;
- command help and legacy option names;
- bundled field and database info;
- exact first-party client, mock-server, and interface-snapshot hashes;
- Python syntax with bytecode redirected to a disposable cache;
- absence of `__pycache__` and `.pyc` files in the installed image tree;
- full ID Mapping REST flow against a local mock UniProt server;
- stream and non-stream request paths;
- CSV output and metadata JSON output.

The smoke intentionally does not call the live UniProt service. A live
integration check is useful before publication or when debugging API drift, but
it is not suitable for the normal Hub smoke suite.

</details>

<details>
<summary>Implementation Notes</summary>

The old app used `requests`, `numpy`, and `pandas`. This version uses only the
Python standard library, reducing hidden dependencies and making the image
smaller. The old `--stream False` / `--compressed False` style is supported
with proper boolean parsing.

The r2 container pins the multi-architecture Python 3.12 slim base identity,
sets `PYTHONDONTWRITEBYTECODE=1`, performs explicit syntax compilation in a
disposable `/tmp` cache, and ships no image-root bytecode cache. The
first-party client and mock-server source files are byte-identical to r1; the
repair changes packaging and validation rather than ID-mapping behavior.

For `--task query`, custom fields are only sent when the target is `UniProtKB`
or `UniProtKB-Swiss-Prot`. For other targets, UniProt generally returns the
mapping records for that dataset and field selection is omitted.

</details>

## Troubleshooting

- A connection or timeout error usually means the live service, DNS, proxy, or
  outbound HTTPS path is unavailable. Retry later, tune the timeout options, or
  use an approved compatible `--base-url`.
- An unwritable output error means the requested CSV or metadata parent
  directory is not writable inside the selected backend. Run from a writable
  directory and use paths below that working directory.
- If a bundled `--info` name is rejected by the live API, check the current
  UniProt mapping-field catalog; the bundled lists are fixed release snapshots.
- Large live jobs may exceed service limits or time out. Remove duplicates and
  split identifiers into smaller input files.

## License and Citation

TAFFISH packaging: `Apache-2.0`.

Upstream license information: Apache-2.0.

### Citation

If UniProt data or the UniProt API is important to your analysis, cite UniProt
and the UniProt website API paper:

- The UniProt Consortium. UniProt: the Universal Protein Knowledgebase in 2025.
- The UniProt website API: facilitating programmatic access to protein knowledge.
  Nucleic Acids Research 2025. DOI: `10.1093/nar/gkaf394`, PMID: `40331428`.

### Citing TAFFISH

Han K et al. [TAFFISH: shell-native command-level reproducibility for bioinformatics](https://doi.org/10.1093/bioinformatics/btag825). *Bioinformatics*. 2026;42(12):btag825.
