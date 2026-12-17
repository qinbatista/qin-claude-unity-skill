"""Show whether the installation matches Qin Unity and this checkout, and the last daily check."""
import sys
from packlib import run, status

sys.exit(run(status))
