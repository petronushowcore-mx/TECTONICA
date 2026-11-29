"""Run Spectrum from a verified local Git snapshot and write a JSON receipt."""
import argparse
from hashlib import new as new_hash, sha256
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True

from deltae_stitch import BASE, FULL_COMMIT, spectrum_revisions
from tectonica import ROOT, ROOT_BOUND_LAYERS, Refusal, checked_layers, git, git_bytes


LOCAL_PROTOCOL = ("-c", "protocol.allow=never", "-c", "protocol.file.allow=always")


def require_clean_root(root):
    flags = git(root, "ls-files", "-v", "-z").split("\0")
    if any(row[:1].islower() or row.startswith("S ") for row in flags if row):
        raise Refusal("RELEASE_ROOT_INDEX_FLAGS")
    dirty = git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignored",
                "--ignore-submodules=none")
    if dirty:
        raise Refusal("RELEASE_ROOT_DIRTY: " + dirty.splitlines()[0])


def clone_at(source, target, revision):
    git(source, *LOCAL_PROTOCOL, "clone", "--quiet", "--depth=1", "--no-tags", "--no-checkout",
        "--no-recurse-submodules", "--origin", "origin", "--template=", "-c", "core.autocrlf=false",
        source.as_uri(), str(target))
    git(target, "-c", "core.hooksPath=" + str(target / ".git" / "hooks"),
        "checkout", "--quiet", "--detach", "--no-recurse-submodules", revision)


def source_inventory(root, revision):
    """Measure ordinary root files and confirm each matches its committed blob."""
    files = {}
    object_format = git(root, "rev-parse", "--show-object-format")
    for row in git_bytes(root, "ls-tree", "-rz", revision).split(b"\0"):
        if not row:
            continue
        metadata, raw_name = row.split(b"\t", 1)
        mode, kind, expected = metadata.split()
        if kind == b"commit":
            continue
        name = os.fsdecode(raw_name)
        path = root / name
        if mode not in (b"100644", b"100755") or not stat.S_ISREG(path.lstat().st_mode):
            raise Refusal("RELEASE_SOURCE_TYPE: " + name)
        body = path.read_bytes()
        blob = new_hash(object_format, b"blob " + str(len(body)).encode("ascii") + b"\0" + body)
        if blob.hexdigest() != expected.decode("ascii"):
            raise Refusal("RELEASE_SOURCE_BYTES: " + name)
        files[name] = sha256(body).hexdigest()
    return files


def layer_pins(selected):
    return {name: revision for name, (_, revision) in selected.items()}


def recorded_spectrum_revisions(root, layers):
    """The Spectrum commits the pinned Delta E source record names; each must be in HEAD's history."""
    try:
        named = spectrum_revisions(json.loads((layers["DeltaE"][0] / "sources.json").read_bytes()))
    except ValueError as error:
        raise Refusal("RELEASE_SOURCE_REVISION: " + str(error)) from error
    for commit in named:
        # A name such as HEAD is its own merge base; only a full commit id names one commit.
        if type(commit) is not str or not FULL_COMMIT.fullmatch(commit):
            raise Refusal("RELEASE_SOURCE_REVISION: " + str(commit) + " is not a full commit id")
        try:
            base = git(root, "merge-base", commit, "HEAD")
        except Refusal as error:
            raise Refusal("RELEASE_SOURCE_REVISION: " + commit + " is not in this checkout") from error
        if base != commit:
            raise Refusal("RELEASE_SOURCE_REVISION: " + commit + " is not an ancestor of HEAD")
    return named


def stage(root, snapshot, revision, layers, historical=None):
    """Clone HEAD shallowly, then fetch each historical commit whose blobs a layer reads."""
    clone_at(root, snapshot, revision)
    for commit in (BASE,) if historical is None else historical:
        git(snapshot, *LOCAL_PROTOCOL, "fetch", "--quiet", "--depth=1", "--no-tags",
            root.as_uri(), commit)
    git(snapshot, "remote", "remove", "origin")
    for name, (source, pin) in layers.items():
        if name not in ROOT_BOUND_LAYERS:
            clone_at(source, snapshot / source.relative_to(root), pin)


def run_release(root, receipt):
    root = root.resolve()
    try:
        # Only the parent is resolved: the final name must not exist in any form.
        parent = receipt.parent.resolve(strict=True)
    except (OSError, RuntimeError) as error:  # RuntimeError: a symlink loop on Python 3.10 and 3.11
        raise Refusal("RELEASE_RECEIPT_PATH: " + str(error)) from error
    receipt = parent / receipt.name
    # lexists also sees a dangling or looping link, which exists() reports as absent.
    if (receipt.is_relative_to(root) or not parent.is_dir() or receipt.name in ("", ".", "..")
            or os.path.lexists(receipt)):
        raise Refusal("RELEASE_RECEIPT_PATH: use a new file outside the checkout")
    selected = checked_layers(root)
    require_clean_root(root)
    historical = recorded_spectrum_revisions(root, selected)
    revision = git(root, "rev-parse", "HEAD")
    pins = layer_pins(selected)
    flags = ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
    environment = {key: value for key, value in os.environ.items()
                   if key.upper() not in {"PYTHONHOME", "PYTHONPATH", "PYTHONOPTIMIZE"}}
    environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONNOUSERSITE="1")

    with TemporaryDirectory(prefix="spectrum-release-") as temporary:
        snapshot = Path(temporary).resolve() / "checkout"
        stage(root, snapshot, revision, selected, historical)
        require_clean_root(snapshot)
        if git(snapshot, "rev-parse", "HEAD") != revision or layer_pins(checked_layers(snapshot)) != pins:
            raise Refusal("RELEASE_SNAPSHOT_PINS")
        files = source_inventory(snapshot, revision)
        command = ["-B", *flags, "tectonica.py"]
        result = subprocess.run([sys.executable, *command], cwd=snapshot, env=environment,
                                capture_output=True, check=False)
        # Preserve output even when post-run checks or receipt creation fail.
        sys.stdout.buffer.write(result.stdout)
        sys.stderr.buffer.write(result.stderr)
        require_clean_root(snapshot)
        if (git(snapshot, "rev-parse", "HEAD") != revision
                or layer_pins(checked_layers(snapshot)) != pins
                or source_inventory(snapshot, revision) != files):
            raise Refusal("RELEASE_SNAPSHOT_CHANGED")

    record = {
        "schema": "spectrum.release-run.v2",
        "spectrum_commit": revision,
        "historical_spectrum_commits": historical,
        "sources_sha256": files,
        "layer_pins": pins,
        "python_version": list(sys.version_info[:3]),
        "launcher_arguments": command,
        "exit_code": result.returncode,
        "stdout_sha256": sha256(result.stdout).hexdigest(),
        "stderr_sha256": sha256(result.stderr).hexdigest(),
    }
    body = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")
    publish_receipt(receipt, body)
    return result.returncode


def publish_receipt(receipt, body):
    """Write the receipt beside its path, then publish it with one link that never replaces.

    The temporary file has a short random name, created exclusively in the receipt's
    directory, so a long receipt name cannot stop the write; a draw equal to the receipt's
    own name in any letter case is drawn again, because a case-insensitive directory gives
    both spellings one entry. A file left by an earlier process stops the write only when a
    draw names it, as below. A file this
    call did not create is never touched: a draw that names one refuses instead, at odds
    of one in 2**64 for each file present under such a name. The final path appears only
    complete: os.link refuses an existing destination, and a process stopped before the
    link leaves at most the temporary file. The temporary file is removed after the link
    and after a failed write when that is possible; a removal that fails is named on
    stderr while stderr can be written, and it neither refuses a published receipt nor
    replaces the error of a failed write or a refused link.
    """
    while True:
        sibling = receipt.with_name(".%s.tmp" % secrets.token_hex(8))
        if sibling.name.casefold() != receipt.name.casefold():
            break
    handle = sibling.open("xb")  # exclusive: an existing file of that name refuses the write
    try:
        try:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        finally:
            handle.close()
        os.link(sibling, receipt)  # FileExistsError if a receipt is already there
    finally:
        try:
            sibling.unlink(missing_ok=True)
        except OSError as error:
            try:
                print("SPECTRUM RELEASE: sibling not removed: %s (%s)" % (sibling, error), file=sys.stderr)
            except (OSError, ValueError):
                pass  # the warning is advisory; the publication result stands


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True,
                        help="write a new receipt file outside the checkout")
    args = parser.parse_args(argv)
    try:
        return run_release(ROOT, args.receipt)
    except (Refusal, OSError, ValueError) as error:
        print("SPECTRUM RELEASE: REFUSED " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
