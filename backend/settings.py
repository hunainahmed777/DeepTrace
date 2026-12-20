from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("DEEPTRACE_DATA", ROOT / "data")).resolve()
MODEL = ROOT / "models" / "gend.safetensors"
REV = "891ce014a0308386c4d7d25b3dcf436a22db5504"
DF_REV = "a0f2408b74048faf13b1a26e05be768789a2a29e"
MODES = ["Sequential", "Multiprocessing", "MPI Static", "MPI Dynamic", "CUDA GPU"]
