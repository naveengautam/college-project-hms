from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

from . import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    os.environ.setdefault("FLASK_APP", "hms.wsgi")
    app.run(debug=True)
