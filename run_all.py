import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ["03_build_panel.py"],
    ["04_lp_main.py"],
    ["05_placebo.py", "main"],
    ["05_placebo.py", "six"],
    ["05_placebo.py", "high_conc"],
    ["06_robustness.py"],
    ["07_pretrend_surprise.py"],
    ["08_asymmetric.py"],
    ["09_stress_test.py"],
    ["10_lcr.py"],
]
for step in STEPS:
    print(f"\n==================== {' '.join(step)} ====================", flush=True)
    subprocess.run([sys.executable, str(ROOT / "code" / step[0]), *step[1:]], cwd=ROOT, check=True)
print("\n全部完成,結果在 output/")
