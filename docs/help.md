uniprot-idmapping 0.1.0-r2

Purpose:
  Submit UniProt ID Mapping REST API jobs and save returned TSV records as CSV.
  The client is fixed by TAFFISH; live UniProt data and API responses are not.

Usage:
  taf-uniprot-idmapping -i ids.txt -o results.csv --from UniProtKB_AC-ID --to UniParc
  taf-uniprot-idmapping --info fields
  taf-uniprot-idmapping --info databases
  taf-uniprot-idmapping -- --help

Common tasks:
  Query selected UniProtKB fields:
    taf-uniprot-idmapping -i ids.txt -o annotations.csv --task query \
      --to UniProtKB --fields accession,id,gene_names,protein_name

  Use a compatible mirror or test endpoint:
    taf-uniprot-idmapping -i ids.txt -o results.csv \
      --base-url https://mirror.example.org

Required inputs:
  -i, --input FILE
      CSV or text input; the first column is read, normally one ID per line.
  Run from the directory containing input files so the wrapper exposes that
  working directory to the selected backend.

Common options:
  -o, --output FILE
      Output CSV. Default: idmapping_results.csv.
  --task mapping|query
      mapping keeps the default mapping behavior; query honors --fields.
  --from NAME, --to NAME
      Source and target database names. Defaults: UniProtKB_AC-ID and UniParc.
  --fields SPEC
      default, a comma-separated list, or a one-column field file.
  --stream True|False, --size N
      Stream results or request paged results of size N.
  --compressed True|False, --include-isoform True|False
      Control API result compression and optional isoform results.
  --metadata-output FILE
      Save UniProt release/API metadata and failed IDs as JSON.
  --poll-interval N, --max-wait N, --timeout N
      Tune job polling, total wait, and HTTP request timeout.

Key outputs:
  CSV from -o/--output; columns depend on the target database and fields.
  Optional JSON from --metadata-output with client and UniProt run metadata.

Backend-specific use:
  Live jobs require outbound HTTPS; no backend-specific mount or cache is used.
  Docker:
    TAFFISH_CONTAINER_BACKEND=docker taf-uniprot-idmapping -i ids.txt -o out.csv
  Podman:
    TAFFISH_CONTAINER_BACKEND=podman taf-uniprot-idmapping -i ids.txt -o out.csv
  Apptainer:
    TAFFISH_CONTAINER_BACKEND=apptainer taf-uniprot-idmapping -i ids.txt -o out.csv
  All three backends are validated with the offline local mock. If site policy
  blocks HTTPS, use an allowed compatible --base-url or run where HTTPS is allowed.

Immediate notes:
  --info fields and --info databases show fixed interface snapshots, not a
  downloaded UniProt database. This app has no local database/model cache.
  Live results can change; retain inputs, output CSV, metadata JSON, options,
  and run date for an auditable analysis.
  For very large jobs, split identifiers into smaller input files if the
  service rejects or times out the request.

More help:
  taf-uniprot-idmapping -- --help
  https://github.com/taffish/uniprot-idmapping
  https://www.uniprot.org/help/id_mapping_prog

Wrapper options:
  taf-uniprot-idmapping --help       Show this TAFFISH help.
  taf-uniprot-idmapping --version    Show TAFFISH wrapper version.
  taf-uniprot-idmapping --compile    Print the generated wrapper shell.
  taf-uniprot-idmapping -- --help    Show the packaged client help.
