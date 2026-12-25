"""What a piece of Python deletes, writes and starts, read off its syntax tree.

``read(code, cwd, argv, sets)`` gives the folders it deletes whole (``rmtree``), the
files it writes and the programs it starts, each as the text settles it: a name is what
it was given last above its use, ``ROOT / "a"`` is joined, a loop over written paths or
over ``ROOT.glob("x*")`` gives each of them (a pattern stays one), a function's argument
is what the calls in the text hand it, and ``tempfile`` makes a folder of its own. A
piece nothing settles stays a word that begins with ``$``, as ``shell.py`` writes one.
Nothing here ever runs anything.
"""

from __future__ import annotations

import ast
import os
import re
import warnings

from .shell import MADE, MOST, expand

Words = tuple[str, ...]

_SAME = frozenset(
    "resolve absolute expanduser as_posix strip rstrip lstrip encode".split()  # noqa: SIM905
)
_TEMPORARY = frozenset(["mkdtemp", "TemporaryDirectory"])
_LISTS = frozenset(["sorted", "list", "set", "tuple", "reversed", "iter", "frozenset"])
_STARTS = frozenset(["run", "call", "Popen", "check_call", "check_output"])
_SHELL = frozenset(["system", "popen", "getoutput", "getstatusoutput"])
_WRITES = frozenset(["write_text", "write_bytes", "unlink", "touch"])
_MOVES = frozenset(["replace", "rename", "move", "copy", "copy2", "copyfile"])
_DEEPEST = 24


class Read:
    """What was found: each delete and write a word with its spellings, each program a
    list of words and the folder it is given, each text what a shell is handed.
    ``spliced`` holds, by a program's place in ``programs``, its words with each written
    list laid open (``[*git, "log"]``), where the call hands it no environment. ``uses``
    holds what it imports (``mtg_utils._guards.state``) and calls (``.record_pass``)."""

    __slots__ = ("deletes", "programs", "spliced", "texts", "uses", "writes")

    def __init__(self) -> None:
        self.uses: set[str] = set()
        self.deletes: list[Words] = []
        self.writes: list[Words] = []
        self.programs: list[tuple[list[Words], Words | None]] = []
        self.texts: list[tuple[str, Words | None]] = []
        self.spliced: dict[int, list[Words]] = {}


def read(
    code: str, cwd: str | None, argv: list[str], sets: dict[str, Words] | None = None
) -> Read:
    """See the module's docstring. Text that is no Python gives nothing."""
    got = Read()
    try:
        with warnings.catch_warnings():  # a `"\d"` of theirs is not our business
            warnings.simplefilter("ignore")
            tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return got
    names = _Names(tree, cwd, argv, sets or {})
    for node in names.nodes:
        if isinstance(node, ast.Call):
            got.uses.add(f".{_name(node.func)}" + "(...)" * bool(node.args))
            _call(node, names, got)
        elif isinstance(node, ast.Import):
            got.uses |= {one.name for one in node.names}
        elif isinstance(node, ast.ImportFrom):
            got.uses |= {f"{node.module}.{one.name}" for one in node.names}
    return got


def _name(func: ast.expr) -> str:
    if isinstance(func, ast.Attribute):
        return func.attr
    return func.id if isinstance(func, ast.Name) else ""


def _base(func: ast.expr) -> str:
    """The module or the object a method is asked of, where that is a plain name."""
    held = func.value if isinstance(func, ast.Attribute) else None
    if isinstance(held, ast.Attribute):
        return held.attr
    return held.id if isinstance(held, ast.Name) else ""


def _call(node: ast.Call, names: _Names, got: Read) -> None:
    name, args = _name(node.func), node.args
    keys = {k.arg: k.value for k in node.keywords}
    if name == "rmtree":
        path = args[0] if args else keys.get("path")
        if path is not None:
            got.deletes.append(names.value(path))
        return
    for k, arg in enumerate(args[:-1]):  # `pool.map(shutil.rmtree, folders)`
        if isinstance(arg, ast.Attribute | ast.Name) and _name(arg) == "rmtree":
            got.deletes.append(names.items(args[k + 1]))
    if not args:
        if name in _WRITES and isinstance(node.func, ast.Attribute):
            got.writes.append(names.value(node.func.value))
        return
    if name in _STARTS or name in _SHELL:
        _start(node, name, keys, names, got)
    elif name == "open":
        method = isinstance(node.func, ast.Attribute) and _base(node.func) != "os"
        modes = [*args[0 if method else 1 :][:1], *filter(None, [keys.get("mode")])]
        mode = "".join(_text(m) for m in modes)
        if set(mode) & set("wax+"):
            path = _asked(node.func) if method else args[0]
            got.writes.append(names.value(path))
    elif name in _WRITES and isinstance(node.func, ast.Attribute):
        path = args[0] if _base(node.func) == "os" else node.func.value
        got.writes.append(names.value(path))
    elif name == "remove" and _base(node.func) == "os":
        got.writes.append(names.value(args[0]))
    elif name in _MOVES and _base(node.func) in ("os", "shutil") and len(args) > 1:
        moved = args[:2] if name in ("replace", "rename", "move") else args[1:2]
        got.writes += [names.value(a) for a in moved]


def _text(node: ast.expr | None) -> str:
    """A text written out in the code; "" for anything else."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _asked(func: ast.expr) -> ast.expr:
    """What a method is asked of."""
    return func.value if isinstance(func, ast.Attribute) else func


def _start(node: ast.Call, name: str, keys: dict, names: _Names, got: Read) -> None:
    """``run(["git", "stash"])``, ``run("git stash".split())``, ``os.system("...")``."""
    what = node.args[0]
    where = names.value(keys["cwd"]) if "cwd" in keys else None
    if isinstance(what, ast.Call) and _name(what.func) == "split":
        method = isinstance(what.func, ast.Attribute) and _base(what.func) != "shlex"
        said = _asked(what.func) if method else what.args[0]
        got.texts += [(text, where) for text in names.value(said)]
        return
    shell = keys.get("shell")
    if name in _SHELL or (isinstance(shell, ast.Constant) and shell.value is True):
        got.texts += [(text, where) for text in names.value(what)]
        return
    kept = True
    if isinstance(what, ast.Name):
        kept = _once(what, names) is not None
        what = names.given(what) or what
    if isinstance(what, ast.List | ast.Tuple) and what.elts:
        words = [
            names.items(e.value) if isinstance(e, ast.Starred) else names.value(e)
            for e in what.elts
        ]
        if words[0][0].rsplit("/", 1)[-1] in ("sh", "bash", "zsh") and len(words) > 2:
            got.texts += [(text, where) for text in words[2]]
        else:
            laid = _laid_open(what, names, 0)
            hidden = any(k in keys for k in ("env", None))
            if kept and laid and not hidden and len(laid) != len(what.elts):
                got.spliced[len(got.programs)] = [names.value(e) for e in laid]
            got.programs.append((words, where))


def _takes(node: ast.AST) -> list[str | None]:
    """The names this piece of the text gives a value to, or takes away."""
    match node:
        case ast.Name(id=name, ctx=ast.Store() | ast.Del()):
            return [name]
        case ast.arg(arg=name):
            return [name]
        case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
            return [node.name]
        case ast.ExceptHandler(name=name) | ast.MatchAs(name=name):
            return [name]
        case ast.MatchStar(name=name) | ast.MatchMapping(rest=name):
            return [name]
        case ast.alias(name=name, asname=other):
            return [other or name.split(".")[0]]
        case ast.Global(names=held) | ast.Nonlocal(names=held):
            return [*held]
    return []


def _once(used: ast.Name, names: _Names) -> ast.expr | None:
    """What a name was given, where it was given that ONCE and is never touched after:
    one plain ``name = [...]`` in the whole text, no other thing that takes the name,
    and every use of it lays it into a list or hands it to a program's start. ``None``
    for any other: ``g[2] = ...``, ``g.extend(...)``, ``del``, ``+=``, a second target
    or assignment, a star, a ``case``, a function handed it or with a word so named."""
    harmless: set[int] = set()
    given: list[ast.expr] = []
    taken = 0
    for node in names.nodes:
        taken += _takes(node).count(used.id)
        match node:
            case ast.Starred(ctx=ast.Load()):
                harmless.add(id(node.value))
            case ast.Call(args=[first, *_]) if _name(node.func) in _STARTS:
                harmless.add(id(first))
            case ast.Assign(targets=[ast.Name(id=name)], value=ast.List()):
                given += [node.value] if name == used.id else []
    touched = any(
        isinstance(n, ast.Name)
        and n.id == used.id
        and isinstance(n.ctx, ast.Load)
        and id(n) not in harmless
        for n in names.nodes
    )
    return given[0] if len(given) == 1 and taken == 1 and not touched else None


def _laid_open(
    node: ast.List | ast.Tuple, names: _Names, deep: int
) -> list[ast.expr] | None:
    """The words of a list with each ``*name`` of a written list in its place; ``None``
    where one of them is no written list, or one that may have changed (``_once``)."""
    got: list[ast.expr] = []
    for one in node.elts:
        if not isinstance(one, ast.Starred):
            got.append(one)
            continue
        held = one.value
        if isinstance(held, ast.Name):
            held = _once(held, names) or held
        if deep >= _DEEPEST or not isinstance(held, ast.List | ast.Tuple):
            return None
        more = _laid_open(held, names, deep + 1)
        if more is None:
            return None
        got += more
    return got


type _Place = tuple[int, int]


class _Names:
    """The names of one text and what each was given, in the text's order."""

    def __init__(
        self, tree: ast.Module, cwd: str | None, argv: list[str], sets: dict[str, Words]
    ) -> None:
        self.nodes = list(ast.walk(tree))
        self.cwd, self.argv, self.sets = cwd, argv, sets
        self.deep = 0
        #: What each expression was found to say. One is read once: names given by one
        #: another in a ring would else be read again and again (once for 3 minutes).
        self.said: dict[tuple[int, bool], Words] = {}
        #: name -> (where it is given, how, by what); the last above a use counts.
        self.held: dict[str, list[tuple[_Place, str, ast.expr | None]]] = {}
        #: function -> the calls of it
        self.calls: dict[str, list[ast.Call]] = {}
        for node in self.nodes:
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.calls.setdefault(node.func.id, []).append(node)
        for node in self.nodes:
            self._gives(node)
        for given in self.held.values():
            given.sort(key=lambda g: g[0])

    def _gives(self, node: ast.AST) -> None:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                self._bind(target, "is", node.value, _end(node))
        elif isinstance(node, ast.AnnAssign | ast.NamedExpr) and node.value:
            self._bind(node.target, "is", node.value, _end(node))
        elif isinstance(node, ast.AugAssign):
            self._bind(node.target, "is", None, _end(node))
        elif isinstance(node, ast.For):
            self._bind(node.target, "in", node.iter, _end(node.iter))
        elif isinstance(node, ast.With):
            for item in node.items:
                if item.optional_vars is not None:
                    at = _end(item.context_expr)
                    self._bind(item.optional_vars, "is", item.context_expr, at)
        elif isinstance(
            node, ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp
        ):
            for one in node.generators:
                at = (node.lineno, node.col_offset)
                self._bind(one.target, "in", one.iter, at)
        elif isinstance(node, ast.FunctionDef):
            at = (node.lineno, node.col_offset)
            for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
                self.held.setdefault(arg.arg, []).append((at, node.name, None))

    def _bind(
        self, target: ast.expr, how: str, value: ast.expr | None, at: _Place
    ) -> None:
        if isinstance(target, ast.Name):
            self.held.setdefault(target.id, []).append((at, how, value))
        if not isinstance(target, ast.Tuple | ast.List):
            return
        rows = value.elts if isinstance(value, ast.List | ast.Tuple) else []
        if how == "is":
            rows = [value] if value is not None else []
        wide = len(target.elts)
        for k, one in enumerate(target.elts):
            got = [
                row.elts[k]
                for row in rows
                if isinstance(row, ast.Tuple | ast.List) and len(row.elts) == wide
            ]
            if (
                isinstance(value, ast.Call)
                and _name(value.func) == "enumerate"
                and k == 1
            ):
                self._bind(one, "in", value.args[0], at)
            elif got and len(got) == len(rows):
                self._bind(one, "in", ast.Tuple(elts=got, ctx=ast.Load()), at)
            else:
                self._bind(one, "is", None, at)

    def _given(self, node: ast.Name) -> tuple[str, ast.expr | None] | None:
        at = (node.lineno, node.col_offset)
        found = None
        for place, how, value in self.held.get(node.id, ()):
            if place <= at or found is None:
                found = how, value
        return found

    def given(self, node: ast.Name) -> ast.expr | None:
        """The very expression a name was given, if it was given one."""
        found = self._given(node)
        return found[1] if found and found[0] == "is" else None

    def _argument(self, function: str, name: str) -> Words:
        """What the calls in the text hand a function's argument."""
        got: list[str] = []
        for node in self.nodes:
            if not (isinstance(node, ast.FunctionDef) and node.name == function):
                continue
            names = [a.arg for a in (*node.args.posonlyargs, *node.args.args)]
            at = names.index(name) if name in names else len(names)
            for call in self.calls.get(function, ()):
                by_key = [k.value for k in call.keywords if k.arg == name]
                for said in by_key or call.args[at : at + 1]:
                    got += self.value(said)
        return tuple(dict.fromkeys(got))[:MOST] or (f"${name}",)

    # -- one word ----------------------------------------------------------------

    def value(self, node: ast.expr) -> Words:
        """The spellings of an expression that stands for a text or a path."""
        return self._once(node, items=False)

    def _once(self, node: ast.expr, *, items: bool) -> Words:
        """An expression read once; one that asks for itself is settled by nothing."""
        key = (id(node), items)
        got = self.said.get(key)
        if got is None:
            lost = (_lost(node),)
            if self.deep > _DEEPEST:
                return lost
            self.said[key] = lost
            self.deep += 1
            try:
                got = self._items(node) if items else self._value(node)
            finally:
                self.deep -= 1
            got = tuple(dict.fromkeys(got))[:MOST] or lost
            self.said[key] = got
        return got

    def _value(self, node: ast.expr) -> Words:
        match node:
            case ast.Constant(value=str(text)):
                return (text,)
            case ast.Constant(value=int(number)):
                return (str(number),)
            case ast.JoinedStr(values=parts):
                return _product([self.value(p) for p in parts], "")
            case ast.FormattedValue(value=inner):
                return self.value(inner)
            case ast.Name(id="__file__"):
                return ()
            case ast.Name():
                return self._of_name(node, items=False)
            case ast.BinOp(op=ast.Add(), left=left, right=right):
                return _product([self.value(left), self.value(right)], "")
            case ast.BinOp(op=ast.Div(), left=left, right=right):
                return _product([self.value(left), self.value(right)], "/")
            case ast.IfExp(body=body, orelse=orelse):
                return self.value(body) + self.value(orelse)
            case ast.BoolOp(values=values):
                return tuple([w for v in values for w in self.value(v)])
            case ast.Attribute():
                return self._attribute(node)
            case ast.Subscript():
                return self._subscript(node)
            case ast.Call():
                return self._called(node)
        return ()

    def _of_name(self, node: ast.Name, *, items: bool) -> Words:
        found = self._given(node)
        if found is None:
            return ()
        how, value = found
        if how not in ("is", "in"):
            return self._argument(how, node.id)
        if value is None:
            return ()
        return self.items(value) if items or how == "in" else self.value(value)

    def _attribute(self, node: ast.Attribute) -> Words:
        held = self.value(node.value)
        if node.attr == "parent":
            return tuple([_up(h) for h in held])
        if node.attr == "name":
            return tuple(
                [h if h.endswith(MADE) else h.rsplit("/", 1)[-1] for h in held]
            )
        return ()

    def _subscript(self, node: ast.Subscript) -> Words:
        match node:
            case ast.Subscript(
                value=ast.Attribute(attr="argv"), slice=ast.Constant(value=int(k))
            ):
                return tuple(self.argv[k - 1 : k]) if k > 0 else ()
            case ast.Subscript(
                value=ast.Attribute(attr="environ"), slice=ast.Constant(value=str(key))
            ):
                return self._variable(key)
            case ast.Subscript(
                value=ast.Attribute(attr="parents", value=path),
                slice=ast.Constant(value=int(k)),
            ):
                held = self.value(path)
                for _ in range(k + 1):
                    held = tuple([_up(h) for h in held])
                return held
            case ast.Subscript(value=ast.Name() | ast.List() | ast.Tuple()):
                return self.items(node.value)
        return ()

    def _variable(self, key: str) -> Words:
        got = expand(key)
        return self.sets.get(key) or ((got,) if got else ())

    def _called(self, node: ast.Call) -> Words:
        name, base, args = _name(node.func), _base(node.func), node.args
        if name in _TEMPORARY:
            return (f"/tmp/{MADE}",)
        if name == "gettempdir":
            return (expand("TMPDIR") or "/tmp",)
        if name in ("cwd", "getcwd"):
            return (self.cwd,) if self.cwd else ()
        if name == "home" or (name == "expanduser" and args and base == "path"):
            home = expand("HOME") or "~"
            held = self.value(args[0]) if args else (home,)
            return tuple([home + h[1:] if h[:1] == "~" else h for h in held])
        if name in ("Path", "PurePath", "PosixPath", "join") and args:
            if name == "join" and base != "path":
                return ()
            parts = [
                self.items(a.value) if isinstance(a, ast.Starred) else self.value(a)
                for a in args
            ]
            return _product(parts, "/")
        if name == "Path":
            return (self.cwd,) if self.cwd else ()
        if name in ("str", "fspath", "realpath", "abspath", "normpath", "quote"):
            return self.value(args[0]) if args else ()
        if name == "dirname" and args:
            return tuple([_up(h) for h in self.value(args[0])])
        if name in ("get", "getenv") and args and _text(args[0]):
            if name == "getenv" or base == "environ":
                got = self._variable(_text(args[0]))
                return got or (self.value(args[1]) if len(args) > 1 else ())
            return ()
        if not isinstance(node.func, ast.Attribute):
            return ()
        held = self.value(node.func.value)
        if name in _SAME:
            home = expand("HOME") or "~"
            whole = name == "expanduser"
            return tuple([home + h[1:] if whole and h[:1] == "~" else h for h in held])
        if name == "joinpath":
            return _product([held, *(self.value(a) for a in args)], "/")
        if name == "with_name" and args:
            return _product([tuple([_up(h) for h in held]), self.value(args[0])], "/")
        if name == "with_suffix" and args:
            roots = tuple([os.path.splitext(h)[0] for h in held])  # noqa: PTH122
            return _product([roots, self.value(args[0])], "")
        return ()

    # -- the things a loop goes over ---------------------------------------------

    def items(self, node: ast.expr) -> Words:
        """The spellings of each thing an expression holds."""
        return self._once(node, items=True)

    def _items(self, node: ast.expr) -> Words:
        match node:
            case ast.List(elts=held) | ast.Tuple(elts=held) | ast.Set(elts=held):
                parts = [
                    self.items(e.value) if isinstance(e, ast.Starred) else self.value(e)
                    for e in held
                ]
                return tuple([w for part in parts for w in part])
            case ast.Name():
                return self._of_name(node, items=True)
            case (
                ast.ListComp(elt=elt) | ast.SetComp(elt=elt) | ast.GeneratorExp(elt=elt)
            ):
                return self.value(elt)
            case ast.Dict(keys=keys):
                return tuple([w for k in keys if k for w in self.value(k)])
            case ast.BinOp(op=ast.Add(), left=left, right=right):
                return self.items(left) + self.items(right)
            case ast.Subscript(value=ast.Attribute(attr="argv"), slice=ast.Slice()):
                return tuple(self.argv)
            case ast.Subscript(value=held, slice=ast.Slice()):
                return self.items(held)
            case ast.Call():
                return self._listed(node)
        return self.value(node)

    def _listed(self, node: ast.Call) -> Words:
        name, args = _name(node.func), node.args
        if name in _LISTS and args:
            return self.items(args[0])
        if name == "listdir":
            return ("*",)
        if name == "scandir" and args:
            return _product([self.value(args[0]), ("*",)], "/")
        if not isinstance(node.func, ast.Attribute):
            return self.value(node)
        if name in ("glob", "iglob") and _base(node.func) == "glob" and args:
            return self.value(args[0])
        if name in ("glob", "rglob") and args:
            root, pattern = self.value(node.func.value), self.value(args[0])
            deep = _product([root, ("*",), pattern], "/") if name == "rglob" else ()
            return _product([root, pattern], "/") + deep
        if name == "iterdir":
            return _product([self.value(node.func.value), ("*",)], "/")
        if name in ("split", "splitlines") and not args:
            return tuple([w for h in self.value(node.func.value) for w in h.split()])
        return self.value(node)


def _end(node: ast.expr | ast.stmt) -> _Place:
    return (node.end_lineno or node.lineno, node.end_col_offset or 0)


def _up(path: str) -> str:
    return path if path.startswith("$") else os.path.dirname(path)  # noqa: PTH120


def _lost(node: ast.expr) -> str:
    """A piece the text does not settle, as it stands there."""
    text = ast.unparse(node) if not isinstance(node, ast.Tuple) else "..."
    return "$" + " ".join(text.split())[:60].replace("/", "|")


def _product(parts: list[Words], between: str) -> Words:
    """Every piece joined to every next one, as ``/`` joins paths or as text."""
    got: Words = ("",)
    for k, part in enumerate(parts):
        if between and k:
            got = tuple(
                [
                    m if m[:1] in ("/", "~") else f"{g.rstrip('/')}/{m}"
                    for g in got
                    for m in part
                ]
            )
        else:
            got = tuple([g + m for g in got for m in part])
        got = got[:MOST]
    return got


# -- code that only reads ----------------------------------------------------
#
# A list of what reads, never of what writes: whatever is not named here keeps the
# question to the owner.

_READ_MODULES = frozenset(
    "collections csv datetime functools glob hashlib itertools json math os pathlib"  # noqa: SIM905
    " pprint re sqlite3 stat sys textwrap time".split()
)
_READ_BUILTINS = frozenset(
    "abs all any bool bytes dict enumerate filter float format frozenset hex int"  # noqa: SIM905
    " isinstance iter len list map max min next open print range repr reversed round"
    " set slice sorted str sum tuple type zip Exception FileNotFoundError KeyError"
    " OSError ValueError __name__ __file__".split()
)
_READ_ATTRIBUTES = frozenset(
    # sqlite, of a read-only connection (``connect`` and ``execute`` are looked into)
    "Row close connect cursor description execute fetchall fetchmany fetchone"  # noqa: SIM905
    " row_factory"
    # texts and containers
    " add append appendleft casefold count decode encode endswith extend find format"
    " get index insert isdigit items join keys ljust lower lstrip most_common pop"
    " replace reverse rjust rsplit rstrip setdefault sort split splitlines startswith"
    " strip update upper values zfill"
    # files, as far as they are looked at
    " Path abspath argv as_posix basename cwd dirname environ exists expanduser"
    " expandvars getenv getmtime getsize glob home iglob is_dir is_file is_symlink"
    " isdir isfile iterdir listdir lstat name open parent parents parts path read"
    " read_bytes read_text readline readlines realpath relative_to relpath resolve"
    " rglob scandir sep splitext st_birthtime st_ctime st_mode st_mtime st_size stat"
    " stem suffix walk with_name with_suffix S_ISDIR S_ISREG"
    # what the reading is turned into
    " Counter DictReader I M DOTALL IGNORECASE MULTILINE OrderedDict S_IFMT chain"
    " compile date datetime dedent defaultdict deque dumps findall finditer"
    " fromtimestamp fullmatch group groupby groupdict groups hexdigest islice"
    " isoformat load loads localtime match md5 now pprint reader reduce search sha1"
    " sha256 sleep stderr stdin stdout strftime sub time timedelta timestamp timezone"
    " today total_seconds utc write flush ceil floor".split()
)
_PATH_CLASSES = frozenset(["Path", "PurePath"])
#: A read-only connection still writes a new file by ``VACUUM INTO``.
_ASKS_THE_STORE = re.compile(
    r"\s*(?:select|pragma|with)\b(?!.*\b(?:vacuum|attach)\b)", re.IGNORECASE | re.DOTALL
)


def only_reads(code: str) -> bool:
    """Whether a piece of Python can be seen to open nothing for writing and to start
    nothing. ``False`` for whatever is not plainly so."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            nodes = list(ast.walk(ast.parse(code)))
    except (SyntaxError, ValueError, RecursionError):
        return False
    bound: set[str] = set()
    called: dict[int, ast.Call] = {}
    for node in nodes:
        if isinstance(node, ast.Call):
            starred = any(isinstance(a, ast.Starred) for a in node.args)
            if starred or any(k.arg is None for k in node.keywords):
                return False  # nobody can count what it is given
            called[id(node.func)] = node
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            bound.add(node.id)
        elif isinstance(node, ast.arg):
            bound.add(node.arg)
        elif isinstance(node, ast.FunctionDef | ast.ExceptHandler) and node.name:
            bound.add(node.name)
        elif isinstance(node, ast.Import | ast.ImportFrom):
            module = getattr(node, "module", None)
            names = [module] if module else [one.name for one in node.names]
            if any(n.split(".")[0] not in _READ_MODULES for n in names):
                return False
            for one in node.names:
                if one.asname or (module and one.name not in _READ_ATTRIBUTES):
                    return False
                if module and one.name in ("open", "connect", "write", "replace"):
                    return False
                bound.add(one.name.split(".")[0])
    # a module is asked for its parts and nothing else: under another name (``o = os``,
    # ``[os][0]``) nobody knows what a call on it does
    asked = {id(n.value) for n in nodes if isinstance(n, ast.Attribute)} | set(called)
    for node in nodes:
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in bound and node.id not in _READ_BUILTINS:
                return False
            if node.id in _READ_MODULES | _PATH_CLASSES and id(node) not in asked:
                return False
            if node.id == "open" and not _opens_to_read(called.get(id(node)), 1):
                return False
        elif isinstance(node, ast.Attribute):
            if not _reads(node, called.get(id(node))):
                return False
    return True


def _plain(held: ast.expr) -> bool:
    """A plain name that is no module or class of paths, or ``Path(word)``."""
    if isinstance(held, ast.Name):
        return held.id not in {"os"} | _PATH_CLASSES
    return (
        isinstance(held, ast.Call)
        and isinstance(held.func, ast.Name)
        and held.func.id in _PATH_CLASSES
        and len(held.args) == 1
        and not held.keywords
        and isinstance(held.args[0], ast.Name | ast.Constant)
    )


def _reads(node: ast.Attribute, call: ast.Call | None) -> bool:
    name, base = node.attr, _base(node)
    if name not in _READ_ATTRIBUTES or not isinstance(node.ctx, ast.Load):
        return name == "row_factory"
    if name == "open":  # ``path.open()``; ``os.open`` takes flags
        return base != "os" and _opens_to_read(call, 0)
    if name == "replace":  # a text's takes two words, a path's one
        return call is not None and len(call.args) > 1 and _plain(node.value)
    if name in ("write", "flush"):
        return base in ("stdout", "stderr")
    if name == "connect":
        return call is not None and base == "sqlite3" and _read_only(call)
    if name == "execute":
        first = call.args[0] if call is not None and call.args else None
        return bool(_ASKS_THE_STORE.match(_text(first)))
    return True


def _opens_to_read(call: ast.Call | None, at: int) -> bool:
    if call is None or any(k.arg is None for k in call.keywords):
        return False
    if any(isinstance(a, ast.Starred) for a in call.args):
        return False
    modes = [
        *call.args[at : at + 1],
        *(k.value for k in call.keywords if k.arg == "mode"),
    ]
    return all(_text(m) and not set(_text(m)) & set("wax+") for m in modes)


def _read_only(call: ast.Call) -> bool:
    """``connect("file:...?mode=ro", uri=True)``, the mode written out."""
    uri = any(
        k.arg == "uri" and isinstance(k.value, ast.Constant) and k.value.value is True
        for k in call.keywords
    )
    if not uri or not call.args:
        return False
    said = call.args[0]
    parts = said.values if isinstance(said, ast.JoinedStr) else [said]
    texts = [_text(p) for p in parts]
    return (
        texts[0].startswith("file:")
        and bool(re.search(r"[?&]mode=ro(?:&[\w=&]*)?$", texts[-1]))
        and "mode=rw" not in "".join(texts)
    )
