from __future__ import annotations

import io
import unittest
import zipfile

from tools.verify_ebible_archive_signature import (
    EXPECTED_SIGNER_FINGERPRINT,
    OFFICIAL_KEY_URL,
    SignatureVerificationError,
    _valid_signer,
    parse_sha256_manifest,
    verify_manifest_against_archive,
)

HASH_A = "a" * 64
HASH_B = "b" * 64


def make_archive() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("GEN.usfm", b"\\id GEN\\n\\c 1\\n\\v 1 text")
        archive.writestr("EXO.usfm", b"\\id EXO\\n\\c 1\\n\\v 1 text")
        archive.writestr("copr.htm", b"Public domain notice")
        archive.writestr("signature.txt.asc", b"signature")
    return buffer.getvalue()


class SignedChecksumManifestTests(unittest.TestCase):
    def test_parses_gnu_sha256sum_manifest(self) -> None:
        manifest = f"{HASH_A}  GEN.usfm\n{HASH_B} *nested/EXO.usfm\n".encode()
        self.assertEqual(
            parse_sha256_manifest(manifest),
            {"GEN.usfm": HASH_A, "nested/EXO.usfm": HASH_B},
        )

    def test_ignores_blank_and_comment_lines(self) -> None:
        manifest = f"# signed file inventory\n\n{HASH_A}  GEN.usfm\n".encode()
        self.assertEqual(parse_sha256_manifest(manifest), {"GEN.usfm": HASH_A})

    def test_rejects_invalid_digest_line(self) -> None:
        with self.assertRaises(SignatureVerificationError):
            parse_sha256_manifest(b"not-a-digest  GEN.usfm\n")

    def test_rejects_unsafe_member_path(self) -> None:
        with self.assertRaises(SignatureVerificationError):
            parse_sha256_manifest(f"{HASH_A}  ../GEN.usfm\n".encode())

    def test_rejects_duplicate_manifest_names(self) -> None:
        with self.assertRaises(SignatureVerificationError):
            parse_sha256_manifest(f"{HASH_A}  GEN.usfm\n{HASH_B}  GEN.usfm\n".encode())

    def test_rejects_empty_manifest(self) -> None:
        with self.assertRaises(SignatureVerificationError):
            parse_sha256_manifest(b"\n# empty\n")

    def test_checks_all_signed_member_hashes_and_usfm_coverage(self) -> None:
        archive = make_archive()
        gen = b"\\id GEN\\n\\c 1\\n\\v 1 text"
        exo = b"\\id EXO\\n\\c 1\\n\\v 1 text"
        copr = b"Public domain notice"
        manifest = (
            f"{__import__('hashlib').sha256(gen).hexdigest()}  GEN.usfm\n"
            f"{__import__('hashlib').sha256(exo).hexdigest()}  EXO.usfm\n"
            f"{__import__('hashlib').sha256(copr).hexdigest()}  copr.htm\n"
        ).encode()
        result = verify_manifest_against_archive(archive, manifest, "engwebp")
        self.assertEqual(result["archive_member_count"], 4)
        self.assertEqual(result["signed_member_count"], 3)
        self.assertEqual(result["usfm_member_count"], 2)
        self.assertEqual(result["signed_usfm_member_count"], 2)
        self.assertTrue(result["signature_coverage_complete"])

    def test_rejects_a_member_hash_mismatch(self) -> None:
        archive = make_archive()
        manifest = f"{HASH_A}  GEN.usfm\n{HASH_B}  EXO.usfm\n".encode()
        with self.assertRaises(SignatureVerificationError):
            verify_manifest_against_archive(archive, manifest, "engwebp")

    def test_requires_every_usfm_member_to_be_signed(self) -> None:
        archive = make_archive()
        gen = b"\\id GEN\\n\\c 1\\n\\v 1 text"
        manifest = f"{__import__('hashlib').sha256(gen).hexdigest()}  GEN.usfm\n".encode()
        with self.assertRaises(SignatureVerificationError):
            verify_manifest_against_archive(archive, manifest, "engwebp")

    def test_rejects_unsupported_source_id(self) -> None:
        with self.assertRaises(SignatureVerificationError):
            verify_manifest_against_archive(b"not a zip", b"x", "unknown")

    def test_uses_publisher_faq_key_endpoint(self) -> None:
        self.assertEqual(OFFICIAL_KEY_URL, "https://ebible.org/keys.asc")

    def test_accepts_only_pinned_primary_or_signing_fingerprint(self) -> None:
        self.assertTrue(_valid_signer(
            f"[GNUPG:] VALIDSIG {EXPECTED_SIGNER_FINGERPRINT} 20261226 1 0 4 0 1 8 00"
        ))
        self.assertTrue(_valid_signer(
            "[GNUPG:] VALIDSIG AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA "
            f"20261226 1 0 4 0 1 8 00 {EXPECTED_SIGNER_FINGERPRINT}"
        ))
        self.assertFalse(_valid_signer(
            "[GNUPG:] VALIDSIG AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA 20261226 1 0 4 0 1 8 00"
        ))


if __name__ == "__main__":
    unittest.main()
