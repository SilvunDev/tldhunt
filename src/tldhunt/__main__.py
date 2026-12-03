"""Allow `python -m tldhunt`."""

import sys

from .cli import main

sys.exit(main())
