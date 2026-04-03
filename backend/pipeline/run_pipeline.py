from __future__ import annotations

import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, ROOT_DIR)

from src.ingestion.ingest_fred import run_ingestion_fred
from src.ingestion.ingest_imf import run_ingestion_imf
from src.ingestion.ingest_world_bank import run_ingestion
from src.quality.expectations import run_quality_checks
from src.staging.stage_fred import run_staging_fred
from src.staging.stage_imf import run_staging_imf
from src.staging.stage_world_bank import run_staging
from src.utils.logger import get_logger
from src.warehouse.load_facts import run_warehouse_load
from src.warehouse.seed_dims import run_seed


logger = get_logger(__name__)


def run() -> None:
    logger.info("GEDW pipeline starting")
    run_seed()

    run_ingestion()
    run_staging()

    run_ingestion_imf()
    run_staging_imf()

    run_ingestion_fred()
    run_staging_fred()

    quality_passed = run_quality_checks()
    if not quality_passed:
        logger.warning("Quality checks failed — warehouse load proceeding with caution")

    run_warehouse_load()

    logger.info("Pipeline complete")


if __name__ == "__main__":
    run()
