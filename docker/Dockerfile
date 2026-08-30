# syntax=docker/dockerfile:1.7

ARG PYTHON_IMAGE=python:3.12-slim-bookworm@sha256:0f5b26b9518d002b6173fd61daad821fa340635ebfec5bba471013f9ca114579
FROM ${PYTHON_IMAGE}

ARG APP_VERSION=0.1.0
ARG PYTHON_IMAGE

LABEL org.opencontainers.image.title="TAFFISH UniProt ID Mapping client" \
      org.opencontainers.image.description="First-party command-line client for UniProt ID Mapping REST API jobs" \
      org.opencontainers.image.source="https://github.com/taffish/uniprot-idmapping" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONNOUSERSITE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TAFFISH_ENV=TAFFISH \
    TAFFISH_NAME=uniprot-idmapping \
    TAFFISH_VERSION=${APP_VERSION} \
    TAFFISH_RELEASE=2

COPY docker/uniprot_idmapping.py /opt/uniprot-idmapping/uniprot_idmapping.py
COPY docker/resources /opt/uniprot-idmapping/resources
COPY docker/tests /opt/uniprot-idmapping/tests
COPY docker/smoke.sh /usr/local/bin/uniprot-idmapping-smoke

RUN set -eux; \
    chmod 0755 \
      /opt/uniprot-idmapping/uniprot_idmapping.py \
      /opt/uniprot-idmapping/tests/mock_uniprot_server.py \
      /usr/local/bin/uniprot-idmapping-smoke; \
    ln -s /opt/uniprot-idmapping/uniprot_idmapping.py \
      /usr/local/bin/uniprot-idmapping; \
    mkdir -p /opt/uniprot-idmapping/share/doc/uniprot-idmapping; \
    { \
      printf 'app_name=uniprot-idmapping\n'; \
      printf 'app_version=%s\n' "${APP_VERSION}"; \
      printf 'source_kind=TAFFISH first-party client\n'; \
      printf 'source_repository=https://github.com/taffish/uniprot-idmapping\n'; \
      printf 'client_sha256=fd5641eb6853089ffbefd5fdceaad4e44fedd6009503be119788c63141dfb9b9\n'; \
      printf 'mock_server_sha256=e5121fc150d6d9357fa17be17c24a74a71792fb08b92c54992acf5e3fa2129b6\n'; \
      printf 'return_fields_sha256=17a8d495679ba3c80d0a76ca0308c90eca011fc59c2d69af7cb71b73d3cd1ee5\n'; \
      printf 'crossref_databases_sha256=72c9073fd774e7a0c463d83fe578199857eda054074d5cbcd979ca32485aa6a7\n'; \
      printf 'resource_policy=small immutable interface snapshots; no runtime database or model download\n'; \
      printf 'service=https://rest.uniprot.org\n'; \
      printf 'base_image=%s\n' "${PYTHON_IMAGE}"; \
    } > /opt/uniprot-idmapping/share/doc/uniprot-idmapping/source.txt; \
    PYTHONPYCACHEPREFIX=/tmp/taf-uniprot-build-pycache \
      python3 -m py_compile \
        /opt/uniprot-idmapping/uniprot_idmapping.py \
        /opt/uniprot-idmapping/tests/mock_uniprot_server.py; \
    rm -rf /tmp/taf-uniprot-build-pycache; \
    find /opt/uniprot-idmapping -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete; \
    find /opt/uniprot-idmapping -depth -type d -name __pycache__ -exec rm -rf '{}' +; \
    chmod -R a+rX /opt/uniprot-idmapping; \
    uniprot-idmapping-smoke all; \
    test -z "$(find /opt/uniprot-idmapping -type d -name __pycache__ -print -quit)"; \
    rm -rf /tmp/taf-uniprot-* /root/.cache

WORKDIR /tmp
