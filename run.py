"""Agent entry point. Install only into an isolated per-user environment."""

import errno
import hashlib
import os
import subprocess
import sys
import time
import venv
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent


@contextmanager
def install_lock(path, timeout=900):
    # Never unlink the lock file: all contenders must lock the same inode.
    with path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            def acquire():
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            def acquire():
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        deadline = time.monotonic() + timeout
        while True:
            try:
                acquire()
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Still waiting for installer: {path}") from exc
                time.sleep(0.2)
        yield  # Closing the descriptor releases the OS lock, including on exit.


PROBE = """
import requests, playwright.sync_api
from applemusic_mcp.server import get_headers
from importlib.metadata import version
from pathlib import Path
from pip._vendor.packaging.requirements import Requirement
import sys
for line in Path(sys.argv[1]).read_text(encoding="utf8").splitlines():
    if line.strip() and not line.lstrip().startswith("#"):
        req = Requirement(line)
        if not req.specifier.contains(version(req.name)):
            sys.exit("Version mismatch: " + line)
"""


def verify(python, requirements):
    subprocess.run([python, "-m", "pip", "check"], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    subprocess.run([python, "-c", PROBE, requirements], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def bootstrap(home):
    requirements = ROOT / "requirements.txt"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    name = "env-v2-%d.%d-" % sys.version_info[:2] + digest[:16]
    env = home / name
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = env / "ready"
    with install_lock(home / (name + ".lock")):
        # Missing ready can mean a crash after pip completed. Recheck before installing.
        if python.is_file():
            try:
                verify(python, requirements)
            except (OSError, subprocess.CalledProcessError):
                pass
            else:
                if not marker.is_file() or marker.read_bytes() != digest.encode():
                    publish(marker, digest)
                return python
        marker.unlink(missing_ok=True)
        venv.create(env, with_pip=True)
        subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check",
                        "-r", requirements], check=True)
        try:
            verify(python, requirements)
        except subprocess.CalledProcessError as exc:
            sys.stderr.buffer.write(exc.stdout)
            raise
        publish(marker, digest)
        return python


def publish(marker, digest):
    tmp = marker.with_suffix(".tmp")
    tmp.write_bytes(digest.encode())
    tmp.replace(marker)


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10+ required")
    args = sys.argv[1:]
    if not args or args[0] in ("plan", "-h", "--help"):
        sys.path.insert(0, str(ROOT / "scripts"))
        from agent import main as run

        run()
        return
    home = Path.home() / ".anime-music-sync"
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    python = bootstrap(home)
    if args == ["test"]:
        raise SystemExit(subprocess.call(
            [python, "-B", "-m", "unittest", "discover", "-s", "scripts"], cwd=ROOT
        ))
    result = subprocess.run(
        [str(python), "-B", str(ROOT / "scripts/agent.py"), *args],
        cwd=home,
        env=dict(os.environ, APPLEMUSIC_LEVEL="api", PYTHONUTF8="1"),
    )
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
