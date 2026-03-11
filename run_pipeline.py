from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parent

scripts = [
    "src/data_sources/ingest_world_bank_indicators.py",
    "src/transform_indicators.py",
    "src/analyze_macro.py",
    "src/country_comparison_report.py",
    "src/insight_generator.py",
]

for script in scripts:
    print(f"\nRunning: {script}")
    result = subprocess.run([sys.executable, str(PROJECT_ROOT / script)])

    if result.returncode != 0:
        print(f"\nPipeline failed at: {script}")
        sys.exit(result.returncode)

print("\nPipeline completed successfully.")
