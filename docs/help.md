taf-uniprot-idmapping 0.1.0-r1

TAFFISH first-party client for UniProt ID Mapping REST API jobs.
Original TAFFISH client author: ShishiYuan.

Usage:
  taf-uniprot-idmapping --input ids.txt --output out.csv [options]
  taf-uniprot-idmapping --info fields
  taf-uniprot-idmapping --info databases
  taf-uniprot-idmapping -- --help
  taf-uniprot-idmapping uniprot-idmapping --version

Wrapper options:
  -h, --help       Show this TAFFISH app help
  -v, --version    Show TAFFISH package version
  --compile        Print generated shell instead of running it
  --               Pass following option-leading arguments to the default command

Default upstream command:
  uniprot-idmapping

Common workflows:
  Map UniProt accessions to UniParc:
    taf-uniprot-idmapping \
      --input ids.txt \
      --output idmapping_results.csv \
      --from UniProtKB_AC-ID \
      --to UniParc

  Query UniProtKB annotations:
    taf-uniprot-idmapping \
      --input ids.txt \
      --output annotations.csv \
      --task query \
      --from UniProtKB_AC-ID \
      --to UniProtKB \
      --fields accession,id,gene_names,protein_name,organism_name

Legacy-compatible options:
  --info fields|databases
      Print bundled UniProt return-field or ID-mapping database names.
  -i, --input FILE
      Input file. The first CSV column is read; normally use one ID per line.
  -o, --output FILE
      Output CSV file. Default: idmapping_results.csv.
  --task mapping|query
      mapping keeps the old default behavior. query honors --fields.
  --from NAME
      Source database. Default: UniProtKB_AC-ID.
  --to NAME
      Target database. Default: UniParc.
  --fields SPEC
      default, a comma-separated field list, or a one-column field file.
      Custom fields are only sent for UniProtKB and UniProtKB-Swiss-Prot targets.
  --stream True|False
      Use the UniProt stream endpoint. Default: True.
  --compressed True|False
      Request gzip-compressed API results. Default: False.
  --size N
      Page or batch size when --stream False. Default: 500.

Additional options:
  --metadata-output FILE
      Write UniProt release/API metadata and failed IDs to JSON.
  --base-url URL
      UniProt-compatible REST API base URL. Default: https://rest.uniprot.org.
  --include-isoform True|False
      Request isoform results when supported. Default: False.
  --poll-interval N, --max-wait N, --timeout N
      Tune asynchronous job polling and HTTP request timeouts.

Command mode:
  taf-uniprot-idmapping uniprot-idmapping --version
  taf-uniprot-idmapping python3 --version

Platform:
  The image is pure Python and is built for linux/amd64 and linux/arm64.

Boundaries:
  This app fixes the client code and container environment, not the live UniProt
  service or database contents. Results can change with UniProt releases, API
  deployments, network availability, removed accessions, or mapping-rule changes.
  Keep the output CSV and --metadata-output JSON for reproducible analyses.

Upstream/service:
  First-party TAFFISH client version: 0.1.0.
  Live service: https://rest.uniprot.org.
  UniProt API documentation: https://www.uniprot.org/api-documentation/idmapping.
