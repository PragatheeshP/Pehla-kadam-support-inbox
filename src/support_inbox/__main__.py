"""Allow `python -m support_inbox`."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
