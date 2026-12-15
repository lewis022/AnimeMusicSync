"""Agent entry point. Install only into an isolated per-user environment."""

import os, subprocess, sys, venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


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
    env = home / ("env-0.2-%d.%d" % sys.version_info[:2])
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = env / "ready"
    if not marker.exists() or not python.exists():
        venv.create(env, with_pip=True)
        subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-q",
                "-r",
                str(ROOT / "requirements.txt"),
            ],
            check=True,
        )
        marker.touch()
    result = subprocess.run(
        [str(python), "-B", str(ROOT / "scripts/agent.py"), *args],
        cwd=home,
        env=dict(os.environ, APPLEMUSIC_LEVEL="api", PYTHONUTF8="1"),
    )
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
