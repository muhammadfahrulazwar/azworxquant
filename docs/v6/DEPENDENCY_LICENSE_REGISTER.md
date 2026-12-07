# Register dependensi dan lisensi V6.1

- NautilusTrader 1.231.0 dan RC10 menggunakan LGPL-3.0. Wheel dipakai di venv terpisah. Distribusi biner dan kewajiban library native memerlukan tinjauan.
- SQLite memakai lisensi public domain menurut upstream. Versi pustaka runtime CPython 3.12 lokal ialah 3.53.1. Versi SQLite di platform lain mengikuti build CPython.
- Smart Money Concepts memakai MIT menurut lisensi pada checkout. Perbandingan FVG dijalankan dari checkout referensi. Runtime mengimplementasikan definisi kausal sendiri.
- Dependensi wheel, hash SHA-256 yang dicocokkan ke PyPI, lisensi metadata, cakupan lingkungan dan temuan OSV dicatat dalam [SBOM CycloneDX](MISSION_02_SBOM.cdx.json). Metadata wheel tidak mencakup audit penuh komponen native atau attestation.
- `fsspec==2026.2.0` diwajibkan oleh Nautilus 1.231.0 dan terkena CVE-2026-104851. OSV mencatat versi perbaikan 2026.6.0. RC10 tidak mendeklarasikan fsspec. Tidak ada override dependency. [Advisory](https://github.com/advisories/GHSA-27vj-qcqg-25rc)
- Hak model/dataset berbeda dari lisensi kode. Tidak ada bobot atau data pasar historis yang diadopsi. [Inventaris](OPEN_SOURCE_COMPONENT_INVENTORY.md)
