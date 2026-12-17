"""Allow "python -m docflow" to work straight from a checkout."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
