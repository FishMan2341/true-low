import shutil, subprocess, sys
from pathlib import Path
import pytest
R = Path(__file__).resolve().parent.parent
run = lambda *a: subprocess.run(a, cwd=R, check=True)


def test_site_is_built_from_the_current_data():
    run(sys.executable, "sitegen/build.py", "--check")


def test_every_number_on_the_page_matches_the_data():
    run(sys.executable, "sitegen/check_numbers.py")


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_page_replay_matches():
    run("node", "sitegen/check_replay.mjs")
