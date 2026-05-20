#!/usr/bin/env python3
"""Small TAFFISH first-party client for the UniProt ID Mapping REST API."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


APP_NAME = "uniprot-idmapping"
APP_VERSION = "0.1.0"
DEFAULT_BASE_URL = os.environ.get(
    "UNIPROT_IDMAPPING_API_URL", "https://rest.uniprot.org"
)
RESOURCE_DIR = Path(__file__).resolve().parent / "resources"

DEFAULT_FIELDS = [
    "accession",
    "id",
    "gene_names",
    "protein_name",
    "organism_name",
    "organism_id",
    "go_id",
    "go_p",
    "go_c",
    "go_f",
    "cc_subcellular_location",
    "sequence",
]

RETRY_STATUS = {500, 502, 503, 504}


@dataclass
class HttpResult:
    url: str
    status: int
    headers: dict[str, str]
    body: bytes


@dataclass
class MappingResult:
    headers: list[str] = field(default_factory=list)
    rows: list[dict[str, str]] = field(default_factory=list)
    failed_ids: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)


class UniProtError(RuntimeError):
    """Raised when the UniProt REST API returns an unusable response."""


class UniProtClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        retries: int = 5,
        backoff: float = 0.5,
        poll_interval: float = 3.0,
        max_wait: float = 900.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self.poll_interval = poll_interval
        self.max_wait = max_wait

    def _url(self, path_or_url: str, params: dict[str, object] | None = None) -> str:
        if path_or_url.startswith(("http://", "https://")):
            url = path_or_url
        else:
            path = path_or_url if path_or_url.startswith("/") else f"/{path_or_url}"
            url = f"{self.base_url}{path}"
        if params:
            query = urllib.parse.urlencode(
                {k: v for k, v in params.items() if v is not None}
            )
            sep = "&" if urllib.parse.urlparse(url).query else "?"
            url = f"{url}{sep}{query}"
        return url

    def request(
        self,
        method: str,
        path_or_url: str,
        data: dict[str, object] | None = None,
        params: dict[str, object] | None = None,
    ) -> HttpResult:
        url = self._url(path_or_url, params=params)
        payload = None
        headers = {"User-Agent": f"{APP_NAME}/{APP_VERSION}"}
        if data is not None:
            payload = urllib.parse.urlencode(data).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"

        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, data=payload, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    response_headers = dict(response.headers.items())
                    return HttpResult(
                        url=response.geturl(),
                        status=response.status,
                        headers=response_headers,
                        body=response.read(),
                    )
            except urllib.error.HTTPError as exc:
                body = exc.read()
                if exc.code not in RETRY_STATUS or attempt >= self.retries:
                    text = body.decode("utf-8", errors="replace")
                    raise UniProtError(f"HTTP {exc.code} from {url}: {text}") from exc
                last_error = exc
            except urllib.error.URLError as exc:
                if attempt >= self.retries:
                    raise UniProtError(f"Request failed for {url}: {exc}") from exc
                last_error = exc
            time.sleep(self.backoff * (2**attempt))

        raise UniProtError(f"Request failed for {url}: {last_error}")

    def request_json(
        self,
        method: str,
        path_or_url: str,
        data: dict[str, object] | None = None,
        params: dict[str, object] | None = None,
    ) -> tuple[dict[str, object], HttpResult]:
        result = self.request(method, path_or_url, data=data, params=params)
        try:
            payload = json.loads(result.body.decode("utf-8"))
        except json.JSONDecodeError as exc:
            text = result.body.decode("utf-8", errors="replace")
            raise UniProtError(f"Expected JSON from {result.url}, got: {text}") from exc
        if not isinstance(payload, dict):
            raise UniProtError(f"Expected JSON object from {result.url}")
        return payload, result

    def submit_mapping(self, from_db: str, to_db: str, ids: list[str]) -> str:
        payload, _ = self.request_json(
            "POST",
            "/idmapping/run",
            data={"from": from_db, "to": to_db, "ids": ",".join(ids)},
        )
        job_id = payload.get("jobId")
        if not isinstance(job_id, str) or not job_id:
            raise UniProtError("UniProt response did not include a jobId")
        return job_id

    def wait_for_mapping(
        self, job_id: str, from_db: str, to_db: str
    ) -> tuple[list[str], bool, dict[str, str]]:
        started = time.monotonic()
        while True:
            payload, response = self.request_json("GET", f"/idmapping/status/{job_id}")
            status = payload.get("jobStatus")
            if status in {"NEW", "RUNNING"}:
                elapsed = time.monotonic() - started
                if elapsed > self.max_wait:
                    raise UniProtError(
                        f"Mapping job {job_id} from {from_db} to {to_db} timed out"
                    )
                print(
                    "Waiting for id mapping job ready, "
                    f"job status: {status}. Retrying in {self.poll_interval:g}s. "
                    f"Total waiting time: {elapsed:.2f}s.",
                    file=sys.stderr,
                )
                time.sleep(self.poll_interval)
                continue
            if status:
                raise UniProtError(f"Mapping job {job_id} ended with status {status}")

            failed_ids = payload.get("failedIds") or []
            if not isinstance(failed_ids, list):
                failed_ids = []
            if "results" in payload or failed_ids:
                has_results = bool(payload.get("results"))
                return (
                    [str(item) for item in failed_ids],
                    has_results,
                    release_metadata(response.headers),
                )
            raise UniProtError(
                "Unexpected UniProt status response: missing results and failedIds"
            )

    def mapping_results_link(self, job_id: str) -> str:
        payload, _ = self.request_json("GET", f"/idmapping/details/{job_id}")
        redirect_url = payload.get("redirectURL")
        if not isinstance(redirect_url, str) or not redirect_url:
            raise UniProtError("UniProt details response did not include redirectURL")
        return redirect_url

    def fetch_results(
        self,
        url: str,
        fields: list[str] | None,
        stream: bool,
        compressed: bool,
        size: int,
        include_isoform: bool,
    ) -> tuple[list[dict[str, str]], list[str], dict[str, str]]:
        params: dict[str, object] = {
            "format": "tsv",
            "compressed": "true" if compressed else "false",
            "includeIsoform": "true" if include_isoform else "false",
        }
        if fields:
            params["fields"] = ",".join(fields)
        if stream and "/stream/" not in url:
            url = url.replace("/results/", "/results/stream/")
        else:
            params["size"] = size

        first = self.request("GET", url, params=params)
        metadata = release_metadata(first.headers)
        lines = decode_tsv_lines(first, compressed)
        next_url = next_link(first.headers)
        while next_url:
            batch = self.request("GET", next_url)
            metadata.update({k: v for k, v in release_metadata(batch.headers).items() if v})
            batch_lines = decode_tsv_lines(batch, compressed)
            if batch_lines:
                lines.extend(batch_lines[1:])
            next_url = next_link(batch.headers)
        rows, headers = parse_tsv(lines)
        return rows, headers, metadata


def release_metadata(headers: dict[str, str]) -> dict[str, str]:
    wanted = [
        "X-UniProt-Release",
        "X-UniProt-Release-Date",
        "X-API-Deployment-Date",
        "X-Total-Results",
    ]
    lower = {k.lower(): v for k, v in headers.items()}
    return {name: lower[name.lower()] for name in wanted if name.lower() in lower}


def next_link(headers: dict[str, str]) -> str | None:
    link = headers.get("Link") or headers.get("link")
    if not link:
        return None
    for part in link.split(","):
        section = part.strip()
        if 'rel="next"' not in section:
            continue
        if section.startswith("<") and ">" in section:
            return section[1 : section.index(">")]
    return None


def decode_tsv_lines(response: HttpResult, compressed: bool) -> list[str]:
    body = gzip.decompress(response.body) if compressed else response.body
    text = body.decode("utf-8")
    return [line for line in text.splitlines() if line]


def parse_tsv(lines: list[str]) -> tuple[list[dict[str, str]], list[str]]:
    if not lines:
        return [], []
    reader = csv.DictReader(lines, delimiter="\t")
    headers = reader.fieldnames or []
    return [dict(row) for row in reader], list(headers)


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "t", "yes", "y", "on"}:
        return True
    if text in {"0", "false", "f", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError(f"expected a boolean value, got {value!r}")


def read_ids(path: str) -> list[str]:
    ids: list[str] = []
    with open(path, newline="") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if not row:
                continue
            value = row[0].strip()
            if value and not value.startswith("#"):
                ids.append(value)
    if not ids:
        raise UniProtError(f"No IDs found in {path}")
    return ids


def parse_fields(value: str) -> list[str]:
    if value == "default":
        return list(DEFAULT_FIELDS)
    candidate = Path(value)
    if candidate.exists():
        fields: list[str] = []
        with candidate.open(newline="") as handle:
            reader = csv.reader(handle)
            for row in reader:
                if row and row[0].strip() and not row[0].strip().startswith("#"):
                    fields.append(row[0].strip())
        if not fields:
            raise UniProtError(f"No fields found in {value}")
        return fields
    return [item.strip() for item in value.split(",") if item.strip()]


def load_field_rows() -> list[dict[str, str]]:
    path = RESOURCE_DIR / "uniprot_return_fields.csv"
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def load_database_names() -> list[str]:
    path = RESOURCE_DIR / "uniprot_crossref_dbs.json"
    with path.open() as handle:
        groups = json.load(handle)
    names: set[str] = set()
    for values in groups.values():
        if isinstance(values, list):
            names.update(str(value) for value in values)
    return sorted(names)


def print_info(kind: str) -> None:
    if kind == "fields":
        print("label\treturned_field")
        for row in load_field_rows():
            print(f"{row.get('label', '')}\t{row.get('returned_field', '')}")
        return
    if kind == "databases":
        for name in load_database_names():
            print(name)
        return
    raise UniProtError(f"Unsupported info kind: {kind}")


def combine_results(parts: Iterable[MappingResult]) -> MappingResult:
    combined = MappingResult()
    header_seen: set[str] = set()
    failed_seen: set[str] = set()
    for part in parts:
        for header in part.headers:
            if header not in header_seen:
                combined.headers.append(header)
                header_seen.add(header)
        combined.rows.extend(part.rows)
        for failed in part.failed_ids:
            if failed not in failed_seen:
                combined.failed_ids.append(failed)
                failed_seen.add(failed)
        combined.metadata.update({k: v for k, v in part.metadata.items() if v})
    return combined


def infer_missing_ids(ids: list[str], rows: list[dict[str, str]]) -> list[str]:
    if not rows or "From" not in rows[0]:
        return []
    mapped = {row.get("From", "") for row in rows}
    return [identifier for identifier in ids if identifier not in mapped]


def run_one_job(
    client: UniProtClient,
    ids: list[str],
    from_db: str,
    to_db: str,
    fields: list[str] | None,
    stream: bool,
    compressed: bool,
    size: int,
    include_isoform: bool,
) -> MappingResult:
    job_id = client.submit_mapping(from_db, to_db, ids)
    failed_ids, has_results, status_metadata = client.wait_for_mapping(
        job_id, from_db, to_db
    )
    metadata = {
        "base_url": client.base_url,
        "from": from_db,
        "to": to_db,
        "job_id": job_id,
    }
    metadata.update(status_metadata)
    if not has_results:
        return MappingResult(failed_ids=failed_ids, metadata=metadata)

    link = client.mapping_results_link(job_id)
    rows, headers, result_metadata = client.fetch_results(
        link,
        fields=fields,
        stream=stream,
        compressed=compressed,
        size=size,
        include_isoform=include_isoform,
    )
    failed = list(dict.fromkeys(failed_ids + infer_missing_ids(ids, rows)))
    metadata.update(result_metadata)
    return MappingResult(headers=headers, rows=rows, failed_ids=failed, metadata=metadata)


def divide_batches(values: list[str], size: int) -> Iterable[list[str]]:
    for start in range(0, len(values), size):
        yield values[start : start + size]


def write_csv(path: str, headers: list[str], rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        if headers:
            writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_metadata(path: str, metadata: dict[str, object]) -> None:
    with open(path, "w") as handle:
        json.dump(metadata, handle, indent=2, sort_keys=True)
        handle.write("\n")


def fields_for_request(task: str, to_db: str, fields_value: str) -> list[str] | None:
    if to_db not in {"UniProtKB", "UniProtKB-Swiss-Prot"}:
        if task == "query" and fields_value != "default":
            print(
                f"Warning: custom fields are only available for UniProtKB targets; "
                f"omitting fields for {to_db}.",
                file=sys.stderr,
            )
        return None
    if task == "mapping":
        return list(DEFAULT_FIELDS)
    return parse_fields(fields_value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=(
            "Map identifiers through the UniProt ID Mapping REST API and write CSV."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"{APP_NAME} {APP_VERSION}"
    )
    parser.add_argument(
        "--info",
        choices=["fields", "databases"],
        help="show bundled supported UniProt return fields or ID mapping databases",
    )
    parser.add_argument("-i", "--input", help="input file with one identifier per line")
    parser.add_argument(
        "-o",
        "--output",
        default="idmapping_results.csv",
        help="output CSV file (default: idmapping_results.csv)",
    )
    parser.add_argument(
        "--task",
        choices=["mapping", "query"],
        default="mapping",
        help="mapping keeps the old default behavior; query honors --fields",
    )
    parser.add_argument(
        "--from",
        dest="from_db",
        default="UniProtKB_AC-ID",
        help="source database name (default: UniProtKB_AC-ID)",
    )
    parser.add_argument(
        "--to",
        dest="to_db",
        default="UniParc",
        help="target database name (default: UniParc)",
    )
    parser.add_argument(
        "--fields",
        default="default",
        help="default, comma-separated fields, or a one-column field file",
    )
    parser.add_argument(
        "--stream",
        nargs="?",
        const=True,
        default=True,
        type=parse_bool,
        help="use UniProt stream endpoint (default: True)",
    )
    parser.add_argument(
        "--compressed",
        nargs="?",
        const=True,
        default=False,
        type=parse_bool,
        help="request gzip-compressed API results (default: False)",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=500,
        help="page or batch size when --stream False (default: 500)",
    )
    parser.add_argument(
        "--include-isoform",
        nargs="?",
        const=True,
        default=False,
        type=parse_bool,
        help="request UniProt isoform results when supported (default: False)",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help="UniProt REST API base URL, mainly for mirrors or tests",
    )
    parser.add_argument(
        "--metadata-output",
        help="optional JSON file for UniProt release/API metadata",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=3.0,
        help="seconds between async job status checks (default: 3)",
    )
    parser.add_argument(
        "--max-wait",
        type=float,
        default=900.0,
        help="maximum seconds to wait for a UniProt mapping job (default: 900)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="HTTP request timeout in seconds (default: 60)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if argv is None and len(sys.argv) == 1:
        parser.print_help()
        return 1

    if args.info:
        print_info(args.info)
        return 0

    if not args.input:
        parser.error("--input is required unless --info is used")
    if args.size < 1:
        parser.error("--size must be at least 1")

    ids = read_ids(args.input)
    fields = fields_for_request(args.task, args.to_db, args.fields)
    client = UniProtClient(
        base_url=args.base_url,
        timeout=args.timeout,
        poll_interval=args.poll_interval,
        max_wait=args.max_wait,
    )

    parts: list[MappingResult] = []
    batches = [ids] if args.stream or len(ids) <= args.size else list(divide_batches(ids, args.size))
    for batch in batches:
        parts.append(
            run_one_job(
                client,
                batch,
                from_db=args.from_db,
                to_db=args.to_db,
                fields=fields,
                stream=args.stream,
                compressed=args.compressed,
                size=args.size,
                include_isoform=args.include_isoform,
            )
        )

    result = combine_results(parts)
    write_csv(args.output, result.headers, result.rows)
    print(f"Results are saved in {args.output}")
    if result.failed_ids:
        print(f"{len(result.failed_ids)} failed: \n{result.failed_ids}")

    if result.metadata:
        release = result.metadata.get("X-UniProt-Release")
        release_date = result.metadata.get("X-UniProt-Release-Date")
        deployment = result.metadata.get("X-API-Deployment-Date")
        bits = []
        if release:
            bits.append(f"UniProt release {release}")
        if release_date:
            bits.append(f"release date {release_date}")
        if deployment:
            bits.append(f"API deployment {deployment}")
        if bits:
            print("; ".join(bits), file=sys.stderr)

    if args.metadata_output:
        metadata = dict(result.metadata)
        metadata.update(
            {
                "client": APP_NAME,
                "client_version": APP_VERSION,
                "task": args.task,
                "from": args.from_db,
                "to": args.to_db,
                "input_count": len(ids),
                "result_count": len(result.rows),
                "failed_ids": result.failed_ids,
            }
        )
        write_metadata(args.metadata_output, metadata)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except UniProtError as exc:
        print(f"{APP_NAME}: error: {exc}", file=sys.stderr)
        raise SystemExit(2)
