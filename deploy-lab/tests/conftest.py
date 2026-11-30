import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

if not (ROOT / "app" / "model.joblib").exists():
    subprocess.run([sys.executable, str(ROOT / "train.py")], check=True)
