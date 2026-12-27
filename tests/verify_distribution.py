"""Install each release artifact in an isolated environment and exercise its API."""
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def verify(artifact):
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        environment = base / "environment"
        venv.EnvBuilder(with_pip=True).create(str(environment))
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run([str(python), "-m", "pip", "install", "--no-deps", str(artifact)], cwd=base, check=True)
        subprocess.run([str(python), "-m", "pip", "check"], cwd=base, check=True)
        version = next(line.split('"')[1] for line in (ROOT / "pyproject.toml").read_text().splitlines()
                       if line.startswith("version ="))
        subprocess.run([str(python), "-I", "-c", """
import sys
from pathlib import Path
from importlib.metadata import version
import fire_emblem_drafter as drafter
assert version('fire-emblem-drafter') == sys.argv[1]
assert Path(drafter.__file__).resolve().relative_to(Path(sys.prefix).resolve())
from fire_emblem_drafter import FE7, FE7Options, draft
assert draft(FE7, FE7Options('hector', 12, seed=42)).team_size == 12
""", version], cwd=base, check=True)
        subprocess.run([str(python), "-I", str(ROOT / "tests/test_documentation.py"), "-q"], cwd=base, check=True)


if __name__ == "__main__":
    directory = Path(sys.argv[1]).resolve()
    wheels = list(directory.glob("*.whl"))
    sources = list(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise SystemExit("Expected exactly one wheel and one source distribution")
    for artifact in wheels + sources:
        verify(artifact)
