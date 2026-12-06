"""Deployment shim — not part of the application.

The deployed Streamlit Cloud app was created with `app/main.py` as its main file, and that
setting cannot be edited in place. The app itself lives in frontend/main.py; this file just
runs it. Delete the app/ folder once the deployment points at frontend/main.py.
"""

import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / "frontend" / "main.py"), run_name="__main__")
