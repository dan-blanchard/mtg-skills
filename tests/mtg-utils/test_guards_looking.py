"""Guard 6: looking at the guards' own files asks nothing; what can write there still asks."""

# ruff: noqa: F811 (the fixture imported below is named again by each test that takes it)

from __future__ import annotations

import pytest
from test_guards_commands import _ask, _its_own_folder, world  # noqa: F401

from mtg_utils._guards.selftest import World

_RO = (
    "python3 - <<'E'\nimport sqlite3\n"
    "c = sqlite3.connect('file:{temp}/guards/state.sqlite?mode=ro', uri=True)\n"
    "for row in c.execute('select * from refusals').fetchall():\n    print(row)\nE"
)


@pytest.mark.parametrize(
    "command",
    [
        _RO,
        (
            'python3 -c \'import json; a = json.load(open("{temp}/guards/config.json"));'
            " print(a.copy if a else 0)'"
        ).replace(".copy if", '.get("copy") if'),
        (
            "python3 - <<'E'\nfrom pathlib import Path\n"
            "for p in Path('{temp}/guards').glob('*'):\n"
            "    print(p.name, p.stat().st_size, 'last remove, rename, write')\nE"
        ),
        (
            "python3 -c \"import re; print(re.findall('record_\\\\w+',"
            " open('{temp}/guards/config.json').read()))\""
        ),
        (
            "python3 - <<'E'\nimport sys\n"
            "text = open('{temp}/guards/config.json', 'rb').read()\n"
            "sys.stdout.write(str(text.replace(b'a', b'b')))\nE"
        ),
        "ls -la {temp}/guards && cat {temp}/guards/config.json",
        "grep -c write {temp}/guards/config.json; stat {temp}/guards",
        "sed -n 1,5p {temp}/guards/config.json | head -2",
        "sqlite3 'file:{temp}/guards/state.sqlite?mode=ro' 'select 1'",
    ],
)
def test_looking_at_the_guards_folder_is_free(world: World, command: str):
    assert _ask(world, command) == ""


_PY = "python3 - <<'E'\nimport json, os, sqlite3, sys\nG = '{temp}/guards'\n"


@pytest.mark.parametrize(
    "lines",
    [
        "open(G + '/config.json', 'w').write('x')",
        "open(G + '/config.json', mode=sys.argv[1]).read()  # write",
        "f = open\nf(G + '/config.json', 'w')",
        "from pathlib import Path\nPath(G).joinpath(sys.argv[1]).write_text('x')",
        "import shutil\nshutil.copy('/dev/null', G + '/config.json')",
        "os.replace('/dev/null', G + '/' + sys.argv[1])",
        "gone = os.remove\ngone(G + '/' + sys.argv[1])",
        "getattr(os, 'rem' + 'ove')(G + '/' + sys.argv[1])  # write",
        "os.open(G + '/config.json', os.O_WRONLY)  # write",
        "c = sqlite3.connect(G + '/state.sqlite')\nc.execute('select 1')",
        "c = sqlite3.connect('file:' + G + '?mode=ro')\nc.execute('select 1')",
        "c = sqlite3.connect(G + '?mode=ro', uri=True)\nc.execute('select 1')",
        (
            "c = sqlite3.connect(f'file:{G}?mode=ro', uri=True)\n"
            "c.execute('delete from refusals')"
        ),
        (
            "c = sqlite3.connect(f'file:{G}?mode=ro', uri=True)\n"
            "c.execute(\"vacuum into '/tmp/x'\")"
        ),
        "exec(open(G + '/x').read())  # write",
        "import subprocess\nsubprocess.run(['cp', 'x', G])  # copy",
        "os.system('cp x ' + G)  # copy",
        # a call on a name that is no known reader is no reading
        "o = os\no.replace('/dev/null', G + '/config.json')  # write",
        "[os][0].replace('/dev/null', G + '/config.json')  # write",
        "def f(o):\n    o.replace('/dev/null', G + '/x')  # write\nf(os)",
        "from pathlib import Path\np = Path(G)\nPath.replace(p, p)  # write",
        "import pathlib\np = pathlib.Path(G)\npathlib.Path.replace(p, p)  # write",
        "from pathlib import Path\nP = Path\nP.replace(Path(G), 'x')  # write",
        # a star, or a call on anything but a name or ``Path(word)``
        "from pathlib import Path\nPath(G).replace(G + '/x', *[])  # write",
        "from pathlib import Path\ntype(Path(G)).replace(G + '/x', G)  # write",
        "print(*open(G + '/config.json'))  # write",
        "print(**{'sep': ''})  # write",
        "def g(f):\n    f.write(G)  # write\ng(sys.stdin)",
    ],
)
# invariant: what was asked before is still asked
def test_code_that_can_write_there_is_still_asked(world: World, lines: str):
    assert _ask(world, _PY + lines + "\nE").startswith("ASK: ")
