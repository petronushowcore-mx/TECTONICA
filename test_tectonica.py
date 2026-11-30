"""Mocked launch-contract tests and one real local Git fsmonitor regression."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

THIRTEEN_LAYERS = ("XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV")
from unittest.mock import patch

import tectonica as app
import release_run


class Crown2EntryTests(unittest.TestCase):
    def check_refusal_before_crown2_imports(self, fixture, message):
        program = '''
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import crown2_stitch
import tectonica

fixture = sys.argv.pop()
if fixture == "pins":
    with patch.object(tectonica, "checked_layers", side_effect=tectonica.Refusal("fixture pin refusal")):
        status = crown2_stitch.main()
else:
    with TemporaryDirectory() as directory:
        deltae = Path(directory)
        (deltae / "sources.json").write_text("[]", encoding="utf-8")
        selected = {"DeltaE": (deltae, "d" * 40)}
        with patch.object(tectonica, "checked_layers", return_value=selected) as pins:
            status = crown2_stitch.main()
        pins.assert_called_once_with(crown2_stitch.ROOT)

print(",".join(sorted(name for name in sys.modules
                      if name == "layers.Crown2" or name.startswith("layers.Crown2."))))
raise SystemExit(status)
'''
        optimization = ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
        result = subprocess.run([sys.executable, "-B", *optimization, "-c", program, fixture], cwd=app.ROOT,
                                capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr.strip(), "Crown 2: " + message)
        self.assertEqual(result.stdout.strip(), "", "Crown 2 loaded before the source checks passed")

    def test_pin_refusal_precedes_crown2_imports(self):
        self.check_refusal_before_crown2_imports("pins", "fixture pin refusal")

    def test_retained_source_refusal_precedes_crown2_imports(self):
        self.check_refusal_before_crown2_imports("sources", "source binding population differs")


class GitFsmonitorTests(unittest.TestCase):
    def test_tracked_fsmonitor_dirty(self):
        """A silent fsmonitor hook must not hide a changed tracked README."""
        with tempfile.TemporaryDirectory(prefix="tectonica-fsmonitor-") as temporary:
            root = Path(temporary).resolve()
            environment = {key: value for key, value in os.environ.items()
                           if not key.upper().startswith("GIT_")}

            def setup_git(*args):
                result = subprocess.run(["git", "-c", "core.fsmonitor=false",
                                         "-C", str(root), *args],
                                        capture_output=True, env=environment)
                self.assertEqual(result.returncode, 0,
                                 "T_FSMONITOR_SETUP: " + result.stderr.decode("utf-8", errors="replace"))

            setup_git("init")
            setup_git("config", "core.hooksPath", ".git/hooks")
            setup_git("config", "commit.gpgsign", "false")
            readme = root / "README.md"
            readme.write_bytes(b"Original benign README.\n")
            setup_git("add", "--", "README.md")
            setup_git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "commit", "-m", "Local disposable regression fixture")
            hook = root / ".git/hooks/fsmonitor-watchman"
            hook.write_bytes(b"#!/bin/sh\nexit 0\n")
            hook.chmod(0o755)
            setup_git("config", "core.fsmonitor", ".git/hooks/fsmonitor-watchman")
            setup_git("config", "core.fsmonitorHookVersion", "1")
            status = ("status", "--porcelain=v1", "--untracked-files=all", "--ignored")
            warm = subprocess.run(["git", "-C", str(root), *status],
                                  capture_output=True, env=environment)
            self.assertEqual(warm.returncode, 0, "T_FSMONITOR_WARM")
            self.assertEqual(warm.stderr, b"", "T_FSMONITOR_WARM_STDERR")
            self.assertEqual(warm.stdout, b"", "T_FSMONITOR_CLEAN_WARM")
            self.assertEqual(app.git_bytes(root, *status), b"", "T_FSMONITOR_CLEAN")
            readme.write_bytes(b"Changed benign README with a different length.\n")
            self.assertEqual(app.git_bytes(root, *status), b" M README.md\n", "T_FSMONITOR_DIRTY")


class ReleaseReceiptTests(unittest.TestCase):
    def test_inventory_binds_exact_worktree_bytes_to_git(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-release-test-") as directory:
            root = Path(directory).resolve()
            app.git(root, "init", "--quiet", "--template=")
            source = root / "fixture.py"
            original = b"# recorded fixture\n"
            source.write_bytes(original)
            app.git(root, "add", "--", source.name)
            app.git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(root / ".git" / "hooks"),
                    "commit", "--quiet", "-m", "Record release fixture")
            revision = app.git(root, "rev-parse", "HEAD")
            self.assertEqual(release_run.source_inventory(root, revision),
                             {source.name: sha256(original).hexdigest()})

            source.write_bytes(b"# changed fixture\n")
            with self.assertRaisesRegex(app.Refusal, r"^RELEASE_SOURCE_BYTES: fixture\.py$"):
                release_run.source_inventory(root, revision)

    def test_stage_accepts_a_configured_clone_remote_name(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-clone-test-") as directory:
            parent = Path(directory).resolve()
            root, home, snapshot = (parent / name for name in ("source", "home", "snapshot"))
            root.mkdir()
            home.mkdir()
            (home / ".gitconfig").write_text("[clone]\n\tdefaultRemoteName = upstream\n",
                                             encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home),
                                         "XDG_CONFIG_HOME": str(home / ".config")}):
                self.assertEqual(app.git(root, "config", "--global", "--get",
                                         "clone.defaultRemoteName"), "upstream")
                app.git(root, "init", "--quiet", "--template=")
                app.git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "--quiet", "--allow-empty",
                        "-m", "Record snapshot fixture")
                revision = app.git(root, "rev-parse", "HEAD")
                with patch.object(release_run, "BASE", revision):
                    release_run.stage(root, snapshot, revision, {})
            self.assertEqual(app.git(snapshot, "rev-parse", "HEAD"), revision)
            self.assertEqual(app.git(snapshot, "remote"), "")

    def test_stage_keeps_the_distinct_historical_commit(self):
        """A blob reachable only from BASE must stay readable once the remote is removed."""
        with tempfile.TemporaryDirectory(prefix="tectonica-clone-test-") as directory:
            parent = Path(directory).resolve()
            root, snapshot = parent / "source", parent / "snapshot"
            root.mkdir()
            app.git(root, "init", "--quiet", "--template=")
            commit = ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(root / ".git" / "hooks"),
                      "commit", "--quiet", "-m")
            historical_file, release_file = root / "historical.txt", root / "release.txt"
            historical_body = b"historical-only fixture blob\n"
            historical_file.write_bytes(historical_body)
            app.git(root, "add", "--", historical_file.name)
            app.git(root, *commit, "Record historical fixture")
            historical = app.git(root, "rev-parse", "HEAD")
            # BASE is a tagged release; the clone itself fetches neither tags nor history.
            app.git(root, "-c", "tag.gpgSign=false", "tag", "historical-fixture", historical)
            app.git(root, "rm", "--quiet", "--", historical_file.name)
            release_file.write_bytes(b"release fixture blob\n")
            app.git(root, "add", "--", release_file.name)
            app.git(root, *commit, "Record release fixture")
            revision = app.git(root, "rev-parse", "HEAD")
            with patch.object(release_run, "BASE", historical):
                release_run.stage(root, snapshot, revision, {})
            self.assertNotEqual(historical, revision, "T_STAGE_DISTINCT_COMMITS")
            self.assertEqual(app.git(snapshot, "rev-parse", "HEAD"), revision, "T_STAGE_HEAD")
            self.assertEqual(app.git(snapshot, "remote"), "", "T_STAGE_REMOTE_REMOVED")
            self.assertEqual(app.git(snapshot, "ls-tree", "--name-only", "HEAD"), release_file.name,
                             "T_STAGE_RELEASE_TREE")
            try:
                staged = app.git_bytes(snapshot, "cat-file", "blob",
                                       historical + ":" + historical_file.name)
            except app.Refusal as error:
                self.fail("T_STAGE_HISTORICAL_BLOB: " + str(error))
            self.assertEqual(staged, historical_body, "T_STAGE_HISTORICAL_BLOB")

    def test_written_receipt_names_its_history_and_hashes_each_child_stream(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root, receipt = parent / "checkout", parent / "release.json"
            child_stdout, child_stderr = b"fixture stdout\n", b"fixture stderr, a different stream\n"
            child = subprocess.CompletedProcess([], 0, child_stdout, child_stderr)
            output = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n", write_through=True)
            errors = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n", write_through=True)
            historical = ["a" * 40, "b" * 40]
            with patch.multiple(release_run, ROOT=root, checked_layers=lambda _: {},
                                recorded_spectrum_revisions=lambda *_: historical,
                                require_clean_root=lambda _: None, git=lambda *_: "fixture-pin",
                                stage=lambda *_: None, source_inventory=lambda *_: {}), \
                    patch.object(release_run.subprocess, "run", return_value=child), \
                    redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(release_run.main(["--receipt", str(receipt)]), 0)
            record = json.loads(receipt.read_bytes())
            # The receipt names every historical commit the run staged, not the base alone.
            self.assertEqual(record.get("historical_spectrum_commits"), historical, "T_RECEIPT_HISTORICAL_COMMITS")
            # Distinct streams, so a digest taken from the other stream cannot match.
            self.assertNotEqual(sha256(child_stdout).hexdigest(), sha256(child_stderr).hexdigest(),
                                "T_RECEIPT_DISTINCT_STREAMS")
            self.assertEqual(record["stdout_sha256"], sha256(child_stdout).hexdigest(),
                             "T_RECEIPT_STDOUT_SHA256")
            self.assertEqual(record["stderr_sha256"], sha256(child_stderr).hexdigest(),
                             "T_RECEIPT_STDERR_SHA256")
            self.assertEqual(record["exit_code"], 0, "T_RECEIPT_EXIT_CODE")

    def test_receipt_write_refusal_preserves_both_child_streams(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root, receipt = parent / "checkout", parent / "release.json"
            child = subprocess.CompletedProcess([], 0, b"fixture stdout\n", b"fixture stderr\n")
            stdout, stderr = io.BytesIO(), io.BytesIO()
            output = io.TextIOWrapper(stdout, encoding="utf-8", newline="\n", write_through=True)
            errors = io.TextIOWrapper(stderr, encoding="utf-8", newline="\n", write_through=True)
            open_path = Path.open

            def refuse_receipt(path, mode="r", *args, **kwargs):
                # The receipt is written to a temporary file first; denying it denies the receipt.
                if path.parent == receipt.parent and path.suffix == ".tmp" and mode == "xb":
                    raise PermissionError("fixture receipt denied")
                return open_path(path, mode, *args, **kwargs)

            with patch.multiple(release_run, ROOT=root, checked_layers=lambda _: {}, recorded_spectrum_revisions=lambda *_: [],
                                require_clean_root=lambda _: None, git=lambda *_: "fixture-pin",
                                stage=lambda *_: None, source_inventory=lambda *_: {}), \
                    patch.object(release_run.subprocess, "run", return_value=child) as launch, \
                    patch.object(Path, "open", refuse_receipt), \
                    redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(release_run.main(["--receipt", str(receipt)]), 2, "T_RECEIPT_WRITE_REFUSED")
            launch.assert_called_once()
            self.assertEqual(stdout.getvalue(), child.stdout)
            self.assertEqual(stderr.getvalue(), child.stderr +
                             b"SPECTRUM RELEASE: REFUSED fixture receipt denied\n")
            self.assertFalse(receipt.exists())

    def test_failed_receipt_write_leaves_the_path_free(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root, receipt = parent / "checkout", parent / "release.json"
            child = subprocess.CompletedProcess([], 0, b"fixture stdout\n", b"fixture stderr\n")
            open_path = Path.open

            class FullVolume:
                """Write a prefix of the receipt, then fail as a full volume would."""
                def __init__(self, handle):
                    self.handle = handle

                def write(self, data):
                    self.handle.write(data[:7])
                    self.handle.flush()
                    raise OSError(28, "fixture volume full")

                def close(self):
                    self.handle.close()

            def full_volume(path, mode="r", *args, **kwargs):
                handle = open_path(path, mode, *args, **kwargs)
                return FullVolume(handle) if path.parent == parent and mode == "xb" else handle

            self.assertEqual(self.launch_release(root, receipt, child, full_volume), 2)
            self.assertFalse(receipt.exists(), "T_RECEIPT_PATH_FREED")
            self.assertEqual(sorted(p.name for p in parent.iterdir()), [], "T_RECEIPT_NO_SIBLING")
            self.assertEqual(self.launch_release(root, receipt, child, open_path), 0, "T_RECEIPT_RETRY_WRITES")
            self.assertEqual(json.loads(receipt.read_bytes())["exit_code"], 0, "T_RECEIPT_RETRY_WRITES")
            self.assertEqual(sorted(p.name for p in parent.iterdir()), [receipt.name], "T_RECEIPT_NO_SIBLING")

    @staticmethod
    def launch_release(root, receipt, child, opener):
        """Run release_run.main with the staging steps replaced and Path.open given by opener."""
        output = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n", write_through=True)
        errors = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n", write_through=True)
        with patch.multiple(release_run, ROOT=root, checked_layers=lambda _: {}, recorded_spectrum_revisions=lambda *_: [],
                            require_clean_root=lambda _: None, git=lambda *_: "fixture-pin",
                            stage=lambda *_: None, source_inventory=lambda *_: {}), \
                patch.object(release_run.subprocess, "run", return_value=child), \
                patch.object(Path, "open", opener), \
                redirect_stdout(output), redirect_stderr(errors):
            return release_run.main(["--receipt", str(receipt)])

    def test_interrupted_receipt_write_leaves_no_receipt(self):
        # A process that dies inside the write runs no cleanup. The final path must still be
        # absent; a retry at the same path takes a new temporary name, writes the receipt and
        # leaves the file of the dead process as it was.
        script = "\n".join((
            "import os, subprocess, sys",
            "from pathlib import Path",
            "from unittest.mock import patch",
            "import release_run",
            "receipt = Path(sys.argv[1])",
            "child = subprocess.CompletedProcess([], 0, b'fixture stdout', b'fixture stderr')",
            "open_path = Path.open",
            "class Killed:",
            "    def __init__(self, handle):",
            "        self.handle = handle",
            "    def write(self, data):",
            "        self.handle.write(data[:7])",
            "        self.handle.flush()",
            "        os._exit(91)",
            "def opener(path, mode='r', *args, **kwargs):",
            "    handle = open_path(path, mode, *args, **kwargs)",
            "    return Killed(handle) if path.parent == receipt.parent and mode == 'xb' else handle",
            "with patch.multiple(release_run, ROOT=receipt.parent / 'checkout', checked_layers=lambda _: {}, recorded_spectrum_revisions=lambda *_: [],",
            "                    require_clean_root=lambda _: None, git=lambda *_: 'fixture-pin',",
            "                    stage=lambda *_: None, source_inventory=lambda *_: {}), \\",
            "        patch.object(release_run.subprocess, 'run', return_value=child), \\",
            "        patch.object(Path, 'open', opener):",
            "    release_run.main(['--receipt', str(receipt)])",
            "os._exit(0)",
        ))
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root, receipt = parent / "checkout", parent / "release.json"
            killed = subprocess.run([sys.executable, "-B", "-c", script, str(receipt)],
                                    cwd=Path(release_run.__file__).resolve().parent,
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            self.assertEqual(killed.returncode, 91, killed.stderr.decode("utf-8", "replace"))
            self.assertFalse(receipt.exists(), "T_RECEIPT_INTERRUPTED_ABSENT")
            left = [p for p in parent.iterdir() if p.suffix == ".tmp"]
            self.assertEqual(len(left), 1, "T_RECEIPT_INTERRUPTED_IN_WRITE")
            prefix = left[0].read_bytes()
            child = subprocess.CompletedProcess([], 0, b"fixture stdout\n", b"fixture stderr\n")
            self.assertEqual(self.launch_release(root, receipt, child, Path.open), 0, "T_RECEIPT_INTERRUPTED_RETRY")
            self.assertEqual(json.loads(receipt.read_bytes())["exit_code"], 0, "T_RECEIPT_INTERRUPTED_RETRY")
            self.assertEqual(left[0].read_bytes(), prefix, "T_RECEIPT_INTERRUPTED_FILE_KEPT")

    def test_second_publisher_is_refused(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            receipt = Path(directory).resolve() / "release.json"
            release_run.publish_receipt(receipt, b"first\n")
            with self.assertRaises(FileExistsError, msg="T_RECEIPT_SECOND_PUBLISHER_REFUSED"):
                release_run.publish_receipt(receipt, b"second\n")
            self.assertEqual(receipt.read_bytes(), b"first\n", "T_RECEIPT_FIRST_KEPT")
            self.assertEqual([p.name for p in receipt.parent.iterdir()], ["release.json"], "T_RECEIPT_ONLY_FILE")

    def test_sibling_cleanup_failure_does_not_refuse_a_published_receipt(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root, receipt = parent / "checkout", parent / "release.json"
            child = subprocess.CompletedProcess([], 0, b"fixture stdout\n", b"fixture stderr\n")
            unlink, held_paths = Path.unlink, []

            def held(path, *args, **kwargs):
                # The linked temporary file cannot be removed, as when another process holds it open.
                if path.parent == parent and path.suffix == ".tmp":
                    held_paths.append(path)
                    raise PermissionError("fixture sibling held open")
                return unlink(path, *args, **kwargs)

            stdout, stderr = io.BytesIO(), io.BytesIO()
            output = io.TextIOWrapper(stdout, encoding="utf-8", newline="\n", write_through=True)
            errors = io.TextIOWrapper(stderr, encoding="utf-8", newline="\n", write_through=True)
            with patch.multiple(release_run, ROOT=root, checked_layers=lambda _: {}, recorded_spectrum_revisions=lambda *_: [],
                                require_clean_root=lambda _: None, git=lambda *_: "fixture-pin",
                                stage=lambda *_: None, source_inventory=lambda *_: {}), \
                    patch.object(release_run.subprocess, "run", return_value=child), \
                    patch.object(Path, "unlink", held), \
                    redirect_stdout(output), redirect_stderr(errors):
                code = release_run.main(["--receipt", str(receipt)])
            self.assertEqual(code, 0, "T_RECEIPT_CLEANUP_NOT_FATAL")
            self.assertEqual(json.loads(receipt.read_bytes())["exit_code"], 0, "T_RECEIPT_CLEANUP_NOT_FATAL")
            self.assertEqual(len(held_paths), 1, "T_RECEIPT_SIBLING_NAMED")
            self.assertIn(("SPECTRUM RELEASE: sibling not removed: %s (" % held_paths[0]).encode("utf-8"),
                          stderr.getvalue(), "T_RECEIPT_SIBLING_NAMED")
            self.assertTrue(held_paths[0].is_file(), "T_RECEIPT_SIBLING_NAMED")

    def test_refused_link_keeps_its_error_when_cleanup_fails(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            receipt = parent / "release.json"
            receipt.write_bytes(b"first\n")
            unlink, held_paths = Path.unlink, []

            def held(path, *args, **kwargs):
                if path.parent == parent and path.suffix == ".tmp":
                    held_paths.append(path)
                    raise PermissionError("fixture sibling held open")
                return unlink(path, *args, **kwargs)

            stderr = io.BytesIO()
            errors = io.TextIOWrapper(stderr, encoding="utf-8", newline="\n", write_through=True)
            raised = None
            with patch.object(Path, "unlink", held), redirect_stderr(errors):
                try:
                    release_run.publish_receipt(receipt, b"second\n")
                except OSError as error:
                    raised = error
            # The refused link is the error the caller sees, not the failed removal after it.
            self.assertIs(type(raised), FileExistsError, "T_RECEIPT_LINK_ERROR_KEPT: %r" % (raised,))
            self.assertEqual(receipt.read_bytes(), b"first\n", "T_RECEIPT_LINK_ERROR_KEPT")
            self.assertEqual(len(held_paths), 1, "T_RECEIPT_LINK_CLEANUP_NAMED")
            self.assertIn(("SPECTRUM RELEASE: sibling not removed: %s (" % held_paths[0]).encode("utf-8"),
                          stderr.getvalue(), "T_RECEIPT_LINK_CLEANUP_NAMED")

    def test_stale_staging_name_of_this_process_does_not_block_the_receipt(self):
        # A file at the name a staging file built from the receipt name and this process id
        # would take, as after a crash and process id reuse, neither stops the publication
        # nor is touched by it.
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            receipt = Path(directory).resolve() / "release.json"
            stale = receipt.with_name(".%s.%d.tmp" % (receipt.name, os.getpid()))
            stale.write_bytes(b"left by an interrupted run\n")
            try:
                release_run.publish_receipt(receipt, b"complete\n")
            except FileExistsError as error:
                self.fail("T_RECEIPT_STALE_NAME_PUBLISHED: " + str(error))
            self.assertEqual(receipt.read_bytes(), b"complete\n", "T_RECEIPT_STALE_NAME_PUBLISHED")
            self.assertEqual(stale.read_bytes(), b"left by an interrupted run\n", "T_RECEIPT_STALE_NAME_KEPT")
            self.assertEqual(sorted(p.name for p in receipt.parent.iterdir()),
                             sorted([stale.name, receipt.name]), "T_RECEIPT_STALE_NAME_KEPT")

    def test_receipt_name_at_the_file_name_limit_is_published(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            try:
                limit = os.pathconf(parent, "PC_NAME_MAX")
            except (AttributeError, OSError, ValueError):
                limit = None
            # pathconf may also answer -1 for an indeterminate limit, which names no length.
            if not isinstance(limit, int) or limit <= len(".json") + 16:
                self.skipTest("the platform reports no usable file-name limit here")
            receipt = parent / ("r" * (limit - len(".json")) + ".json")
            receipt.write_bytes(b"")  # a name of the full length is valid in this directory
            receipt.unlink()
            try:
                release_run.publish_receipt(receipt, b"complete\n")
            except OSError as error:
                self.fail("T_RECEIPT_LONG_NAME_PUBLISHED: %d bytes: %s" % (limit, error))
            self.assertEqual(receipt.read_bytes(), b"complete\n", "T_RECEIPT_LONG_NAME_PUBLISHED")
            self.assertEqual([p.name for p in parent.iterdir()], [receipt.name],
                             "T_RECEIPT_LONG_NAME_NO_STAGING_LEFT")

    def test_receipt_path_loop_is_a_named_refusal(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            receipt = parent / "loop" / "release.json"
            resolve = Path.resolve

            def looping(path, *args, **kwargs):
                # Python 3.10 and 3.11 raise RuntimeError for a symlink loop; the parent is resolved.
                if path == receipt.parent:
                    raise RuntimeError("Symlink loop from " + repr(str(path)))
                return resolve(path, *args, **kwargs)

            stderr = io.BytesIO()
            errors = io.TextIOWrapper(stderr, encoding="utf-8", newline="\n", write_through=True)
            with patch.object(release_run, "checked_layers") as checks, \
                    patch.object(Path, "resolve", looping), redirect_stderr(errors):
                try:
                    code = release_run.main(["--receipt", str(receipt)])
                except RuntimeError as error:
                    self.fail("T_RECEIPT_LOOP_REFUSED: the loop escaped as " + repr(error))
                self.assertEqual(code, 2, "T_RECEIPT_LOOP_REFUSED")
            checks.assert_not_called()
            self.assertTrue(stderr.getvalue().startswith(b"SPECTRUM RELEASE: REFUSED RELEASE_RECEIPT_PATH:"),
                            "T_RECEIPT_LOOP_REFUSED")

    def test_receipt_link_at_the_final_name_is_refused_before_checking_sources(self):
        # exists() reports a looping or a dangling link as absent; the final name must be free of both.
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            loop, dangling, target = parent / "loop.json", parent / "dangling.json", parent / "absent.json"
            try:
                os.symlink(loop.name, loop)
                os.symlink(target, dangling)
            except (OSError, NotImplementedError) as error:
                self.skipTest("symbolic links are unavailable here: %s" % error)
            for receipt in (loop, dangling):
                with patch.object(release_run, "checked_layers") as checks:
                    with self.assertRaisesRegex(app.Refusal, "^RELEASE_RECEIPT_PATH:",
                                                msg="T_RECEIPT_LINK_REFUSED: " + receipt.name):
                        release_run.run_release(parent / "checkout", receipt)
                    checks.assert_not_called()
            self.assertFalse(os.path.lexists(target), "T_RECEIPT_LINK_TARGET_UNTOUCHED")

    def test_new_receipt_name_under_a_real_parent_passes_the_preflight(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            with patch.object(release_run, "checked_layers", side_effect=app.Refusal("FIXTURE_REACHED_LAYERS")):
                with self.assertRaisesRegex(app.Refusal, "^FIXTURE_REACHED_LAYERS$", msg="T_RECEIPT_NEW_NAME_PASSES"):
                    release_run.run_release(parent / "checkout", parent / "release.json")

    def test_receipt_is_never_staged_at_its_own_name(self):
        # A receipt named like a staging file: the first draw is its own name and is drawn again,
        # so a process stopped inside the write leaves the receipt path absent.
        script = "\n".join((
            "import os, sys",
            "from pathlib import Path",
            "from unittest.mock import patch",
            "import release_run",
            "receipt = Path(sys.argv[1])",
            "draws = iter(('0123456789abcdef', 'fedcba9876543210'))",
            "open_path = Path.open",
            "class Killed:",
            "    def __init__(self, handle):",
            "        self.handle = handle",
            "    def write(self, data):",
            "        self.handle.write(data[:7])",
            "        self.handle.flush()",
            "        os._exit(91)",
            "def opener(path, mode='r', *args, **kwargs):",
            "    handle = open_path(path, mode, *args, **kwargs)",
            "    return Killed(handle) if mode == 'xb' else handle",
            "with patch.object(release_run.secrets, 'token_hex', lambda nbytes: next(draws)), \\",
            "        patch.object(Path, 'open', opener):",
            "    release_run.publish_receipt(receipt, b'complete receipt\\n')",
            "os._exit(0)",
        ))
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            receipt = parent / ".0123456789abcdef.tmp"
            killed = subprocess.run([sys.executable, "-B", "-c", script, str(receipt)],
                                    cwd=Path(release_run.__file__).resolve().parent,
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            self.assertEqual(killed.returncode, 91, killed.stderr.decode("utf-8", "replace"))
            self.assertFalse(receipt.exists(), "T_RECEIPT_NAME_NEVER_STAGED")
            left = list(parent.iterdir())
            self.assertEqual(len(left), 1, "T_RECEIPT_NAME_NEVER_STAGED")
            left[0].unlink()
            draws = iter(("0123456789abcdef", "fedcba9876543210"))
            with patch.object(release_run.secrets, "token_hex", lambda nbytes: next(draws)):
                release_run.publish_receipt(receipt, b"complete receipt\n")
            self.assertEqual(receipt.read_bytes(), b"complete receipt\n", "T_RECEIPT_NAME_PUBLISHED")
            self.assertEqual([p.name for p in parent.iterdir()], [receipt.name], "T_RECEIPT_NAME_PUBLISHED")

    def test_receipt_is_never_staged_at_its_own_name_in_another_case(self):
        # A receipt whose name differs from the first draw only in letter case: a case-insensitive
        # directory gives both one entry, so the draw is taken again. The file a stopped write
        # leaves shows which draw was taken, so the check also bites on a case-sensitive directory.
        script = "\n".join((
            "import os, sys",
            "from pathlib import Path",
            "from unittest.mock import patch",
            "import release_run",
            "receipt = Path(sys.argv[1])",
            "draws = iter(('0123456789abcdef', 'fedcba9876543210'))",
            "open_path = Path.open",
            "class Killed:",
            "    def __init__(self, handle):",
            "        self.handle = handle",
            "    def write(self, data):",
            "        self.handle.write(data[:7])",
            "        self.handle.flush()",
            "        os._exit(91)",
            "def opener(path, mode='r', *args, **kwargs):",
            "    handle = open_path(path, mode, *args, **kwargs)",
            "    return Killed(handle) if mode == 'xb' else handle",
            "with patch.object(release_run.secrets, 'token_hex', lambda nbytes: next(draws)), \\",
            "        patch.object(Path, 'open', opener):",
            "    release_run.publish_receipt(receipt, b'complete receipt\\n')",
            "os._exit(0)",
        ))
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            receipt = parent / ".0123456789ABCDEF.tmp"
            killed = subprocess.run([sys.executable, "-B", "-c", script, str(receipt)],
                                    cwd=Path(release_run.__file__).resolve().parent,
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            self.assertEqual(killed.returncode, 91, killed.stderr.decode("utf-8", "replace"))
            self.assertEqual([p.name for p in parent.iterdir()], [".fedcba9876543210.tmp"],
                             "T_RECEIPT_NAME_NEVER_STAGED T_RECEIPT_NAME_CASE")

    def test_failing_stderr_does_not_replace_the_receipt_result(self):
        class Closed(io.TextIOBase):
            def write(self, text):
                raise BrokenPipeError(32, "fixture closed pipe")

        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            receipt = parent / "release.json"
            unlink = Path.unlink

            def held(path, *args, **kwargs):
                if path.parent == parent and path.suffix == ".tmp":
                    raise PermissionError("fixture sibling held open")
                return unlink(path, *args, **kwargs)

            raised = None
            with patch.object(Path, "unlink", held), redirect_stderr(Closed()):
                try:
                    release_run.publish_receipt(receipt, b"first\n")
                except OSError as error:
                    self.fail("T_RECEIPT_WARNING_FAILS_PUBLISHED: %r" % (error,))
                try:
                    release_run.publish_receipt(receipt, b"second\n")
                except OSError as error:
                    raised = error
            self.assertEqual(receipt.read_bytes(), b"first\n", "T_RECEIPT_WARNING_FAILS_PUBLISHED")
            self.assertIs(type(raised), FileExistsError, "T_RECEIPT_WARNING_FAILS_LINK_ERROR: %r" % (raised,))

    def test_existing_receipt_is_refused_before_checking_sources(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-receipt-test-") as directory:
            parent = Path(directory).resolve()
            root = parent / "checkout"
            receipt = parent / "release.json"
            original = b'{"existing": true}\n'
            receipt.write_bytes(original)
            with patch.object(release_run, "checked_layers") as checks:
                with self.assertRaisesRegex(app.Refusal, "^RELEASE_RECEIPT_PATH:"):
                    release_run.run_release(root, receipt)
                checks.assert_not_called()
            self.assertEqual(receipt.read_bytes(), original)


class DeltaESourceTests(unittest.TestCase):
    """A Spectrum row of the Delta E source record names a commit that holds its bytes."""

    FILE, PATH = "double_fibre/integration/break_double_fibre_stitch.py", "break_double_fibre_stitch.py"
    LATER = "c" * 40

    def verify(self, revision, retained, blob, path=None, live=None):
        import deltae_stitch
        path = path or self.PATH
        file = "identity/integration/tectonica.py" if path == "tectonica.py" else self.FILE
        with tempfile.TemporaryDirectory(prefix="tectonica-deltae-test-") as directory:
            root = Path(directory)
            layer = root / "layers/DeltaE/self_observation/test_sources"
            (layer / file).parent.mkdir(parents=True)
            (layer / file).write_bytes(retained)
            (root / path).write_bytes(retained if live is None else live)
            row = {"file": file, "path": path, "revision": revision,
                   "sha256": sha256(retained).hexdigest(), "work": "Spectrum"}
            deltae_stitch.verify_sources(root, {}, [row], lambda rev, name: blob if rev == revision else None)

    def test_a_malformed_source_record_is_refused_by_name(self):
        # Both direct commands send the decoded record to verify_sources; the release path sends it
        # to spectrum_revisions. A record that is not a list, and a null row, refuse by name there.
        import deltae_stitch
        with tempfile.TemporaryDirectory(prefix="tectonica-deltae-shape-") as directory:
            root = Path(directory)
            (root / "layers/DeltaE/self_observation/test_sources").mkdir(parents=True)
            calls = (lambda: deltae_stitch.verify_sources(root, {}, {}, lambda rev, name: None),
                     lambda: deltae_stitch.verify_sources(root, {}, [None], lambda rev, name: None),
                     lambda: deltae_stitch.spectrum_revisions({}))
            got = []
            for call in calls:
                try:
                    call()
                    got.append("none")
                except ValueError as error:
                    got.append(str(error))
                except Exception as error:
                    got.append(type(error).__name__ + ": " + str(error))
        self.assertEqual(got, ["the Delta E source record is not a list of rows",
                               "the Delta E source record has a row without a string work, revision, file,"
                               " path and sha256",
                               "the Delta E source record is not a list of rows"], "T_DELTAE_SOURCE_RECORD_SHAPE")

    def test_row_naming_a_commit_that_holds_its_bytes_is_accepted(self):
        # The row passes; the single-row record then fails only its coverage.
        with self.assertRaisesRegex(ValueError, "^incomplete native source coverage$", msg="T_DELTAE_ROW_ACCEPTED"):
            self.verify(self.LATER, b"new judge\n", b"new judge\n")

    def test_new_bytes_under_an_old_label_are_refused(self):
        # The refresh path with the label left at the old commit: the working tree agrees,
        # the named commit does not.
        with self.assertRaisesRegex(ValueError, "^recorded revision does not hold the retained bytes:",
                                    msg="T_DELTAE_LABEL_HOLDS_BYTES"):
            import deltae_stitch
            self.verify(deltae_stitch.BASE, b"new judge\n", b"old judge\n")

    def test_a_label_missing_from_the_checkout_is_refused(self):
        with self.assertRaisesRegex(ValueError, "^recorded revision is not available:", msg="T_DELTAE_LABEL_AVAILABLE"):
            self.verify(self.LATER, b"new judge\n", None)

    def test_a_label_that_is_not_a_full_commit_is_refused(self):
        with self.assertRaisesRegex(ValueError, "^source revision is not a full commit id:",
                                    msg="T_DELTAE_LABEL_FULL_COMMIT"):
            self.verify("HEAD", b"new judge\n", b"new judge\n")

    def test_the_launcher_copies_keep_the_historical_base(self):
        import deltae_stitch
        with self.assertRaisesRegex(ValueError, "^unknown base for source", msg="T_DELTAE_LAUNCHER_BASE"):
            self.verify(self.LATER, b"eight layers\n", b"eight layers\n", path="tectonica.py")
        # At the base, the launcher copy is compared with its historical blob, not the current launcher.
        with self.assertRaisesRegex(ValueError, "^incomplete native source coverage$",
                                    msg="T_DELTAE_LAUNCHER_HISTORICAL"):
            self.verify(deltae_stitch.BASE, b"eight layers\n", b"eight layers\n", path="tectonica.py",
                        live=b"current launcher\n")

    def history(self, parent):
        """A repository with commits first, second (HEAD of the initial branch) and side (a branch off first)."""
        root = parent / "source"
        root.mkdir()
        app.git(root, "init", "--quiet", "--template=")
        commit = ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                  "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(root / ".git" / "hooks"),
                  "commit", "--quiet", "-m")
        names = {}
        for label in ("first", "side", "second"):
            if label == "side":
                app.git(root, "checkout", "--quiet", "-b", "side")
            elif label == "second":
                app.git(root, "checkout", "--quiet", "-")
            (root / (label + ".txt")).write_bytes(label.encode("ascii") + b" blob\n")
            app.git(root, "add", "--", label + ".txt")
            app.git(root, *commit, "Record " + label)
            names[label] = app.git(root, "rev-parse", "HEAD")
        return root, names

    def test_recorded_revisions_must_be_in_the_history_of_head(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-history-test-") as directory:
            parent = Path(directory).resolve()
            root, names = self.history(parent)
            deltae = parent / "deltae"
            deltae.mkdir()
            layers = {"DeltaE": (deltae, "d" * 40)}

            def record(*revisions):
                rows = [{"work": "Spectrum", "revision": revision} for revision in revisions]
                (deltae / "sources.json").write_text(json.dumps(rows), encoding="utf-8")
                return release_run.recorded_spectrum_revisions(root, layers)

            self.assertEqual(record(names["first"], names["second"]), sorted([names["first"], names["second"]]),
                             "T_RELEASE_REVISIONS_IN_HISTORY")
            with self.assertRaisesRegex(app.Refusal, "^RELEASE_SOURCE_REVISION: .* is not an ancestor of HEAD$",
                                        msg="T_RELEASE_REVISION_OFF_HISTORY"):
                record(names["side"])
            with self.assertRaisesRegex(app.Refusal, "^RELEASE_SOURCE_REVISION: .* is not in this checkout$",
                                        msg="T_RELEASE_REVISION_MISSING"):
                record("e" * 40)
            # HEAD is its own merge base; only a full commit id names one commit.
            with self.assertRaisesRegex(app.Refusal, "^RELEASE_SOURCE_REVISION: HEAD is not a full commit id$",
                                        msg="T_RELEASE_REVISION_FULL_COMMIT"):
                record("HEAD")
            # A revision that is not text refuses by name; an unchecked sort of the mixed set would
            # raise TypeError, which no release handler names.
            try:
                record(names["first"], 7)
                refusal = "none"
            except app.Refusal as error:
                refusal = str(error)
            except TypeError as error:
                refusal = "TypeError: " + str(error)
            self.assertEqual(refusal, "RELEASE_SOURCE_REVISION: the Delta E source record has a row "
                             "without a string work and revision", "T_RELEASE_REVISION_TEXT")

    def test_the_git_reader_reads_a_path_only_in_a_commit(self):
        import deltae_stitch
        with tempfile.TemporaryDirectory(prefix="tectonica-reader-test-") as directory:
            root, names = self.history(Path(directory).resolve())
            read = deltae_stitch.blob_reader(app, root)
            self.assertEqual(read(names["first"], "first.txt"), b"first blob\n", "T_DELTAE_READER_COMMIT")
            # A tree holding the same file resolves revision:path too; it is not a commit.
            tree = app.git(root, "rev-parse", names["first"] + "^{tree}")
            with self.assertRaisesRegex(ValueError, "^recorded revision is not a commit: " + tree + "$",
                                        msg="T_DELTAE_READER_TREE"):
                read(tree, "first.txt")
            with self.assertRaisesRegex(ValueError, "^recorded revision does not contain second.txt: GIT_FAILED",
                                        msg="T_DELTAE_READER_PATH"):
                read(names["first"], "second.txt")
            self.assertIsNone(read("e" * 40, "first.txt"), "T_DELTAE_READER_ABSENT")

    def test_stage_fetches_every_named_historical_commit(self):
        with tempfile.TemporaryDirectory(prefix="tectonica-clone-test-") as directory:
            parent = Path(directory).resolve()
            root, names = self.history(parent)
            snapshot = parent / "snapshot"
            # The base is one of the named commits here, so a stage that fetches only the base
            # still reads that one and misses the other, which the assertion below names.
            with patch.object(release_run, "BASE", names["first"]):
                release_run.stage(root, snapshot, names["second"], {}, [names["first"], names["side"]])
            for label in ("first", "side"):
                try:
                    body = app.git_bytes(snapshot, "cat-file", "blob", names[label] + ":" + label + ".txt")
                except app.Refusal as error:
                    self.fail("T_STAGE_NAMED_HISTORY: " + label + ": " + str(error))
                self.assertEqual(body, label.encode("ascii") + b" blob\n", "T_STAGE_NAMED_HISTORY")


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="tectonica-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.root_commit = "3" * 40
        self.responses = {(self.root, ("rev-parse", "--show-toplevel")): str(self.root),
                          (self.root, ("rev-parse", "HEAD")): self.root_commit}
        for name, revision in [("XIV", "a" * 40), ("XV", "b" * 40), ("Identity", "d" * 40), ("PoA", "e" * 40), ("Person", "f" * 40), ("ProbeVI", "1" * 40), ("DoubleFibre", "2" * 40), ("NCNC", "4" * 40), ("DeltaE", "5" * 40), ("Crown2", "6" * 40), ("Crown2-Mirrors", "7" * 40), ("Crown2-WarriorIII", "8" * 40), ("Crown2-BodyIV", "9" * 40)]:
            directory = self.root / "layers" / name
            directory.mkdir(parents=True)
            kind = "040000 tree " if name in ("ProbeVI", "Crown2") else "160000 commit "
            self.responses[(self.root, ("ls-tree", "HEAD", "--", "layers/" + name))] = (
                kind + revision + "\tlayers/" + name)
            repository = self.root if name in ("ProbeVI", "Crown2") else directory
            scope = ("--", "layers/" + name) if name in ("ProbeVI", "Crown2") else ()
            self.responses[(directory, ("rev-parse", "--show-toplevel"))] = str(repository)
            self.responses[(directory, ("rev-parse", "HEAD"))] = self.root_commit if name in ("ProbeVI", "Crown2") else revision
            self.responses[(repository, ("ls-files", "-v", "-z") + scope)] = "H README.md\0"
            self.responses[(repository, ("status", "--porcelain=v1", "--untracked-files=all", "--ignored") + scope)] = ""
        self.runner = self.root / "layers/XV/harness/xiv_stitch.py"
        self.runner.parent.mkdir()
        self.runner.write_text("# launch fixture\n", encoding="utf-8")
        identity_harness = self.root / "layers/Identity/harness"
        identity_harness.mkdir()
        for source in ("switch_transport.py", "emergence_verify.py", "emergence_certificate.json"):
            (identity_harness / source).write_text("# presence fixture\n", encoding="utf-8")
        poa_harness = self.root / "layers/PoA/harness"
        poa_harness.mkdir()
        (poa_harness / "seam_audit.py").write_text("# presence fixture\n", encoding="utf-8")
        (self.root / "layers/Person/person_harness.py").write_text("# presence fixture\n", encoding="utf-8")
        probe_harness = self.root / "layers/ProbeVI/harness"
        probe_harness.mkdir()
        (probe_harness / "probe_vi.py").write_text("# presence fixture\n", encoding="utf-8")
        df_harness = self.root / "layers/DoubleFibre/harness"
        df_harness.mkdir()
        (df_harness / "double_fibre_audit.py").write_text("# presence fixture\n", encoding="utf-8")
        native = self.root / "layers/NCNC/harness/ncnc"
        native.mkdir(parents=True)
        for source in ("core.py", "access.py", "control.py", "scenarios.py"):
            (native / source).write_text("# presence fixture\n", encoding="utf-8")
        delta = self.root / "layers/DeltaE/self_observation"
        delta.mkdir(parents=True)
        (delta / "spectrum_observation.py").write_text("# presence fixture\n", encoding="utf8")
        (self.root / "layers/Crown2/crown2.py").write_text("# presence fixture\n", encoding="utf-8")
        (self.root / "layers/Crown2-Mirrors/Mirrors-of-Whole-Trajectories.md").parent.mkdir(parents=True, exist_ok=True)
        (self.root / "layers/Crown2-Mirrors/Mirrors-of-Whole-Trajectories.md").write_text("# presence fixture\n", encoding="utf-8")
        (self.root / "layers/Crown2-WarriorIII/README.md").write_text("# presence fixture\n", encoding="utf-8")
        (self.root / "layers/Crown2-BodyIV/Body-IV-EN.md").write_text("# presence fixture\n", encoding="utf-8")
        self.fixture = patch.object(app, "git", side_effect=lambda root, *args: self.responses[(Path(root), args)])
        self.fixture.start()
        self.addCleanup(self.fixture.stop)

    def refusal(self, reason, marker):
        try:
            app.checked_layers(self.root)
        except app.Refusal as exc:
            self.assertEqual(str(exc), reason, marker + ": wrong first refusal")
        except Exception as exc:
            self.fail(marker + ": unexpected " + type(exc).__name__)
        else:
            self.fail(marker + ": invalid dependency accepted")

    def test_00_honest(self):
        self.assertEqual(tuple(app.LAYERS), ("XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"),
                         "T_ALL_LAYERS: source population contract")
        try:
            selected = app.checked_layers(self.root)
        except app.Refusal as exc:
            self.fail("T_HONEST: " + str(exc))
        self.assertEqual(set(selected), {"XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"}, "T_SELECTED_POPULATION: thirteen bindings required")
        self.assertEqual(selected["ProbeVI"], (self.root / "layers/ProbeVI", self.root_commit),
                         "T_PROBE_ROOT_COMMIT: source uses root commit, not tree object")

    def test_project_root(self):
        self.responses[(self.root, ("rev-parse", "--show-toplevel"))] = str(self.root.parent)
        self.refusal("PROJECT_ROOT_REQUIRED", "T_PROJECT")

    def test_pin_records(self):
        for name in ["XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"]:
            key = (self.root, ("ls-tree", "HEAD", "--", "layers/" + name))
            original = self.responses[key]
            kind = "040000 tree" if name in ("ProbeVI", "Crown2") else "160000 commit"
            other_kind = "160000 commit" if name in ("ProbeVI", "Crown2") else "040000 tree"
            for bad in ["", original.replace(kind, "100644 blob"),
                        original.replace(kind, other_kind),
                        original.replace("layers/" + name, "layers/Other")]:
                self.responses[key] = bad
                self.refusal("PIN_REQUIRED: " + name, "T_PIN_RECORD")
            self.responses[key] = original

    def test_01_revision(self):
        for name in ["XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"]:
            key = (self.root / "layers" / name, ("rev-parse", "HEAD"))
            original = self.responses[key]
            self.responses[key] = "c" * 40
            self.refusal("REVISION_MISMATCH: " + name, "T_REVISION")
            self.responses[key] = original

    def test_dependency_root(self):
        for name in ["XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"]:
            key = (self.root / "layers" / name, ("rev-parse", "--show-toplevel"))
            original = self.responses[key]
            self.responses[key] = str(self.root / "layers" / name) if name in ("ProbeVI", "Crown2") else str(self.root)
            self.refusal("DEPENDENCY_ROOT: " + name, "T_DEP_ROOT")
            self.responses[key] = original

    def test_dirty(self):
        for name in ["XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"]:
            repository = self.root if name in ("ProbeVI", "Crown2") else self.root / "layers" / name
            scope = ("--", "layers/" + name) if name in ("ProbeVI", "Crown2") else ()
            key = (repository, ("status", "--porcelain=v1", "--untracked-files=all", "--ignored") + scope)
            for dirty in [" M README.md", "?? extra.py", "!! ignored.py"]:
                self.responses[key] = dirty
                self.refusal("DEPENDENCY_DIRTY: " + name, "T_DIRTY")
            self.responses[key] = ""

    def test_hidden_flags(self):
        for name in ["XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE", "Crown2", "Crown2-Mirrors", "Crown2-WarriorIII", "Crown2-BodyIV"]:
            repository = self.root if name in ("ProbeVI", "Crown2") else self.root / "layers" / name
            scope = ("--", "layers/" + name) if name in ("ProbeVI", "Crown2") else ()
            key = (repository, ("ls-files", "-v", "-z") + scope)
            for flag in ["h", "S", "s"]:
                self.responses[key] = flag + " README.md\0"
                self.refusal("HIDDEN_INDEX_FLAGS: " + name, "T_FLAGS")
            self.responses[key] = "H README.md\0"

    def test_probe_scope(self):
        self.responses[(self.root, ("status", "--porcelain=v1", "--untracked-files=all", "--ignored"))] = " M README.md"
        self.responses[(self.root, ("ls-files", "-v", "-z"))] = "S README.md\0"
        selected = app.checked_layers(self.root)
        self.assertEqual(selected["ProbeVI"][1], self.root_commit, "T_PROBE_SCOPE_CONTROL")
        key = (self.root, ("status", "--porcelain=v1", "--untracked-files=all", "--ignored", "--", "layers/ProbeVI"))
        self.responses[key] = "!! layers/ProbeVI/harness/ignored.py"
        self.refusal("DEPENDENCY_DIRTY: ProbeVI", "T_PROBE_IGNORED")

    def test_probe_commit_required(self):
        self.responses[(self.root, ("rev-parse", "HEAD"))] = "HEAD"
        self.refusal("PIN_REQUIRED: ProbeVI", "T_PROBE_COMMIT")

    def test_missing(self):
        with patch.object(Path, "is_dir", return_value=False):
            self.refusal("DEPENDENCY_MISSING: XIV", "T_MISSING")
        with patch.object(Path, "is_file", return_value=False):
            self.refusal("RUNNER_MISSING: XV", "T_RUNNER")

    def test_identity_sources(self):
        for source in ("switch_transport.py", "emergence_verify.py", "emergence_certificate.json"):
            path = self.root / "layers/Identity/harness" / source
            body = path.read_bytes()
            path.unlink()
            self.refusal("SOURCE_MISSING: Identity/" + source, "T_IDENTITY_SOURCE")
            path.write_bytes(body)

    def test_poa_source(self):
        path = self.root / "layers/PoA/harness/seam_audit.py"
        path.unlink()
        self.refusal("SOURCE_MISSING: PoA/harness/seam_audit.py", "T_POA_SOURCE")

    def test_person_source(self):
        path = self.root / "layers/Person/person_harness.py"
        self.assertTrue(path.is_file(), "T_PERSON_EXISTENCE_CONTROL")
        path.unlink()
        self.refusal("SOURCE_MISSING: Person/person_harness.py", "T_PERSON_SOURCE")

    def test_probe_source(self):
        path = self.root / "layers/ProbeVI/harness/probe_vi.py"
        self.assertTrue(path.is_file(), "T_PROBE_EXISTENCE_CONTROL")
        path.unlink()
        self.refusal("SOURCE_MISSING: ProbeVI/harness/probe_vi.py", "T_PROBE_SOURCE")

    def test_double_fibre_source(self):
        path = self.root / "layers/DoubleFibre/harness/double_fibre_audit.py"
        self.assertTrue(path.is_file(), "T_DF_EXISTENCE_CONTROL")
        path.unlink()
        self.refusal("SOURCE_MISSING: DoubleFibre/harness/double_fibre_audit.py", "T_DF_SOURCE")

    def test_ncnc_sources(self):
        for source in ("core.py", "access.py", "control.py", "scenarios.py"):
            with self.subTest(source=source):
                path = self.root / "layers/NCNC/harness/ncnc" / source
                body = path.read_bytes()
                self.assertTrue(path.is_file(), "T_NCNC_EXISTENCE_CONTROL")
                path.unlink()
                try:
                    self.refusal("SOURCE_MISSING: NCNC/" + source, "T_NCNC_SOURCE")
                finally:
                    path.write_bytes(body)

    def test_works_sources(self):
        for name, entry in (("Crown2-Mirrors", "Mirrors-of-Whole-Trajectories.md"),
                            ("Crown2-WarriorIII", "README.md"),
                            ("Crown2-BodyIV", "Body-IV-EN.md")):
            with self.subTest(layer=name):
                path = self.root / "layers" / name / entry
                body = path.read_bytes()
                self.assertTrue(path.is_file(), "T_WORKS_EXISTENCE_CONTROL")
                path.unlink()
                try:
                    self.refusal("SOURCE_MISSING: " + name + "/" + entry, "T_WORKS_SOURCE")
                finally:
                    path.write_bytes(body)

    def test_crown2_source(self):
        path = self.root / "layers/Crown2/crown2.py"
        self.assertTrue(path.is_file(), "T_CROWN2_EXISTENCE_CONTROL")
        path.unlink()
        self.refusal("SOURCE_MISSING: Crown2/crown2.py", "T_CROWN2_SOURCE")

    def test_crown2_launch(self):
        with patch.object(app, "ROOT", self.root), patch.object(app.subprocess, "run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 10 + [subprocess.CompletedProcess([], 31)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 31, "T_CROWN2_CHILD_STATUS")
            self.assertEqual(run.call_count, 11, "T_CROWN2_RUN")
            child = run.call_args_list[10]
            self.assertEqual(child.args[0][-1], str(self.root / "crown2_stitch.py"), "T_CROWN2_COMMAND")
            self.assertEqual(child.args[0][0], app.sys.executable, "T_CROWN2_PYTHON")
            self.assertIn("-B", child.args[0], "T_CROWN2_BYTECODE")
            expected = [] if not app.sys.flags.optimize else ["-" + "O" * app.sys.flags.optimize]
            self.assertEqual([a for a in child.args[0] if a.startswith("-O") and set(a[1:]) == {"O"}], expected, "T_CROWN2_OPTIMIZATION")
            self.assertEqual(child.kwargs["cwd"], self.root, "T_CROWN2_CWD")
            self.assertEqual(child.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_CROWN2_ENV")

    def test_ncnc_launch(self):
        with patch.object(app, "ROOT", self.root), patch.object(app.subprocess, "run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 8 + [subprocess.CompletedProcess([], 29)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 29, "T_NCNC_CHILD_STATUS")
            self.assertEqual(run.call_count, 9, "T_NCNC_RUN")
            child = run.call_args_list[8]
            self.assertEqual(child.args[0][-1], str(self.root / "ncnc_stitch.py"), "T_NCNC_COMMAND")
            self.assertEqual(child.args[0][0], app.sys.executable, "T_NCNC_PYTHON")
            self.assertIn("-B", child.args[0], "T_NCNC_BYTECODE")
            expected = [] if not app.sys.flags.optimize else ["-" + "O" * app.sys.flags.optimize]
            self.assertEqual([a for a in child.args[0] if a.startswith("-O") and set(a[1:]) == {"O"}], expected, "T_NCNC_OPTIMIZATION")
            self.assertEqual(child.kwargs["cwd"], self.root, "T_NCNC_CWD")
            self.assertEqual(child.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_NCNC_ENV")

    def test_double_fibre_launch(self):
        with patch.object(app, "ROOT", self.root), patch.object(app.subprocess, "run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 7 + [subprocess.CompletedProcess([], 23)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 23, "T_DF_CHILD_STATUS")
            self.assertEqual(run.call_count, 8, "T_DF_RUN")
            child = run.call_args_list[7]
            self.assertEqual(child.args[0][-1], str(self.root / "double_fibre_stitch.py"), "T_DF_COMMAND")
            self.assertEqual(child.args[0][0], app.sys.executable, "T_DF_PYTHON")
            self.assertIn("-B", child.args[0], "T_DF_BYTECODE")
            expected = [] if not app.sys.flags.optimize else ["-" + "O" * app.sys.flags.optimize]
            self.assertEqual([a for a in child.args[0] if a.startswith("-O") and set(a[1:]) == {"O"}], expected, "T_DF_OPTIMIZATION")
            self.assertEqual(child.kwargs["cwd"], self.root, "T_DF_CWD")
            self.assertEqual(child.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_DF_ENV")

    def test_launch(self):
        with patch.object(app, "ROOT", self.root), patch.object(app.subprocess, "run") as run:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main(["--check-only"]), 0, "T_CHECK_ONLY")
                run.assert_not_called()
                run.side_effect = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 5)]
                self.assertEqual(app.main([]), 5, "T_IDENTITY_CHILD_STATUS")
            first, second = run.call_args_list
            self.assertEqual(first.args[0][-1], str(self.root / "pinned_sources.py"),
                             "T_XIV_COMMAND")
            self.assertEqual(second.args[0][-1], str(self.root / "identity_stitch.py"), "T_IDENTITY_COMMAND")
            for call in (first, second):
                command = call.args[0]
                self.assertIn("-B", command, "T_BYTECODE")
                expected = [] if not app.sys.flags.optimize else ["-" + "O" * app.sys.flags.optimize]
                self.assertEqual([arg for arg in command if arg.startswith("-O") and set(arg[1:]) == {"O"}], expected, "T_OPTIMIZATION")
                self.assertEqual(call.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_BYTECODE_ENV")
            run.reset_mock(side_effect=True)
            run.return_value = subprocess.CompletedProcess([], 7)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 7, "T_XIV_CHILD_STATUS")
            self.assertEqual(run.call_count, 1, "T_STOP_AFTER_FAILED_XIV")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 0),
                               subprocess.CompletedProcess([], 9)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 9, "T_POA_CHILD_STATUS")
            self.assertEqual(run.call_count, 3, "T_POA_RUN")
            third = run.call_args_list[2]
            self.assertEqual(third.args[0][-1], str(self.root / "poa_stitch.py"), "T_POA_COMMAND")
            self.assertIn("-B", third.args[0], "T_POA_BYTECODE")
            self.assertEqual([arg for arg in third.args[0] if arg.startswith("-O") and set(arg[1:]) == {"O"}], expected, "T_POA_OPTIMIZATION")
            self.assertEqual(third.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_POA_BYTECODE_ENV")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 3 + [subprocess.CompletedProcess([], 11)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 11, "T_RECOMPOSITION_CHILD_STATUS")
            self.assertEqual(run.call_count, 4, "T_RECOMPOSITION_RUN")
            fourth = run.call_args_list[3]
            self.assertEqual(fourth.args[0][-1], str(self.root / "recomposition_stitch.py"), "T_RECOMPOSITION_COMMAND")
            self.assertIn("-B", fourth.args[0], "T_RECOMPOSITION_BYTECODE")
            self.assertEqual([arg for arg in fourth.args[0] if arg.startswith("-O") and set(arg[1:]) == {"O"}], expected, "T_RECOMPOSITION_OPTIMIZATION")
            self.assertEqual(fourth.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_RECOMPOSITION_BYTECODE_ENV")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 11
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 0, "T_ALL_CHILDREN_PASS")
            children = (("pinned_sources.py",), ("identity_stitch.py",), ("poa_stitch.py",),
                        ("recomposition_stitch.py",), ("severance_stitch.py", "--teeth"),
                        ("person_stitch.py",), ("common_control_stitch.py",),
                        ("double_fibre_stitch.py",), ("ncnc_stitch.py",), ("deltae_stitch.py",),
                        ("crown2_stitch.py",))
            self.assertEqual([call.args[0] for call in run.call_args_list],
                             [[app.sys.executable, "-B", *expected, str(self.root / script), *arguments]
                              for script, *arguments in children], "T_ALL_CHILDREN_RUN")
            self.assertEqual(run.call_args_list[-1].args[0][-1], str(self.root / "crown2_stitch.py"))
            fifth = run.call_args_list[4]
            self.assertEqual(fifth.args[0][-2:],
                             [str(self.root / "severance_stitch.py"), "--teeth"], "T_SEVERANCE_COMMAND")
            self.assertEqual(fifth.args[0][0], app.sys.executable, "T_SEVERANCE_PYTHON")
            self.assertIn("-B", fifth.args[0], "T_SEVERANCE_BYTECODE")
            self.assertEqual([arg for arg in fifth.args[0] if arg.startswith("-O") and set(arg[1:]) == {"O"}],
                             expected, "T_SEVERANCE_OPTIMIZATION")
            self.assertEqual(fifth.kwargs["cwd"], self.root, "T_SEVERANCE_CWD")
            self.assertEqual(fifth.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1",
                             "T_SEVERANCE_BYTECODE_ENV")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 4 + [subprocess.CompletedProcess([], 13), subprocess.CompletedProcess([], 0)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 13, "T_SEVERANCE_CHILD_STATUS")
            self.assertEqual(run.call_count, 5, "T_STOP_AFTER_FAILED_SEVERANCE")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 5 + [subprocess.CompletedProcess([], 17)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 17, "T_PERSON_CHILD_STATUS")
            self.assertEqual(run.call_count, 6, "T_PERSON_RUN")
            sixth = run.call_args_list[5]
            self.assertEqual(sixth.args[0][-1], str(self.root / "person_stitch.py"), "T_PERSON_COMMAND")
            self.assertEqual(sixth.args[0][0], app.sys.executable, "T_PERSON_PYTHON")
            self.assertIn("-B", sixth.args[0], "T_PERSON_BYTECODE")
            self.assertEqual([arg for arg in sixth.args[0] if arg.startswith("-O") and set(arg[1:]) == {"O"}], expected, "T_PERSON_OPTIMIZATION")
            self.assertEqual(sixth.kwargs["cwd"], self.root, "T_PERSON_CWD")
            self.assertEqual(sixth.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_PERSON_BYTECODE_ENV")
            run.reset_mock()
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 6 + [subprocess.CompletedProcess([], 19)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(app.main([]), 19, "T_COMMON_CONTROL_CHILD_STATUS")
            self.assertEqual(run.call_count, 7, "T_COMMON_CONTROL_RUN")
            seventh = run.call_args_list[6]
            self.assertEqual(seventh.args[0][-1], str(self.root / "common_control_stitch.py"), "T_COMMON_CONTROL_COMMAND")
            self.assertIn("-B", seventh.args[0], "T_COMMON_CONTROL_BYTECODE")
            self.assertEqual([arg for arg in seventh.args[0] if arg.startswith("-O") and set(arg[1:]) == {"O"}], expected, "T_COMMON_CONTROL_OPTIMIZATION")
            self.assertEqual(seventh.kwargs["cwd"], self.root, "T_COMMON_CONTROL_CWD")
            self.assertEqual(seventh.kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1", "T_COMMON_CONTROL_BYTECODE_ENV")
            for name in ("XIV", "XV", "Identity", "PoA", "Person", "ProbeVI", "DoubleFibre", "NCNC", "DeltaE"):
                run.reset_mock()
                key = (self.root / "layers" / name, ("rev-parse", "HEAD"))
                original = self.responses[key]
                self.responses[key] = "c" * 40
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(app.main([]), 2, "T_NO_LAUNCH_" + name)
                run.assert_not_called()
                self.responses[key] = original


if __name__ == "__main__":
    unittest.main()

