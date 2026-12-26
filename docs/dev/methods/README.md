# Method notes

A table of card facts made by hand is agreed on before it is made: nobody would notice a wrong row. The
half page that is agreed on is a METHOD NOTE, one Markdown file in this folder. `dev-guards check` refuses
the file it is about until the note lets it stand: at every commit, at a hand-back, at the merge, and in
the test suite, so on GitHub too.

## When one is needed

For every new file under `mtg-utils/src/mtg_utils/data/`, but for the card drawings. The files that stood
there on 2026-12-23 are listed in `mtg-utils/src/mtg_utils/_guards/before-2026-12-23.txt` and need none;
that list may only shrink. A new parser file needs none: its review looks whether it holds patterns, or
one card's words. (Two notes here are of the old kind `parser`: they stay as they were ruled.)

Copy [`_template.md`](_template.md) to `<slug>.md` here and fill it in. `kind:` is

- `measured`: a script wrote the file from counted games or cards. The note names the script (`script:`)
  and gives each file's sha256 (`sha256:`, a list in the order of `files:`), and needs no ruling. A
  measured file edited by hand is refused: its sum is another.
- `table`: somebody wrote the file, or one column of it, by hand or by judgement. The note goes to a
  method checker while its verdict is `pending`: an agent that did not write it, searches for itself, and
  rules. Then the file may be committed; the note alone, still pending, may be committed before.

One note may name several files that are one method; a file added later is a new line and a new ruling.

## What its four parts say

- **WHAT IT DOES**: what goes in, what comes out, who reads it.
- **WHY NOTHING WE HAVE CAN DO IT**: the searches that were run and what they found. "Nothing fits"
  without them is no answer.
- **WHAT THE OWNER SAID ABOUT IT**: the decisions that touch it, by number, in your own words. THIS REPO
  IS PUBLIC: never quote the owner here.
- **HOW IT ENDS**: what makes it unnecessary, and how we will notice.

## Who writes the verdict

The method checker alone, never the author or the coordinator, and only by

    cd <main checkout>/mtg-utils && uv run --offline dev-guards verdict <full path of the note> allowed "<why, in a line>"

with `allowed`, `refused` or `"ask the owner"` (it goes against something the owner said, or nothing the
owner said covers it). The command writes the ruling into the note and keeps it outside the repo, under
the text it was made on.
It writes no `allowed` on a note whose search in phase read only folders with no parser under their `crates/`
(a search there finds nothing whatever phase has), and says so where the note names no folder.
`slice-kit merge` compares the two: a `verdict:` typed by hand, or a note changed
after its ruling, is refused, and the checker rules again.
