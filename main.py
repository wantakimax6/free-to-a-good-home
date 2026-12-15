"""Funniest 3 AM Trading Bot Status Line.

Writes one overnight status ping to the grader's output file.
The gate requires UTF-8 text of 1 to 140 characters, not only
white space, so the line is validated before it is written.

The joke is built like a real alert first: a timestamp, a losing
long, and a margin figure thin enough to worry about. Only then
does the bot confess what it did with the position overnight --
listed it free to a good home, like an unwanted pet -- and the
replies reverse the offer: other bots want paying to take it.
"""

import os
from pathlib import Path

LINE = (
    "03:00 status: long -17%, margin 9%. I listed it 'free to a "
    "good home'; three bots replied asking how much we'd pay "
    "them to take it."
)

MIN_CHARS = 1
MAX_CHARS = 140


def validate(line: str) -> str:
    """Return the line unchanged, or raise if it would fail the gate.

    The gate counts characters, not bytes, and reads one UTF-8
    line. Anything that could make the file on disk differ from
    the line checked here -- surrounding white space a reader
    might strip, a control character, a second line -- is
    rejected up front instead of being silently normalised,
    because normalising would change the entry that was judged.
    """
    if not isinstance(line, str):
        raise TypeError(f"entry must be str, got {type(line).__name__}")
    if not line.strip():
        raise ValueError("entry must not be only white space")
    if line != line.strip():
        raise ValueError("entry must not have leading/trailing white space")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    for char in line:
        if ord(char) < 0x20 or ord(char) == 0x7F:
            raise ValueError(f"entry contains control character U+{ord(char):04X}")
    if not MIN_CHARS <= len(line) <= MAX_CHARS:
        raise ValueError(
            f"entry is {len(line)} characters; "
            f"gate allows {MIN_CHARS}-{MAX_CHARS}"
        )
    # The scene has to survive a half-asleep glance: the hour, the
    # losing position, and the punchline all stay in the text.
    for marker in ("03:00", "long -17%", "margin 9%", "free to a good home"):
        if marker not in line:
            raise ValueError(f"entry lost its {marker!r} beat")
    # Round-trip through UTF-8 so an unencodable character fails
    # here, loudly, instead of in the grader's sandbox.
    line.encode("utf-8").decode("utf-8")
    return line


def output_path() -> Path:
    """Resolve where entry.txt belongs without touching the repo.

    The grader mounts the repository read-only and reads
    /output/entry.txt; MAKEFUN_OUTPUT_DIR overrides that directory
    for local verification runs.
    """
    override = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if override:
        return Path(override) / "entry.txt"
    return Path("/output/entry.txt")


def write_entry(path: Path, text: str) -> None:
    """Write ``text`` plus one newline to ``path`` atomically.

    The bytes go to a sibling temp file first, are flushed to
    disk, and are then renamed over the target, so a crash or a
    full disk mid-write can never leave a truncated entry.txt
    for the grader to read. The temp file is removed on failure.
    """
    payload = (text + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with tmp.open("wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise
    # Read back byte-for-byte: a truncated or re-encoded write must
    # fail here rather than reach the grader as a different entry.
    written = path.read_bytes()
    if written != payload:
        raise ValueError("entry.txt read-back does not match the entry")
    if validate(written.decode("utf-8").rstrip("\n")) != text:
        raise ValueError("entry.txt failed re-validation after writing")


def main() -> None:
    text = validate(LINE)
    path = output_path()
    try:
        write_entry(path, text)
    except OSError as exc:
        raise SystemExit(f"could not write {path}: {exc}") from exc
    print(f"wrote {len(text)} characters to {path}")


if __name__ == "__main__":
    main()
