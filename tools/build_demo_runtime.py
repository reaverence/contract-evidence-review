"""Build the reproducible local runtime used by the portfolio demo."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from build_semantic_index import build_index
from ingest_sources import ingest_directory

DEFAULT_RUNTIME_DIR = Path("data/runtime/demo")
DEFAULT_MODEL_CACHE_DIR = Path("data/runtime/pdpc-embedding-cache")


def _project_root() -> Path:
    """Return the repository root containing this tools directory."""
    return Path(__file__).resolve().parents[1]


def _source_files(root: Path) -> tuple[Path, ...]:
    """Return the explicitly allow-listed demo inputs."""
    return (
        root / "data" / "fixtures" / "vendor_contract.json",
        root / "data" / "fixtures" / "synthetic_requirement.json",
        root / "data" / "demo" / "demo_protection_contract.json",
        root
        / "data"
        / "approved"
        / "sources"
        / "sg-pdpc-key-concepts-2021"
        / "source.json",
    )


def _reset_runtime(runtime_dir: Path, root: Path) -> None:
    """Remove only the known demo runtime directory after an explicit rebuild request."""
    expected = (root / DEFAULT_RUNTIME_DIR).resolve()
    if runtime_dir.resolve() != expected:
        raise ValueError("--rebuild is limited to the default data/runtime/demo directory")
    if runtime_dir.exists():
        shutil.rmtree(runtime_dir)


def build_demo_runtime(
    runtime_dir: Path = DEFAULT_RUNTIME_DIR,
    model_cache_dir: Path = DEFAULT_MODEL_CACHE_DIR,
    rebuild: bool = False,
) -> dict[str, object]:
    """Create the SQLite registry and Chroma index for the local demo."""
    root = _project_root()
    runtime_dir = (root / runtime_dir).resolve()
    model_cache_dir = (root / model_cache_dir).resolve()
    if runtime_dir.exists() and any(runtime_dir.iterdir()):
        if not rebuild:
            raise FileExistsError(
                f"demo runtime already exists: {runtime_dir}; rerun with --rebuild to replace it"
            )
        _reset_runtime(runtime_dir, root)

    input_dir = runtime_dir / "input"
    database_path = runtime_dir / "sources.sqlite3"
    manifest_path = runtime_dir / "source-manifest.json"
    index_dir = runtime_dir / "chroma"
    input_dir.mkdir(parents=True, exist_ok=True)
    for source_file in _source_files(root):
        if not source_file.is_file():
            raise FileNotFoundError(f"demo source is missing: {source_file}")
        shutil.copy2(source_file, input_dir / source_file.name)

    entries = ingest_directory(input_dir, database_path, manifest_path)
    passage_count = build_index(
        database_path,
        index_dir,
        model_cache_dir=model_cache_dir,
    )
    return {
        "runtime_dir": str(runtime_dir),
        "database": str(database_path),
        "manifest": str(manifest_path),
        "index": str(index_dir),
        "sources": len(entries),
        "passages": passage_count,
    }


def main() -> int:
    """Build the demo runtime and print its paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-dir", type=Path, default=DEFAULT_RUNTIME_DIR)
    parser.add_argument("--model-cache-dir", type=Path, default=DEFAULT_MODEL_CACHE_DIR)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    try:
        result = build_demo_runtime(
            runtime_dir=args.runtime_dir,
            model_cache_dir=args.model_cache_dir,
            rebuild=args.rebuild,
        )
    except (FileExistsError, FileNotFoundError, OSError, ValueError) as error:
        print(f"demo runtime build failed: {error}")
        return 2
    print(f"built demo runtime with {result['sources']} sources and {result['passages']} passages")
    print(f"database: {result['database']}")
    print(f"index: {result['index']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
