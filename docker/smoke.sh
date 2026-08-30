#!/bin/sh
set -eu

app_root=/opt/uniprot-idmapping
log_lines=40

show_failure() {
    label=$1
    status=$2
    logfile=$3
    printf '%s smoke: %s failed (exit %s)\n' \
        'uniprot-idmapping' "$label" "$status" >&2
    if [ -s "$logfile" ]; then
        tail -n "$log_lines" "$logfile" >&2
    fi
    return 0
}

stage_source() (
    set -eu
    tmp=$(mktemp -d /tmp/taf-uniprot-source.XXXXXX)
    cleanup() {
        rm -rf "$tmp"
    }
    trap cleanup 0
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP

    receipt="$app_root/share/doc/uniprot-idmapping/source.txt"
    grep -Fx 'app_version=0.1.0' "$receipt" >/dev/null
    grep -Fx 'client_sha256=fd5641eb6853089ffbefd5fdceaad4e44fedd6009503be119788c63141dfb9b9' "$receipt" >/dev/null
    grep -Fx 'mock_server_sha256=e5121fc150d6d9357fa17be17c24a74a71792fb08b92c54992acf5e3fa2129b6' "$receipt" >/dev/null
    grep -Fx 'return_fields_sha256=17a8d495679ba3c80d0a76ca0308c90eca011fc59c2d69af7cb71b73d3cd1ee5' "$receipt" >/dev/null
    grep -Fx 'crossref_databases_sha256=72c9073fd774e7a0c463d83fe578199857eda054074d5cbcd979ca32485aa6a7' "$receipt" >/dev/null

    printf '%s  %s\n' \
        'fd5641eb6853089ffbefd5fdceaad4e44fedd6009503be119788c63141dfb9b9' \
        "$app_root/uniprot_idmapping.py" \
        'e5121fc150d6d9357fa17be17c24a74a71792fb08b92c54992acf5e3fa2129b6' \
        "$app_root/tests/mock_uniprot_server.py" \
        '17a8d495679ba3c80d0a76ca0308c90eca011fc59c2d69af7cb71b73d3cd1ee5' \
        "$app_root/resources/uniprot_return_fields.csv" \
        '72c9073fd774e7a0c463d83fe578199857eda054074d5cbcd979ca32485aa6a7' \
        "$app_root/resources/uniprot_crossref_dbs.json" \
        | sha256sum -c - >/dev/null

    test -z "$(find "$app_root" -type d -name __pycache__ -print -quit)"
    PYTHONPYCACHEPREFIX="$tmp/pycache" python3 -m py_compile \
        "$app_root/uniprot_idmapping.py" \
        "$app_root/tests/mock_uniprot_server.py"
    test -n "$(find "$tmp/pycache" -type f -name '*.pyc' -print -quit)"
    test -z "$(find "$app_root" -type d -name __pycache__ -print -quit)"
    printf '%s\n' 'uniprot-idmapping smoke: source passed'
)

stage_interface() (
    set -eu
    uniprot-idmapping --version \
        | grep -Fx 'uniprot-idmapping 0.1.0' >/dev/null
    uniprot-idmapping --help \
        | grep -F 'UniProt ID Mapping REST API' >/dev/null
    uniprot-idmapping --help | grep -F -- '--input' >/dev/null
    uniprot-idmapping --help | grep -F -- '--fields' >/dev/null
    uniprot-idmapping --info fields | grep -F 'accession' >/dev/null
    uniprot-idmapping --info fields | grep -F 'organism_name' >/dev/null
    uniprot-idmapping --info databases \
        | grep -Fx 'UniProtKB_AC-ID' >/dev/null
    uniprot-idmapping --info databases | grep -Fx 'UniParc' >/dev/null
    printf '%s\n' 'uniprot-idmapping smoke: interface passed'
)

run_api_case() (
    set -eu
    api_case=$1
    tmp=$(mktemp -d "/tmp/taf-uniprot-${api_case}.XXXXXX")
    portfile="$tmp/server.port"
    server_log="$tmp/server.log"
    client_log="$tmp/client.log"
    server_pid=

    stop_server() {
        if [ -n "$server_pid" ]; then
            kill "$server_pid" 2>/dev/null || true
            set +e
            wait "$server_pid" 2>/dev/null
            wait_status=$?
            set -e
            server_pid=
            case "$wait_status" in
                0|143) ;;
                *)
                    printf '%s\n' \
                        "uniprot-idmapping smoke: mock server exited ${wait_status}" >&2
                    tail -n "$log_lines" "$server_log" >&2 || true
                    return "$wait_status"
                    ;;
            esac
        fi
    }

    cleanup() {
        stop_server || true
        rm -rf "$tmp"
    }
    trap cleanup 0
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP

    python3 "$app_root/tests/mock_uniprot_server.py" "$portfile" \
        >"$server_log" 2>&1 &
    server_pid=$!
    i=0
    while [ ! -s "$portfile" ]; do
        if ! kill -0 "$server_pid" 2>/dev/null; then
            show_failure 'mock-server-start' 1 "$server_log"
            exit 1
        fi
        i=$((i + 1))
        if [ "$i" -gt 50 ]; then
            show_failure 'mock-server-readiness' 1 "$server_log"
            exit 1
        fi
        sleep 0.1
    done

    printf 'P00720\n' >"$tmp/ids.txt"
    base_url="http://127.0.0.1:$(cat "$portfile")"
    set +e
    if [ "$api_case" = query ]; then
        uniprot-idmapping \
            --base-url "$base_url" \
            --input "$tmp/ids.txt" \
            --output "$tmp/out.csv" \
            --task query \
            --from UniProtKB_AC-ID \
            --to UniProtKB \
            --fields accession,id,gene_names \
            --stream True \
            --metadata-output "$tmp/metadata.json" \
            >"$client_log" 2>&1
    else
        uniprot-idmapping \
            --base-url "$base_url" \
            --input "$tmp/ids.txt" \
            --output "$tmp/out.csv" \
            --task mapping \
            --from UniProtKB_AC-ID \
            --to UniProtKB \
            --stream False \
            --size 1 \
            >"$client_log" 2>&1
    fi
    client_status=$?
    set -e
    if [ "$client_status" -ne 0 ]; then
        show_failure "$api_case" "$client_status" "$client_log"
        exit "$client_status"
    fi

    test -s "$tmp/out.csv"
    grep -F 'P00720' "$tmp/out.csv" >/dev/null
    grep -F 'LYSC_CHICK' "$tmp/out.csv" >/dev/null
    if [ "$api_case" = query ]; then
        test -s "$tmp/metadata.json"
        grep -F 'TAF_MOCK' "$tmp/metadata.json" >/dev/null
        grep -F '"input_count": 1' "$tmp/metadata.json" >/dev/null
    fi
    stop_server
    printf '%s\n' "uniprot-idmapping smoke: ${api_case} passed"
)

stage_pid=
stage_log=

abort_stage() {
    signal_name=$1
    exit_status=$2
    if [ -n "$stage_pid" ]; then
        case "$signal_name" in
            INT) kill -INT "$stage_pid" 2>/dev/null || true ;;
            TERM) kill -TERM "$stage_pid" 2>/dev/null || true ;;
            HUP) kill -HUP "$stage_pid" 2>/dev/null || true ;;
        esac
        set +e
        wait "$stage_pid" 2>/dev/null
        set -e
        stage_pid=
    fi
    if [ -n "$stage_log" ]; then
        rm -f "$stage_log"
    fi
    trap - INT TERM HUP
    exit "$exit_status"
}

run_stage() {
    stage_name=$1
    shift
    stage_log=$(mktemp "/tmp/taf-uniprot-stage-${stage_name}.XXXXXX")
    (
        set -e
        "$@"
    ) >"$stage_log" 2>&1 &
    stage_pid=$!
    trap 'abort_stage INT 130' INT
    trap 'abort_stage TERM 143' TERM
    trap 'abort_stage HUP 129' HUP
    set +e
    wait "$stage_pid"
    stage_status=$?
    set -e
    stage_pid=
    trap - INT TERM HUP
    if [ "$stage_status" -ne 0 ]; then
        show_failure "$stage_name" "$stage_status" "$stage_log"
        rm -f "$stage_log"
        stage_log=
        return "$stage_status"
    fi
    cat "$stage_log"
    rm -f "$stage_log"
    stage_log=
}

case "${1:-all}" in
    source)
        test "$#" -eq 1
        run_stage source stage_source
        ;;
    interface)
        test "$#" -eq 1
        run_stage interface stage_interface
        ;;
    query)
        test "$#" -eq 1
        run_stage query run_api_case query
        ;;
    mapping)
        test "$#" -eq 1
        run_stage mapping run_api_case mapping
        ;;
    all)
        test "$#" -le 1
        run_stage source stage_source
        run_stage interface stage_interface
        run_stage query run_api_case query
        run_stage mapping run_api_case mapping
        ;;
    *)
        printf '%s\n' \
            'usage: uniprot-idmapping-smoke [source|interface|query|mapping|all]' >&2
        exit 2
        ;;
esac
