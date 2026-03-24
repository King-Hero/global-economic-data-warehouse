from __future__ import annotations


import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)

sys.path.insert(0, ROOT_DIR)

from src.utils.logger import get_logger


logger = get_logger(__name__)


def main() -> None:
    logger.info("GEDW pipeline starting")
    logger.info("Ingest stage not yet implemented")
    logger.info("Stage transformation stage not yet implemented")
    logger.info("Warehouse load stage not yet implemented")
    logger.info("GEDW pipeline complete")


if __name__ == "__main__":
    main()
