"""Allow `python -m grok_pulse` execution."""

from grok_pulse.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
