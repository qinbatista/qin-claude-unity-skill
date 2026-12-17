"""Restore the most recent backup and pause automatic alignment until tools/install.py runs."""
import sys
from packlib import rollback, run

sys.exit(run(rollback))
