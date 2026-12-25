#!/usr/bin/env python3
"""Verify eBible.org archive signatures and signed SHA-256 member manifests.

Only metadata is written to the report. The ZIP and its Scripture wording stay in
the caller's ephemeral workspace. The signer key is pinned by full fingerprint;
the key embedded in the ZIP is never trusted as the verification root.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

EXPECTED_SIGNER_FINGERPRINT = "54D714D76956DA6673DC1EEA5F62009D93505F26"
OFFICIAL_KEY_URL = "https://ebible.org/keys.asc"
SOURCE_IDS = {"engwebp", "eng-kjv"}
MAX_KEY_BYTES = 256 * 1024
MAX_SIGNATURE_BYTES = 512 * 1024
SHA256_LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")


class SignatureVerificationError(ValueError):
    """Raised when the source archive authenticity checks do not pass."""


def _safe_member_name(value: str) -> bool:
    if not value or "\x00" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and all(part not in {"", ".", ".."} for part in path.parts)


def parse_sha256_manifest(data: bytes) -> dict[str, str]:
    """Parse GNU sha256sum lines; reject malformed, unsafe or duplicate paths."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SignatureVerificationError("Signed checksum manifest is not UTF-8.") from exc

    entries: dict[str, str] = {}
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if line.startswith("#"):
            continue
        match = SHA256_LINE.fullmatch(line)
        if not match:
            raise SignatureVerificationError(
                f"Signed checksum manifest has an invalid line at {line_number}."
            )
        digest, name = match.groups()
        if not _safe_member_name(name):
            raise SignatureVerificationError(
                f"Signed checksum manifest contains an unsafe member path at line {line_number}."
            )
        if name in entries:
            raise SignatureVerificationError(
                f"Signed checksum manifest contains a duplicate path at line {line_number}."
            )
        entries[name] = digest.lower()

    if not entries:
        raise SignatureVerificationError("Signed checksum manifest is empty.")
    return entries


def verify_manifest_against_archive(
    archive_bytes: bytes, manifest_bytes: bytes, source_id: str
) -> dict[str, Any]:
    """Verify each signed checksum against ZIP bytes and require every USFM member."""
    if source_id not in SOURCE_IDS:
        raise SignatureVerificationError("Unsupported eBible source ID.")

    manifest = parse_sha256_manifest(manifest_bytes)
    try:
        archive = zipfile.ZipFile(__import__("io").BytesIO(archive_bytes))
    except Exception as exc:
        raise SignatureVerificationError("Source archive is not a readable ZIP.") from exc

    with archive:
        actual_files: dict[str, zipfile.ZipInfo] = {}
        for item in archive.infolist():
            name = item.filename
            if item.is_dir():
                continue
            if not _safe_member_name(name) or name in actual_files:
                raise SignatureVerificationError("Source archive has an unsafe or duplicate member name.")
            actual_files[name] = item

        for name, expected_hash in manifest.items():
            info = actual_files.get(name)
            if info is None:
                raise SignatureVerificationError("Signed manifest references a missing archive member.")
            digest = hashlib.sha256(archive.read(info)).hexdigest()
            if digest != expected_hash:
                raise SignatureVerificationError("A source archive member does not match its signed SHA-256.")

        usfm_names = {
            name for name in actual_files
            if PurePosixPath(name.lower()).suffix in {".usfm", ".sfm"}
        }
        signed_usfm_names = {
            name for name in manifest
            if PurePosixPath(name.lower()).suffix in {".usfm", ".sfm"}
        }
        missing = sorted(usfm_names - signed_usfm_names)
        if missing:
            raise SignatureVerificationError(
                f"Signed manifest omits {len(missing)} USFM source member(s)."
            )

    return {
        "archive_member_count": len(actual_files),
        "signed_member_count": len(manifest),
        "usfm_member_count": len(usfm_names),
        "signed_usfm_member_count": len(signed_usfm_names),
        "signature_coverage_complete": True,
    }


def download_official_key(url: str = OFFICIAL_KEY_URL) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"ebible.org", "www.ebible.org"}:
        raise SignatureVerificationError("Verification key must come from the official eBible.org HTTPS host.")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BibleStudyRepo-ArchiveVerifier/1.0", "Accept": "application/pgp-keys, application/pgp, */*"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            final = urllib.parse.urlparse(response.geturl())
            if final.scheme != "https" or final.hostname not in {"ebible.org", "www.ebible.org"}:
                raise SignatureVerificationError("Official key request redirected to an unexpected host.")
            data = response.read(MAX_KEY_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise SignatureVerificationError(
            f"Official eBible.org verification-key endpoint returned HTTP {exc.code}."
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SignatureVerificationError(
            f"Could not download the official eBible.org verification key ({type(exc).__name__})."
        ) from exc
    if not data or len(data) > MAX_KEY_BYTES:
        raise SignatureVerificationError("Official verification key is empty or exceeds the size limit.")
    return data


def _run_gpg(args: list[str], *, home: Path, status_fd: bool = False) -> subprocess.CompletedProcess[str]:
    command = ["gpg", "--homedir", str(home), "--batch", "--no-tty", "--no-options"]
    if status_fd:
        command.extend(["--status-fd", "1"])
    command.extend(args)
    try:
        result = subprocess.run(
            command,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
    except FileNotFoundError as exc:
        raise SignatureVerificationError("GnuPG is not installed on the source-audit runner.") from exc
    except subprocess.TimeoutExpired as exc:
        raise SignatureVerificationError("GnuPG timed out while checking the eBible signature.") from exc
    return result


def _key_fingerprints(output: str) -> set[str]:
    fingerprints: set[str] = set()
    for line in output.splitlines():
        fields = line.split(":")
        if len(fields) > 9 and fields[0] == "fpr":
            fingerprints.add(fields[9].upper())
    return fingerprints


def _valid_signer(status_output: str) -> bool:
    for line in status_output.splitlines():
        if not line.startswith("[GNUPG:] VALIDSIG "):
            continue
        fields = line.split()
        if len(fields) >= 3:
            signing_fingerprint = fields[2].upper()
            primary_fingerprint = fields[-1].upper()
            if (
                signing_fingerprint == EXPECTED_SIGNER_FINGERPRINT
                or primary_fingerprint == EXPECTED_SIGNER_FINGERPRINT
            ):
                return True
    return False


def verify_signed_archive(
    archive_path: Path,
    source_id: str,
    *,
    key_url: str = OFFICIAL_KEY_URL,
) -> dict[str, Any]:
    """Cryptographically verify the detached/clear-signed eBible checksum file."""
    if source_id not in SOURCE_IDS:
        raise SignatureVerificationError("Unsupported eBible source ID.")
    try:
        archive_bytes = archive_path.read_bytes()
    except OSError as exc:
        raise SignatureVerificationError("Could not read source archive.") from exc
    if not archive_bytes:
        raise SignatureVerificationError("Source archive is empty.")

    try:
        import io
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            names = set(archive.namelist())
            if "signature.txt.asc" not in names:
                raise SignatureVerificationError("Source archive does not contain signature.txt.asc.")
            signature = archive.read("signature.txt.asc")
    except zipfile.BadZipFile as exc:
        raise SignatureVerificationError("Source archive is not a valid ZIP file.") from exc
    if not signature or len(signature) > MAX_SIGNATURE_BYTES:
        raise SignatureVerificationError("Archive signature file is empty or exceeds the size limit.")

    key_bytes = download_official_key(key_url)
    archive_hash = hashlib.sha256(archive_bytes).hexdigest()
    signature_hash = hashlib.sha256(signature).hexdigest()
    key_hash = hashlib.sha256(key_bytes).hexdigest()

    with tempfile.TemporaryDirectory(prefix="ebible-gpg-") as directory:
        home = Path(directory)
        home.chmod(0o700)
        key_path = home / "official-ebible-key.asc"
        signature_path = home / "signature.txt.asc"
        manifest_path = home / "signed-sha256-manifest.txt"
        key_path.write_bytes(key_bytes)
        signature_path.write_bytes(signature)

        shown = _run_gpg(
            ["--with-colons", "--show-keys", str(key_path)],
            home=home,
        )
        if shown.returncode != 0:
            raise SignatureVerificationError("Official eBible.org public key could not be parsed.")
        fingerprints = _key_fingerprints(shown.stdout)
        if EXPECTED_SIGNER_FINGERPRINT not in fingerprints:
            raise SignatureVerificationError("Downloaded key does not contain the pinned eBible editors fingerprint.")

        imported = _run_gpg(["--import", str(key_path)], home=home)
        if imported.returncode != 0:
            raise SignatureVerificationError("GnuPG could not import the official eBible.org key.")

        verified = _run_gpg(
            ["--output", str(manifest_path), "--decrypt", str(signature_path)],
            home=home,
            status_fd=True,
        )
        if verified.returncode != 0 or not _valid_signer(verified.stdout):
            raise SignatureVerificationError("eBible archive signature did not verify with the pinned editors key.")
        if not manifest_path.is_file():
            raise SignatureVerificationError("Verified signature did not yield a checksum manifest.")
        manifest_bytes = manifest_path.read_bytes()

    counts = verify_manifest_against_archive(archive_bytes, manifest_bytes, source_id)
    return {
        "schema_version": 1,
        "source_id": source_id,
        "status": "verified",
        "archive_sha256": archive_hash,
        "signature_sha256": signature_hash,
        "official_key_url": key_url,
        "official_key_sha256": key_hash,
        "signer_fingerprint": EXPECTED_SIGNER_FINGERPRINT,
        "signed_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        **counts,
        "scripture_wording_included": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--source-id", choices=sorted(SOURCE_IDS), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--key-url", default=OFFICIAL_KEY_URL)
    args = parser.parse_args()

    try:
        report = verify_signed_archive(args.archive, args.source_id, key_url=args.key_url)
    except (SignatureVerificationError, OSError, ValueError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2))
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "valid": True,
        "source_id": report["source_id"],
        "status": report["status"],
        "signer_fingerprint": report["signer_fingerprint"],
        "signed_member_count": report["signed_member_count"],
        "signed_usfm_member_count": report["signed_usfm_member_count"],
        "archive_sha256": report["archive_sha256"],
        "report": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
