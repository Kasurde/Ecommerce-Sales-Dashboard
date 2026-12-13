"""
Run the whole pipeline end to end:
  1. generate raw data   (src/generate_data.py)
  2. clean it            (src/clean_data.py)
  3. load into SQLite    (src/build_database.py)
  4. SQL analysis        (src/analysis.py)
  5. HTML dashboard      (src/build_html_dashboard.py)
  6. Dashboard preview   (src/build_dashboard_image.py)

Then explore interactively with:  streamlit run src/dashboard.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    "src/generate_data.py",
    "src/clean_data.py",
    "src/build_database.py",
    "src/analysis.py",
    "src/build_html_dashboard.py",
    "src/build_dashboard_image.py",
]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n{'='*60}\nRunning {step}\n{'='*60}")
        subprocess.run([sys.executable, str(ROOT / step)], check=True)
    print("\nDone. Open outputs/dashboard.html, or run: streamlit run src/dashboard.py")
