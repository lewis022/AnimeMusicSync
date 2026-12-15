import sys, tempfile, unittest, subprocess, time, os
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run


def worker(home, mode):
    def create(env, with_pip):
        env.mkdir(exist_ok=True)
        with (home / "calls").open("a") as f:
            f.write("install\n")
        (home / "started").touch()
        if mode == "kill":
            time.sleep(60)
        time.sleep(.6)
        exe = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        exe.parent.mkdir(exist_ok=True)
        exe.touch()

    def command(args, **kwargs):
        if "install" in args:
            if mode == "fail":
                raise subprocess.CalledProcessError(1, args)
            (home / "installed").touch()
        elif mode == "bad" or not (home / "installed").exists():
            raise subprocess.CalledProcessError(1, args, output=b"invalid")
        return subprocess.CompletedProcess(args, 0)

    with patch.object(run.venv, "create", create), patch.object(run.subprocess, "run", command):
        try:
            run.bootstrap(home)
        except subprocess.CalledProcessError:
            sys.exit(9)


class Bootstrap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def start(self, mode="ok"):
        return subprocess.Popen([sys.executable, "-B", __file__, str(self.home), mode],
                                stderr=subprocess.DEVNULL)

    def wait_started(self):
        for _ in range(100):
            if (self.home / "started").exists():
                return
            time.sleep(.05)
        self.fail("worker did not enter installer")

    def count(self):
        return len((self.home / "calls").read_text().splitlines())

    def ready(self):
        return list(self.home.glob("*/ready"))

    def test_concurrent(self):
        a = self.start()
        self.wait_started()
        b = self.start()
        self.assertEqual([a.wait(15), b.wait(15), self.count()], [0, 0, 1])

    def test_crash(self):
        a = self.start("kill")
        self.wait_started()
        a.kill()
        a.wait(10)
        self.assertFalse(self.ready())
        self.assertEqual(self.start().wait(15), 0)
        self.assertEqual(len(self.ready()), 1)

    def test_install_failure(self):
        self.assertEqual(self.start("fail").wait(15), 9)
        self.assertFalse(self.ready())
        self.assertEqual(self.start().wait(15), 0)
        self.assertEqual(self.count(), 2)

    def test_bad_dependency(self):
        self.assertEqual(self.start("bad").wait(15), 9)
        self.assertFalse(self.ready())

    def test_repeat_and_recover(self):
        self.assertEqual(self.start().wait(15), 0)
        marker, = self.ready()
        digest = marker.read_bytes()
        self.assertEqual(len(digest), 64)
        for state in ("ok", "missing", "empty"):
            if state == "missing":
                marker.unlink()
            elif state == "empty":
                marker.touch()
                marker.write_bytes(b"")
            self.assertEqual(self.start().wait(15), 0)
            self.assertEqual(marker.read_bytes(), digest)
            self.assertEqual(self.count(), 1)
        (self.home / "installed").unlink()
        self.assertEqual(self.start().wait(15), 0)
        self.assertEqual(self.count(), 2)


if __name__ == "__main__":
    worker(Path(sys.argv[1]), sys.argv[2])
