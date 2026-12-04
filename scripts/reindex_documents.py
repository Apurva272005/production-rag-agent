"""Queue PDF reindexing from the original bytes. Dry run by default."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import SessionLocal
from main import STORAGE_DIR
from models_db import DocumentRecord, DocumentVersion
from data_loader import EMBEDDING_VERSION
from rag_index import queue_version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Queue eligible documents for the running index worker")
    parser.add_argument("--source", help="Only consider this document identifier")
    args = parser.parse_args()
    root = Path(STORAGE_DIR).resolve()
    eligible = missing = 0
    with SessionLocal() as db:
        documents = db.query(DocumentRecord)
        if args.source:
            documents = documents.filter(DocumentRecord.source_id == args.source)
        for record in documents.all():
            version = db.get(DocumentVersion, record.active_version_id) if record.active_version_id else None
            if version and version.embedding_model == EMBEDDING_VERSION:
                continue
            path = Path(record.file_path or root / f"{record.source_id}.pdf").resolve()
            if root not in path.parents or not path.is_file():
                missing += 1
                print(f"Missing PDF: {record.source_id}")
                continue
            eligible += 1
            if args.apply:
                queue_version(db, root, record.source_id, record.file_name, path.read_bytes(), record.uploaded_by,
                              record.visibility, record.department, record.owner_id, rebuild=True)
    print(f"{'Queued' if args.apply else 'Eligible'}: {eligible}; missing PDFs: {missing}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
