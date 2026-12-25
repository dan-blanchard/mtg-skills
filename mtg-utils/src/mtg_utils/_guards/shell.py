"""The command words of a shell command, read the way the shell reads them.

``commands(text, cwd)`` gives every simple command in the order the shell would come to
it. Quoted text and heredoc bodies are text, never commands, but for the text a shell is
handed to run (``sh -c "..."``, ``eval``, ``bash <<E``) and the ``$( )`` and backticks
the shell runs inside double quotes. Leading assignments and wrappers (``nice``,
``env``, ``xargs``, ``uv run`` ...) are taken off, so ``words[0]`` is the program.

What the text itself settles is filled in: ``X=/tmp/a; rm -rf $X`` reads ``/tmp/a``, a
loop over written names gives each of them, ``$(mktemp -d)`` a path under ``$TMPDIR``,
``$(cat F)`` what stands in F, and ``. env.sh`` is read as the shell would read it. So
is a small script a shell is told to run (``file`` names it on its commands). What it
cannot settle stays as typed (``$X``, ``$(...)``). Not a full shell: a word it cannot
follow is kept as text, and nothing here ever runs anything.
"""

from __future__ import annotations

import os
import re
import stat
import sys

#: A word is a few spellings (a loop variable, ``{a,b}``); past this many the rest drop.
MOST = 48
DEEPEST = 6
MADE = "mktemp.made"
#: Files are read only this far: a list of settings, a short script.
MOST_READ = 32_000

_TMP_IS_A_LINK = sys.platform == "darwin"

_PLAIN = re.compile(r"[^\s'\"\\$`|&;()<>{}]+")
_NAME = re.compile(r"[A-Za-z_]\w*")
_SETS = re.compile(r"[A-Za-z_]\w*\+?=")
_BRACE = re.compile(r"\{([^\s{}'\"$`]*(?:,|\.\.)[^\s{}'\"$`]*)\}")
_BLANK = re.compile(r"(?:[ \t\r]|\\\n)+")
_REDIRECT = re.compile(r"(\d*|&)(>>\||>>|>\||>&|>|<<<|<<-|<<|<&|<>|<)")
_ENDS = re.compile(r"&&|\|\||;;|\|&|[;&|\n]")
_OPENERS = frozenset(
    "if then else elif do while until ! { } coproc fi done esac".split()  # noqa: SIM905
)
_SHELLS = frozenset(["sh", "bash", "zsh", "dash", "ksh"])
_SETTERS = frozenset(["export", "declare", "typeset", "local", "readonly"])
_VARIABLE = re.compile(r"(?<!\\)\$(?:(\w+)|\{(\w+)\})")
_EXEC = re.compile(r"\bexec\b.*@ARGV")

#: A wrapper's options that take a value; its other options stand alone.
_WRAPPERS = {
    "nice": "-n --adjustment",
    "env": "-u --unset -C --chdir -S",
    "time": "-o -f",
    "nohup": "",
    "command": "",
    "builtin": "",
    "noglob": "",
    "exec": "-a",
    "sudo": "-u -g -p -C -h",
    "xargs": "-n -P -I -J -L -s -d -E -R -S",
    "timeout": "-s --signal -k --kill-after",
    "gtimeout": "-s --signal -k --kill-after",
    "caffeinate": "-t -w",
    "stdbuf": "-i -o -e",
    "taskpolicy": "-c -d -g -t -l",
    "ionice": "-c -n -p",
    "arch": "",
    "setsid": "",
    "uvx": "--with --from --python -p",
}
_UV_RUN = (
    "--project --directory --with --with-requirements --with-editable --python -p"
    " --extra --group --env-file --index-url --default-index --index --color"
    " --config-file --cache-dir --package --no-group --only-group -m --module"
)


class Command:
    """One simple command.

    ``words`` is the first spelling of each word, ``alts`` all of them; ``sets`` the
    variables it runs with that the text set; ``writes`` the files it redirects into;
    ``reads`` the file on its stdin and ``here`` the text there; ``dir`` the folder it
    stands in (``None``: not known); ``fed`` the command whose output it reads;
    ``wraps`` the wrappers taken off; ``file`` the script it stands in, if it does;
    ``code`` the small program file python runs.
    """

    __slots__ = (
        "alts",
        "code",
        "dir",
        "fed",
        "file",
        "here",
        "reads",
        "sets",
        "wraps",
        "writes",
    )

    def __init__(self) -> None:
        self.alts: list[tuple[str, ...]] = []
        self.sets: dict[str, tuple[str, ...]] = {}
        self.writes: list[str] = []
        self.reads: str | None = None
        self.here: str | None = None
        self.dir: str | None = None
        self.fed: Command | None = None
        self.wraps: list[str] = []
        self.file: str | None = None
        self.code: str | None = None

    @property
    def words(self) -> list[str]:
        return [a[0] for a in self.alts]

    @property
    def name(self) -> str:
        """The program, without its folder."""
        return self.alts[0][0].rsplit("/", 1)[-1] if self.alts else ""

    def path(self, word: str) -> str | None:
        """A word as an absolute path, or ``None`` where the text does not settle it."""
        if word.startswith("~"):
            word = os.path.expanduser(word)  # noqa: PTH111 (text, not a file)
        if word.startswith(("$", "`", "<(", ">(")):
            return None
        if not word.startswith("/"):
            if self.dir is None:
                return None
            word = f"{self.dir}/{word}"
        flat = os.path.normpath(word)
        linked = _TMP_IS_A_LINK and (flat + "/").startswith("/tmp/")
        return f"/private{flat}" if linked else flat


class _Word:
    __slots__ = ("alts", "at", "bare")

    def __init__(self, at: int) -> None:
        self.alts: tuple[str, ...] = ("",)
        self.at = at
        self.bare = True  # nothing in it was quoted or filled in

    def add(self, more: tuple[str, ...]) -> None:
        if len(more) == 1:
            one = more[0]
            self.alts = tuple([a + one for a in self.alts])
        elif more:
            self.alts = tuple([a + m for a in self.alts for m in more][:MOST])


class _Reader:
    """One pass over one text. ``vars`` and ``dir`` move on as the shell's would."""

    def __init__(
        self,
        text: str,
        cwd: str | None,
        known: dict[str, tuple[str, ...]],
        out: list[Command],
        depth: int,
    ) -> None:
        self.s = text
        self.i = 0
        self.n = len(text)
        self.vars = known
        self.dir = cwd
        self.out = out
        self.depth = depth
        self.cases = 0
        #: Files this very text writes by a heredoc, for a script it runs further on.
        self.made: dict[str, str] = {}
        self.file: str | None = None
        self.waiting: list[tuple[Command, str, bool, bool]] = []

    # -- lists of commands -------------------------------------------------------

    def run(self, *, inside: bool = False) -> None:
        """Commands up to the end of the text, or to the ``)`` that closes this one."""
        fed: Command | None = None
        while self.i < self.n:
            got = self.simple(fed)
            fed = None
            if self.i >= self.n:
                break
            c = self.s[self.i]
            if c == ")":
                self.i += 1
                if inside:
                    return
                continue
            end = _ENDS.match(self.s, self.i)
            if end is None:
                self.i += 1
                continue
            self.i = end.end()
            if end.group() == "\n":
                self.bodies()
            elif end.group() in ("|", "|&"):
                fed = got
            elif end.group() == ";;":
                self.pattern()

    def bodies(self) -> None:
        """The heredoc bodies that begin on this line."""
        for command, mark, strip, quoted in self.waiting:
            start = self.i
            stop = self.n
            while self.i < self.n:
                eol = self.s.find("\n", self.i)
                eol = self.n if eol < 0 else eol
                line = self.s[self.i : eol]
                begins = self.i
                self.i = min(eol + 1, self.n)
                if (line.lstrip("\t") if strip else line) == mark:
                    stop = begins
                    break
            body = self.s[start:stop]
            if not quoted and "$" in body:
                body = _VARIABLE.sub(self.spelled, body)
            command.here = body
            for word in command.writes:
                path = command.path(word)
                if path and command.name in ("cat", ""):
                    self.made[path] = body
            if not quoted and ("$(" in body or "`" in body):
                self.substitutions(body)
            if command.name in _SHELLS and not _script(command.words):
                self.nested(body)
        self.waiting = []

    def spelled(self, found: re.Match[str]) -> str:
        """``$X`` in an unquoted heredoc, by what the text gave it."""
        got = self.known(found.group(1) or found.group(2))
        return got[0] if got else found.group()

    def substitutions(self, body: str) -> None:
        if self.depth < DEEPEST:
            inner = _Reader(body, self.dir, self.vars, self.out, self.depth + 1)
            inner.file, inner.made = self.file, self.made
            inner.quoted(_Word(0), end="")

    def nested(
        self,
        text: str,
        known: dict[str, tuple[str, ...]] | None = None,
        file: str | None = None,
    ) -> None:
        if self.depth < DEEPEST:
            held = dict(known or self.vars)
            inner = _Reader(text, self.dir, held, self.out, self.depth + 1)
            inner.file, inner.made = file or self.file, self.made
            inner.run()

    def sourced(self, path: str | None) -> None:
        """``. file``: its commands run here, and its variables and ``cd`` stay."""
        text = self.made.get(path or "") or _small(path)
        if text and self.depth < DEEPEST:
            inner = _Reader(text, self.dir, self.vars, self.out, self.depth + 1)
            inner.file, inner.made = path, self.made
            inner.run()
            self.dir = inner.dir

    # -- one command -------------------------------------------------------------

    def simple(self, fed: Command | None) -> Command | None:
        command = Command()
        words: list[_Word] = []
        while self.i < self.n:
            blank = _BLANK.match(self.s, self.i)
            if blank:
                self.i = blank.end()
                continue
            c = self.s[self.i]
            if c == "#":
                eol = self.s.find("\n", self.i)
                self.i = self.n if eol < 0 else eol
                continue
            redirect = _REDIRECT.match(self.s, self.i)
            if redirect and self.s[redirect.end() : redirect.end() + 1] != "(":
                self.redirect(command, redirect)
                continue
            if c == "(" and self.paren(words):
                continue
            if c in ";&|\n)":
                break
            at = self.i
            word = self.word()
            if self.i == at:  # nothing read: step over it, never stand still
                self.i += 1
                continue
            if not words and word.bare and word.alts[0] in _OPENERS:
                continue
            words.append(word)
            if len(words) == 1 and word.bare and word.alts[0] == "[[":
                self.skip("]]")
            elif word.bare and word.alts[0] == "in" and words[0].alts[0] == "case":
                words.clear()
                self.cases += 1
                self.pattern()
        return self.finish(command, words, fed)

    def paren(self, words: list[_Word]) -> bool:
        """A ``(`` where a word would start: a subshell, a function's ``()``, ``((``."""
        if self.s.startswith("((", self.i) and not words:
            self.skip("))")
            return True
        self.i += 1
        if words:  # `name()`, or a pattern's bracket: the words so far are no command
            close = self.s.find(")", self.i)
            if close >= 0 and not self.s[self.i : close].strip():
                self.i = close + 1
            words.clear()
            return True
        where, known = self.dir, self.vars
        self.vars = dict(known)
        self.run(inside=True)
        self.dir, self.vars = where, known
        return True

    def pattern(self) -> None:
        """Step over the ``pat)`` of a ``case``: it is no command."""
        ahead = re.compile(r"\s*").match(self.s, self.i)
        at = ahead.end() if ahead else self.i
        if self.s.startswith("esac", at):
            self.cases -= 1
        elif self.cases > 0:
            self.skip(")")

    def skip(self, end: str) -> None:
        at = self.s.find(end, self.i)
        self.i = self.n if at < 0 else at + len(end)

    def redirect(self, command: Command, found: re.Match[str]) -> None:
        self.i = found.end()
        blank = _BLANK.match(self.s, self.i)
        if blank:
            self.i = blank.end()
        op = found.group(2)
        raw = self.i
        word = self.word()
        text = word.alts[0]
        if op in ("<<", "<<-"):
            quoted = any(q in self.s[raw : self.i] for q in "'\"\\")
            self.waiting.append((command, text, op == "<<-", quoted))
        elif op == "<<<":
            command.here = text
        elif op == "<":
            command.reads = text
        elif ">" in op and not (op == ">&" and (text.isdigit() or text == "-")):
            command.writes += word.alts

    def finish(
        self, command: Command, words: list[_Word], fed: Command | None
    ) -> Command | None:
        sets: dict[str, tuple[str, ...]] = {}
        at = 0
        while at < len(words) and self.assigns(words[at], sets):
            at += 1
        rest = words[at:]
        if not rest:
            self.vars.update(sets)
            if command.writes or command.here or command.reads or self.waiting:
                command.dir, command.file = self.dir, self.file
                self.out.append(command)
                return command
            return None
        first = rest[0].alts[0]
        if first == "for" and rest[0].bare and len(rest) > 1:
            values = [a for w in rest[3:] for a in w.alts]
            self.vars[rest[1].alts[0]] = tuple(values[:MOST]) or ("$@",)
            return None
        if first == "case" and rest[0].bare:
            return None
        if first in _SETTERS:
            for w in rest[1:]:
                self.assigns(w, self.vars)
        command.dir, command.file = self.dir, self.file
        command.fed = fed
        command.sets = {**self.vars, **sets}
        command.alts = [w.alts for w in rest]
        unwrap(command)
        self.out.append(command)
        self.follow(command)
        return command

    def assigns(self, word: _Word, into: dict[str, tuple[str, ...]]) -> bool:
        found = _SETS.match(word.alts[0])
        if not found or not _SETS.match(self.s, word.at):
            return False
        name = found.group().rstrip("+=")
        values = [a[found.end() :] for a in word.alts]
        into[name] = tuple([_home(v) for v in values])
        return True

    def follow(self, command: Command) -> None:
        """What a command does to the reading: ``cd``, and the text a shell runs."""
        words = command.words
        name = command.name
        if name in ("cd", "pushd"):
            goes = [w for w in words[1:] if not w.startswith("-") or w == "-"]
            self.dir = command.path(goes[0]) if goes else expand("HOME")
            if goes and goes[0] == "-":
                self.dir = None
        elif name in _SHELLS:
            for k, w in enumerate(words[1:], 1):
                if w.startswith("-") and w.endswith("c") and k + 1 < len(words):
                    self.nested(words[k + 1], command.sets)
                    break
                if not w.startswith("-") and words[k - 1] != "-o":
                    self.script(command, w)
                    break
        elif name in (".", "source") and len(words) > 1:
            self.sourced(command.path(words[1]))
        elif words and words[0].endswith(".sh"):
            self.script(command, words[0])
        elif name.endswith(".py") or (name.startswith("python") and len(words) > 1):
            self.python(command)
        elif words and "/" in words[0]:
            self.program(command)
        elif name == "read" and command.fed is not None:
            listed = _lists_programs(command.fed)
            got = (f"$({listed})",) if listed else _from_stdin(command)
            for w in words[1:] if got != _UNKNOWN else ():
                self.vars[w] = got
        elif name == "eval":
            self.nested(" ".join(words[1:]), command.sets)
        elif name == "find":
            self.found(command)

    def script(self, command: Command, word: str) -> None:
        path = command.path(word)
        text = self.made.get(path or "") or _small(path)
        if text:
            self.nested(text, command.sets, path)

    def python(self, command: Command) -> None:
        """The text of the program python is given to run, where it is a small file."""
        what, at = python_runs(command.words)
        path = command.path(command.words[at]) if what == "file" else None
        if path:
            command.code = self.made.get(path) or _small(path)

    def program(self, command: Command) -> None:
        """A file run by its path: a script of the shell's or of Python's by its first
        line, where it is a small one."""
        path = command.path(command.words[0])
        text = self.made.get(path or "") or _small(path) or ""
        first = text[:80].partition("\n")[0]
        if not first.startswith("#!"):
            return
        if "python" in first:
            command.code = text
        elif first.rstrip().endswith("sh"):
            self.nested(text, command.sets, path)

    def found(self, command: Command) -> None:
        """``find <roots> -exec cmd {} +``: ``cmd`` with each root's files."""
        words = command.words
        roots = _finds(command) or ("$found",)
        for k, w in enumerate(words):
            if w not in ("-exec", "-execdir", "-ok"):
                continue
            inner = Command()
            inner.dir, inner.sets, inner.file = command.dir, command.sets, command.file
            inner.wraps.append("find")
            for alt in command.alts[k + 1 :]:
                if alt[0] in (";", "+"):
                    break
                inner.alts.append(roots if alt[0] == "{}" else alt)
            if inner.alts:
                unwrap(inner)
                self.out.append(inner)
                self.follow(inner)

    # -- one word ----------------------------------------------------------------

    def word(self) -> _Word:
        word = _Word(self.i)
        s = self.s
        while self.i < self.n:
            plain = _PLAIN.match(s, self.i)
            if plain:
                text = plain.group()
                if self.i == word.at:
                    text = _home(text)
                word.add((text,))
                self.i = plain.end()
                continue
            c = s[self.i]
            if c == "'":
                end = s.find("'", self.i + 1)
                end = self.n if end < 0 else end
                word.add((s[self.i + 1 : end],))
                word.bare = False
                self.i = end + 1
            elif c == '"':
                self.i += 1
                word.bare = False
                self.quoted(word, end='"')
            elif c == "\\":
                if s[self.i + 1 : self.i + 2] != "\n":
                    word.add((s[self.i + 1 : self.i + 2],))
                self.i += 2
            elif c in "$`":
                word.bare = False
                self.dollar(word)
            elif c == "{":
                self.brace(word)
            elif c == "}":
                word.add(("}",))
                self.i += 1
            elif c in "<>" and s[self.i + 1 : self.i + 2] == "(":
                self.i += 2
                self.inner()
                word.add((f"{c}(...)",))
            elif c == "(" and _SETS.fullmatch(s, word.at, self.i):
                self.i += 1
                self.array(word)
            else:
                break
        return word

    def array(self, word: _Word) -> None:
        """``A=(x y)``: each of them a spelling of ``$A``."""
        held: list[str] = []
        while self.i < self.n and self.s[self.i] != ")":
            blank = _BLANK.match(self.s, self.i)
            at = self.i
            if blank:
                self.i = blank.end()
                continue
            held += self.word().alts
            if self.i == at:
                self.i += 1
        self.i += 1
        word.add(tuple([h for h in held if h][:MOST]) or ("",))

    def brace(self, word: _Word) -> None:
        found = _BRACE.match(self.s, self.i)
        if not found:
            word.add(("{",))
            self.i += 1
            return
        body = found.group(1)
        word.add(tuple(body.split(",")) if "," in body else (body.split("..")[0],))
        self.i = found.end()

    def quoted(self, word: _Word, *, end: str) -> None:
        """Text up to ``end``; only ``$`` and backticks mean anything in it."""
        s = self.s
        start = self.i
        while self.i < self.n:
            c = s[self.i]
            if c == end:
                break
            if c == "\\" and s[self.i + 1 : self.i + 2] in ('"', "\\", "$", "`", "\n"):
                word.add((s[start : self.i],))
                self.i += 1
                start = self.i
                self.i += 1
            elif c in "$`":
                word.add((s[start : self.i],))
                self.dollar(word)
                start = self.i
            else:
                self.i += 1
        word.add((s[start : self.i],))
        self.i += 1

    def dollar(self, word: _Word) -> None:
        s = self.s
        if s[self.i] == "`":
            self.i += 1
            start = self.i
            while self.i < self.n and s[self.i] != "`":
                self.i += 2 if s[self.i] == "\\" else 1
            text = s[start : self.i].replace("\\`", "`")
            self.i += 1
            word.add(self.value(text))
            return
        ahead = s[self.i + 1 : self.i + 2]
        if ahead == "(":
            if s.startswith("$((", self.i):
                self.skip("))")
                word.add(("$((...))",))
                return
            self.i += 2
            word.add(self.inner())
        elif ahead == "{":
            self.parameter(word)
        elif ahead == "'":
            end = s.find("'", self.i + 2)
            end = self.n if end < 0 else end
            word.add((s[self.i + 2 : end],))
            self.i = end + 1
        elif ahead == "$":  # the shell's own number: settled, whatever it is
            word.add(("PID",))
            self.i += 2
        else:
            name = _NAME.match(s, self.i + 1)
            if name:
                word.add(self.known(name.group()) or (f"${name.group()}",))
                self.i = name.end()
            else:
                size = 2 if ahead and ahead in "0123456789@*#?$!-" else 1
                word.add((s[self.i : self.i + size],))
                self.i += size

    def parameter(self, word: _Word) -> None:
        close = self.i + 2
        deep = 1
        while close < self.n and deep:
            deep += {"{": 1, "}": -1}.get(self.s[close], 0)
            close += 1
        body = self.s[self.i + 2 : close - 1]
        self.i = close
        held = body[1:] if body[:1] == "=" else body  # zsh's `${=X}`
        name = _NAME.match(held)
        if not name:
            word.add((f"${{{body}}}",))
            return
        got, rest = self.known(name.group()), held[name.end() :]
        if got and (rest in ("", "[@]", "[*]") or rest[:2] in (":-", ":=", ":?")):
            word.add(got)
        elif got is None and rest[:2] in (":-", ":="):
            word.add((rest[2:],))
        elif got and rest[:1] in ("%", "#"):
            word.add(tuple([_cut(g, rest) for g in got]))
        else:
            word.add((f"${{{body}}}",))

    def known(self, name: str) -> tuple[str, ...] | None:
        if name in self.vars:
            return self.vars[name]
        if name == "PWD":
            return (self.dir,) if self.dir else None
        got = expand(name)
        return (got,) if got else None

    def inner(self) -> tuple[str, ...]:
        """The commands of a ``$(`` up to its ``)``, and what it is worth as a word."""
        start = self.i
        if self.depth >= DEEPEST:
            self.skip(")")
            return ("$(...)",)
        first = len(self.out)
        inner = _Reader(self.s, self.dir, dict(self.vars), self.out, self.depth + 1)
        inner.i, inner.file, inner.made = start, self.file, self.made
        inner.run(inside=True)
        self.i = inner.i
        return self.worth(first, self.s[start : inner.i - 1])

    def value(self, text: str) -> tuple[str, ...]:
        first = len(self.out)
        self.nested(text)
        return self.worth(first, text)

    def worth(self, first: int, text: str) -> tuple[str, ...]:
        got = _output(self.out[-1]) if self.out[first:] else ()
        return got or (f"$({text[:80]})",)


def _output(ran: Command) -> tuple[str, ...]:
    """What a ``$( )`` that ends with this command stands for, where that is plain."""
    words, name = ran.words, ran.name
    if name == "mktemp":
        return (_made(words[1:]),)
    if name == "pwd" and ran.dir:
        return (ran.dir,)
    if name in ("dirname", "basename", "realpath") and len(words) == 2:
        path = words[1]
        if path.startswith("$"):
            return ()
        if name == "realpath":
            return (path,)
        return ((os.path.dirname if name == "dirname" else os.path.basename)(path),)
    if (name == "cat" and len(words) == 2) or (not words and ran.reads):
        text = _small(ran.path(ran.reads or words[1])) or ""
        return tuple(text.split()[:MOST])
    return ()


def _cut(value: str, rest: str) -> str:
    """``${X%pat}``, ``${X%%pat}``, ``${X#pat}``, ``${X##pat}``."""
    import fnmatch

    long = rest[:2] in ("%%", "##")
    pattern = rest[2 if long else 1 :]
    ends = range(len(value) + 1)
    if rest[0] == "%":
        for k in ends if long else reversed(ends):
            if fnmatch.fnmatchcase(value[k:], pattern):
                return value[:k]
    else:
        for k in reversed(ends) if long else ends:
            if fnmatch.fnmatchcase(value[:k], pattern):
                return value[k:]
    return value


def _small(path: str | None) -> str | None:
    """The text of a small file, or ``None``."""
    if not path:
        return None
    try:
        held = os.stat(path)  # noqa: PTH116
        if not stat.S_ISREG(held.st_mode) or held.st_size > MOST_READ:
            return None
        with open(path, encoding="utf-8", errors="replace") as f:  # noqa: PTH123
            return f.read()
    except OSError:
        return None


def _made(words: list[str]) -> str:
    """Where ``mktemp`` puts what it makes: its template, else ``$TMPDIR``."""
    place = expand("TMPDIR") or "/tmp"
    free: list[str] = []
    skip = False
    for w in words:
        if skip:
            skip = False
        elif w in ("-t", "-p"):
            skip = w == "-t"
        elif not w.startswith("-"):
            free.append(w)
    if free and "/" in free[-1]:
        return free[-1]
    return f"{place.rstrip('/')}/{MADE}"


def expand(name: str) -> str | None:
    """The few names whose value the hook shares with the shell it speaks for."""
    if name in ("HOME", "TMPDIR", "USER", "CLAUDE_JOB_DIR"):
        return os.environ.get(name)
    return None


def _home(text: str) -> str:
    if text == "~" or text.startswith("~/"):
        return (expand("HOME") or "~") + text[1:]
    return text


def python_runs(words: list[str]) -> tuple[str, int]:
    """What a Python command runs, ``file``, ``module``, ``code`` or ``stdin``, and
    which of its words says so."""
    if words and words[0].endswith(".py"):
        return "file", 0
    at = 1
    while at < len(words):
        w = words[at]
        if w == "-":
            break
        if not w.startswith("-"):
            return "file", at
        if not w.startswith("--"):
            if w.endswith("c"):
                return "code", at + 1
            if w.endswith("m"):
                return "module", at + 1
            at += w in ("-X", "-W")
        at += 1
    return "stdin", min(at, len(words) - 1)


def _lists_programs(command: Command) -> str:
    """The program in a pipe that lists running ones by a name: ``pgrep`` (with ``-P
    <number>`` alone it lists one program's children), or ``ps |``."""
    fed: Command | None = command
    while fed is not None:
        if fed.name == "ps":
            return "ps |"
        if fed.name == "pgrep" and not (len(fed.words) == 3 and fed.words[1] == "-P"):
            return "pgrep"
        fed = fed.fed
    return ""


def _script(words: list[str]) -> str | None:
    """The file a shell is told to run, if it is."""
    for w in words[1:]:
        if w.startswith("-") and w.endswith("c"):
            return None
        if not w.startswith("-"):
            return w
    return None


def roots_of(command: Command) -> list[str]:
    """The folders a ``find`` walks."""
    roots: list[str] = []
    for alt in command.alts[1:]:
        if alt[0] in ("-H", "-L", "-P", "-E", "-X", "-x", "-s"):
            continue
        if alt[0].startswith(("-", "(", "!")):
            break
        roots += alt
    return roots or ["."]


def _finds(command: Command) -> tuple[str, ...]:
    """What a ``find`` hands on: what lies in its folders, by the name it asks for."""
    words = command.words

    def option(name: str) -> str:
        return words[words.index(name) + 1] if name in words[:-1] else ""

    name = option("-name") or ("a-file" if option("-type") == "f" else "")
    ends = (
        [f"/{name}", f"/*/{name}"]
        if name
        else ["/*"]
        if "-mindepth" in words
        else ["", "/*"]
    )
    return tuple([r + end for r in roots_of(command) for end in ends])


def unwrap(command: Command) -> None:
    """Take the wrappers off the front; ``sets`` takes what ``env`` assigns."""
    while command.alts:
        name = command.name
        at = _after(command, name)
        if at is None or at >= len(command.alts):
            return
        command.wraps.append(name)
        del command.alts[:at]
        if name == "xargs":
            command.alts.append(_from_stdin(command))


def _after(command: Command, name: str) -> int | None:
    """Where the wrapped command starts, or ``None`` for no wrapper."""
    words = command.words
    if name == "perl" and words[1:2] == ["-e"] and _EXEC.search(" ".join(words[2:3])):
        return 4 if "shift" in words[2] else 3
    at = 1
    if name == "uv" and "run" in words[1:4]:
        at = words.index("run") + 1
        takes = _UV_RUN.split()
    elif name in _WRAPPERS:
        takes = _WRAPPERS[name].split()
    else:
        return None
    if name == "command" and words[1:2] and words[1] in ("-v", "-V"):
        return None
    while at < len(words):
        w = words[at]
        if name in ("env", "sudo") and _SETS.match(w):
            key, _, value = w.partition("=")
            command.sets[key.rstrip("+")] = (_home(value),)
        elif w in ("-m", "--module") and name == "uv":
            return at + 1
        elif w in takes:
            at += 1
        elif not w.startswith("-") or w == "-":
            break
        at += 1
    if name in ("timeout", "gtimeout"):
        at += 1  # its duration
    return at


_UNKNOWN = ("$(xargs)",)


def _inside(folder: str | None, name: str) -> list[str]:
    try:
        return sorted(p.name for p in os.scandir(folder)) if folder else [name]
    except OSError:  # a file, a glob, or nothing yet
        return [name]


def _from_stdin(command: Command) -> tuple[str, ...]:
    """What ``xargs`` or ``read`` is handed, where the command before it says."""
    fed = command.fed
    if fed is not None and fed.name == "find":
        return _finds(fed)[:MOST]
    if fed is not None and fed.name in ("ls", "echo", "printf"):
        got = [a for alt in fed.alts[1:] for a in alt if not a.startswith("-")]
        flags = "".join(a for alt in fed.alts[1:] for a in alt if a.startswith("-"))
        if fed.name == "ls" and "d" not in flags:  # it says the names inside
            got = [one for a in got or ["."] for one in _inside(fed.path(a), a)]
        if got:
            return tuple(got[:MOST])
    return _UNKNOWN


def commands(text: str, cwd: str | None = None) -> list[Command]:
    """Every simple command of a shell command, in the shell's order."""
    out: list[Command] = []
    _Reader(text, cwd, {}, out, 0).run()
    return [c for c in out if c.alts or c.writes]
