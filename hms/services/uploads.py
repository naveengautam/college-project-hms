from __future__ import annotations

import os
from dataclasses import dataclass

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


@dataclass(frozen=True)
class StoredFile:
    rel_path: str


def save_upload(file: FileStorage, *, subdir: str, prefix: str) -> StoredFile:
    filename = secure_filename(file.filename or "")
    if not filename:
        raise ValueError("Missing filename")

    root = current_app.config["UPLOAD_FOLDER"]
    folder = os.path.join(root, subdir)
    os.makedirs(folder, exist_ok=True)

    name, ext = os.path.splitext(filename)
    safe = f"{prefix}{ext.lower()}"
    rel_path = os.path.join(subdir, safe).replace("\\", "/")
    abs_path = os.path.join(root, rel_path)
    file.save(abs_path)
    return StoredFile(rel_path=rel_path)
