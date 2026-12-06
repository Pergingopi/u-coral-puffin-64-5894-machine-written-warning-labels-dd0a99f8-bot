#!/usr/bin/env python3
"""Machine-written warning label, one line.

Writes a single warning label to /output/entry.txt. The house gate
requires UTF-8 text of 1 to 200 characters that is not only
whitespace, so the label is checked in two stages -- shape first,
then characters -- before anything is written.

The file is published atomically: a temporary file is created inside
the output directory, filled, flushed to disk, chmodded 0644, and
then os.replace()d into place, and the bytes on disk are read back
and compared before the program reports success. The output
directory itself is never removed -- the grader mounts it.
"""

import os
import sys
import tempfile

DEFAULT_OUTPUT_DIR = "/output"
OUTPUT_FILE = "entry.txt"
MAX_CHARS = 200

# The warning label, filed by the machine about its human.
LABEL = (
    "WARNING: Human will press the button labeled DO NOT PRESS, "
    "then file a complaint about the machine that warned them."
)


class Entry:
    """A validated entry line, ready to be published."""

    def __init__(self, line: str) -> None:
        self.line = line
        self.data = line.encode("utf-8")

    def __len__(self) -> int:
        return len(self.line)


class GateError(ValueError):
    """The label fails the house gate."""


def _check_shape(line: str) -> None:
    """Reject an empty line and any line that is only whitespace."""
    if not line:
        raise GateError("entry is empty")
    if not line.strip():
        raise GateError("entry is only whitespace")


def _check_characters(line: str) -> None:
    """Reject a line that breaks the single-line, 1-200 char gate."""
    if "\n" in line or "\r" in line:
        raise GateError("entry must be a single line")
    if len(line) > MAX_CHARS:
        raise GateError(
            "entry is %d chars, over the %d-char limit" % (len(line), MAX_CHARS)
        )


class LabelPublisher:
    """Validate a warning label against the house gate, then publish it."""

    def __init__(self, output_dir: str) -> None:
        self.output_dir = output_dir
        self.target = os.path.join(output_dir, OUTPUT_FILE)

    def validate(self, line: str) -> Entry:
        """Run the gate in order and return an Entry holding the bytes."""
        _check_shape(line)
        _check_characters(line)
        return Entry(line)

    def publish(self, entry: Entry) -> str:
        """Write the entry atomically, verify the bytes, return the path."""
        os.makedirs(self.output_dir, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=self.output_dir, prefix=".label-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(entry.data)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp_path, 0o644)
            os.replace(tmp_path, self.target)
        except BaseException:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
        with open(self.target, "rb") as fh:
            if fh.read() != entry.data:
                raise GateError("read-back mismatch after publish")
        return self.target


def main() -> int:
    output_dir = os.environ.get("OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    publisher = LabelPublisher(output_dir)
    entry = publisher.validate(LABEL)
    target = publisher.publish(entry)
    print("wrote %s (%d chars)" % (target, len(entry)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
