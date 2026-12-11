"""Atomic write with fsync and tmp cleanup."""

import os


_TMP_SUFFIX = ".tmp"


def _parent_fsync(dirpath: str) -> None:
    """Best-effort fsync the parent directory; ignore ENOENT / EINVAL."""
    try:
        fd = os.open(dirpath, 0)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def atomic_write(path: str, data: str | bytes) -> None:
    """Write *data* atomically to *path*.

    Writes to ``path + '.tmp'`` in the same directory, fsyncs the tmp file,
    then ``os.replace()`` onto *path*.  Finally fsynces the parent dir.

    On any exception before the rename the `.tmp` is removed so it is never
    visible as the final file.  Concurrent writers are safe because
    ``os.replace`` is atomic on POSIX.

    Text strings are encoded to UTF-8 *as-is* (no newline translation).
    Binary data passes through unmodified — byte-for-byte fidelity guaranteed.
    """
    dirpath = os.path.dirname(os.path.abspath(path))
    tmp_path = path + _TMP_SUFFIX

    # --- prepare payload + fsync tmp ---
    try:
        if isinstance(data, str):
            encoded = data.encode("utf-8")
        else:
            encoded = data

        fh = open(tmp_path, "wb")
        try:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fh.close()

        # --- atomic rename ---
        os.replace(tmp_path, path)

        # --- best-effort parent fsync ---
        _parent_fsync(dirpath)
    except BaseException:
        # Cleanup
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def discard_tmp(directory: str) -> int:
    """Remove all ``*.tmp`` files under *directory*.

    Returns the count of files removed.
    """
    count = 0
    try:
        entries = list(os.scandir(directory))
    except OSError:
        return 0

    for entry in entries:
        if entry.is_file(follow_symlinks=False) and entry.name.endswith(_TMP_SUFFIX):
            try:
                os.unlink(entry.path)
                count += 1
            except OSError:
                pass

    return count
