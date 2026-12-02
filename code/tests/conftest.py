import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

# A fresh checkout has no ignored tmp/ directory; pytest's basetemp needs its parent.
(Path(__file__).resolve().parents[2] / 'tmp').mkdir(exist_ok=True)
