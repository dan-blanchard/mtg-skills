"""The command words of a shell command, read the way the shell reads them.

``commands(text, cwd)`` gives every simple command in the order the shell would come to
it. Quoted text and here-documents are text, never commands, but for the words a shell
is handed to run (``sh -c "..."``, ``eval``) and the ``$( )`` and backticks the shell
runs inside double quotes. What a script or a program does is not read. Leading
assignments and wrappers (``nice``, ``env``, ``xargs``, ``uv run``) are taken off, so
``words[0]`` is the program; ``room.py run ... --`` gives the command it starts too.

What the text itself settles is filled in: ``X=/tmp/a; rm -rf $X`` reads ``/tmp/a``, a
loop over written names gives each of them, ``$(mktemp -d)`` a path under ``$TMPDIR``;
``. env.sh`` gives the variables that small file sets, and nothing it runs. What it
cannot settle stays as typed (``$X``, ``$(...)``). Not a full shell: a word it cannot
follow is kept as text, and nothing here ever runs anything.
"""

from __future__ import annotations

import os
import re
import sys

#: A word is a few spellings (a loop variable, ``{a,b}``); past this many the rest drop.
MOST = 48
DEEPEST = 6
#: A file is read only as far as this: a list of settings, a short script.
MOST_READ = 32_000
MADE = "mktemp.made"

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
    ``wraps`` the wrappers taken off.
    """

    __slots__ = (
        "alts",
        "dir",
        "fed",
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
        self.waiting = []

    def spelled(self, found: re.Match[str]) -> str:
        """``$X`` in an unquoted heredoc, by what the text gave it."""
        got = self.known(found.group(1) or found.group(2))
        return got[0] if got else found.group()

    def nested(self, text: str, known: dict[str, tuple[str, ...]]) -> None:
        if self.depth < DEEPEST:
            _Reader(text, self.dir, dict(known), self.out, self.depth + 1).run()

    def sourced(self, path: str | None) -> None:
        """``. file``: its variables and its ``cd`` stay; what it runs is not judged."""
        if self.depth < DEEPEST:
            inner = _Reader(_text(path), self.dir, self.vars, [], self.depth + 1)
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
                command.dir = self.dir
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
        command.dir = self.dir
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
                    break
        elif name in (".", "source") and len(words) > 1:
            self.sourced(command.path(words[1]))
        elif name == "read" and command.fed is not None:
            listed = _lists_programs(command.fed)
            got = (f"$({listed})",) if listed else _from_stdin(command)
            for w in words[1:] if got != _UNKNOWN else ():
                self.vars[w] = got
        elif name == "eval":
            self.nested(" ".join(words[1:]), command.sets)
        elif name == "find":
            self.found(command)
        elif "--" in words and any(w.endswith("/room.py") for w in words[:4]):
            self.started(command, command.alts[words.index("--") + 1 :])

    def found(self, command: Command) -> None:
        """``find <roots> -exec cmd {} +``: ``cmd`` with each root's files."""
        words = command.words
        roots = _finds(command) or ("$found",)
        for k, w in enumerate(words):
            if w not in ("-exec", "-execdir", "-ok"):
                continue
            end = next((n for n, w in enumerate(words) if n > k and w in ";+"), None)
            alts = command.alts[k + 1 : end]
            self.started(command, [roots if a[0] == "{}" else a for a in alts])

    def started(self, command: Command, alts: list[tuple[str, ...]]) -> None:
        """A command that stands in the words of the one that starts it."""
        inner = Command()
        inner.dir, inner.sets, inner.alts = command.dir, command.sets, alts
        if alts:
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
        inner.i = start
        inner.run(inside=True)
        self.i = inner.i
        return self.worth(first, self.s[start : inner.i - 1])

    def value(self, text: str) -> tuple[str, ...]:
        first = len(self.out)
        self.nested(text, self.vars)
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


def _text(path: str | None) -> str:
    """The start of a file, or nothing."""
    if not (path and os.path.isfile(path) and os.access(path, os.R_OK)):  # noqa: PTH113
        return ""
    with open(path, encoding="utf-8", errors="replace") as f:  # noqa: PTH123
        return f.read(MOST_READ)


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

    name = option("-name")
    if option("-type") == "f":
        ends = ["/**/a-file"]
    elif name:
        flat = option("-maxdepth") in ("0", "1")
        ends = [f"/{name}"] if flat else [f"/{name}", f"/**/{name}"]
    else:
        ends = ["/*"] if "-mindepth" in words else ["", "/*"]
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


def _from_stdin(command: Command) -> tuple[str, ...]:
    """What ``xargs`` or ``read`` is handed, where the command before it says."""
    fed = command.fed
    if fed is not None and fed.name == "find":
        return _finds(fed)[:MOST]
    if fed is not None and fed.name in ("ls", "echo", "printf"):
        got = [a for alt in fed.alts[1:] for a in alt if not a.startswith("-")]
        flags = "".join(a for alt in fed.alts[1:] for a in alt if a.startswith("-"))
        if got and (fed.name != "ls" or "d" in flags):  # else names in a folder
            return tuple(got[:MOST])
    return _UNKNOWN


def commands(text: str, cwd: str | None = None) -> list[Command]:
    """Every simple command of a shell command, in the shell's order."""
    out: list[Command] = []
    _Reader(text, cwd, {}, out, 0).run()
    return [c for c in out if c.alts or c.writes]


def with_scripts(ran: list[Command]) -> list[Command]:
    """The commands of a finished step, and those of each shell script it ran: what was
    looked up or committed is written down by them. No step is judged by a script."""
    out: list[Command] = []
    for command in ran:
        out.append(command)
        words = command.words[command.name in _SHELLS :]
        file = next((w for w in words if not w.startswith("-")), "")
        if file.endswith(".sh"):
            out += commands(_text(command.path(file)), command.dir)
    return out
