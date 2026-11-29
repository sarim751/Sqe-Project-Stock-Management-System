"""
Phase 24.2 — Reproducible Final Submission ZIP Packager & Clean-Extraction Verifier.

Creates Project_24I-3069_24I-3124_24I-3083_SE-5A.zip containing the complete Git
repository (including .git history and sqe-upstream-baseline tag), excludes .venv,
.env (secrets), caches, and temporary DB/log files, then extracts to a clean temp
directory to verify Git integrity and required deliverables.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ZIP_NAME = "Project_24I-3069_24I-3124_24I-3083_SE-5A.zip"
OUT_ZIP = REPO_ROOT / ZIP_NAME

EXCLUDE_DIRS = {
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "logs",
    ".scannerwork",
    "mutants",
}
EXCLUDE_FILES = {
    ".env",
    "db.sqlite3",
    ".coverage",
    ".mutmut-cache",
    ZIP_NAME,
    "Project_24I-3069_24I-3124_24I-3083_SE-5A.pdf",
}


def should_exclude(rel: Path) -> bool:
    for part in rel.parts:
        if part in EXCLUDE_DIRS:
            return True
    if rel.name in EXCLUDE_FILES or rel.suffix in {".pyc", ".sqlite3"}:
        return True
    return False


def build_and_verify_zip():
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    file_count = 0
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(REPO_ROOT.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(REPO_ROOT)
            if should_exclude(rel):
                continue
            zf.write(path, arcname=str(rel))
            file_count += 1

    print(f"[zip] Created {OUT_ZIP.name}: {file_count} files, {OUT_ZIP.stat().st_size / (1024*1024):.2f} MB")

    # Verify clean extraction + Git history preservation + zero secrets
    tmp_dir = Path(tempfile.mkdtemp(prefix="sqe_zip_verify_"))
    try:
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            zf.extractall(tmp_dir)

        assert not (tmp_dir / ".env").exists(), "SECURITY ERROR: .env leaked into ZIP!"
        assert (tmp_dir / ".git").is_dir(), "ERROR: .git directory missing!"
        assert (tmp_dir / "PROJECT_CONFIG").is_file()
        assert (tmp_dir / "PROJECT_STATUS.md").is_file()
        assert (tmp_dir / "RUBRIC_CHECKLIST.md").is_file()
        assert (tmp_dir / "AI_USE_RECORD.md").is_file()
        assert (tmp_dir / "tests" / "team" / "unit" / "test_mcc_mcdc.py").is_file()
        assert (tmp_dir / "openapi" / "openapi.yaml").is_file()
        assert (tmp_dir / "generators" / "test_data_generator" / "generator.py").is_file()
        assert (tmp_dir / ".github" / "workflows" / "sqe-ci.yml").is_file()

        tags = subprocess.check_output(["git", "tag"], cwd=str(tmp_dir), text=True).strip().splitlines()
        assert "sqe-upstream-baseline" in tags, f"Missing baseline tag! Found: {tags}"
        head = subprocess.check_output(["git", "log", "-1", "--oneline"], cwd=str(tmp_dir), text=True).strip()
        print(f"[zip] VERIFIED clean extraction: tags={tags} | HEAD={head} | .env absent")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    build_and_verify_zip()
