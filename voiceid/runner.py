"""Quiet, isolated entry point used by generated schedules."""
from pathlib import Path
import sys


def main():
    if not sys.flags.isolated or len(sys.argv) != 3:
        return 1
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    try:
        from voiceid.schedule import execute
        return 0 if execute(Path(sys.argv[1]), sys.argv[2]) else 1
    except Exception:
        # Keep private data and tracebacks out of scheduler logs and email.
        return 1


if __name__ == '__main__':
    sys.exit(main())
