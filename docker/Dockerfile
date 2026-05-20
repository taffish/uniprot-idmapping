FROM python:3.12-slim-bookworm

ARG APP_VERSION=0.1.0

ENV PYTHONUNBUFFERED=1
ENV TAFFISH_ENV=TAFFISH
ENV TAFFISH_NAME=uniprot-idmapping

WORKDIR /root

COPY docker/uniprot_idmapping.py /opt/uniprot-idmapping/uniprot_idmapping.py
COPY docker/resources /opt/uniprot-idmapping/resources
COPY docker/tests /opt/uniprot-idmapping/tests

RUN set -eux; \
    ln -sf /opt/uniprot-idmapping/uniprot_idmapping.py /usr/local/bin/uniprot-idmapping; \
    chmod +x /opt/uniprot-idmapping/uniprot_idmapping.py; \
    chmod +x /opt/uniprot-idmapping/tests/mock_uniprot_server.py; \
    python3 -m py_compile \
      /opt/uniprot-idmapping/uniprot_idmapping.py \
      /opt/uniprot-idmapping/tests/mock_uniprot_server.py; \
    command -v uniprot-idmapping >/dev/null; \
    uniprot-idmapping --version | grep -Fx "uniprot-idmapping ${APP_VERSION}" >/dev/null; \
    uniprot-idmapping --help | grep -F "UniProt ID Mapping REST API" >/dev/null; \
    uniprot-idmapping --info fields | grep -F "$(printf 'Entry\taccession')" >/dev/null; \
    uniprot-idmapping --info databases | grep -Fx "UniProtKB_AC-ID" >/dev/null; \
    python3 --version >/dev/null

RUN set -eux; \
    portfile=/tmp/taf-uniprot-idmapping-port; \
    rm -f "${portfile}"; \
    python3 /opt/uniprot-idmapping/tests/mock_uniprot_server.py "${portfile}" & \
    server_pid="$!"; \
    i=0; \
    while [ ! -s "${portfile}" ]; do \
      i=$((i + 1)); \
      if [ "${i}" -gt 50 ]; then \
        kill "${server_pid}" 2>/dev/null || true; \
        exit 1; \
      fi; \
      sleep 0.1; \
    done; \
    mkdir -p /tmp/taf-uniprot-idmapping-check; \
    cd /tmp/taf-uniprot-idmapping-check; \
    printf 'P00720\n' > ids.txt; \
    uniprot-idmapping \
      --base-url "http://127.0.0.1:$(cat "${portfile}")" \
      --input ids.txt \
      --output out.csv \
      --task query \
      --from UniProtKB_AC-ID \
      --to UniProtKB \
      --fields accession,id,gene_names \
      --stream True \
      --metadata-output metadata.json; \
    kill "${server_pid}" 2>/dev/null || true; \
    wait "${server_pid}" 2>/dev/null || true; \
    test -s out.csv; \
    test -s metadata.json; \
    grep -F "P00720" out.csv >/dev/null; \
    grep -F "TAF_MOCK" metadata.json >/dev/null; \
    cd /; \
    rm -rf /tmp/taf-uniprot-idmapping-check "${portfile}"
