# Method notes

A new way of reading cards is agreed on before it is built. The half page that is agreed on is
a METHOD NOTE, one Markdown file in this folder. `dev-guards check` refuses the file it is
about until the note allows it: at every commit, at a hand-back, at the merge, and in the test
suite, so on GitHub too.

## When one is needed

For every new file under `mtg-utils/src/mtg_utils/_card_ir/` or
`mtg-utils/src/mtg_utils/data/`. Files that stood there on 2026-12-23 are listed in
`mtg-utils/src/mtg_utils/_guards/before-2026-12-23.txt` and need none; that list may only
shrink. The mirror's generated modules and the card drawings need none either.

One note may name several files that are one method (a parser's folder: every file of it). A
file added to it later is a new line under `files:`, and a new ruling.

## Write the note first

1. Copy [`_template.md`](_template.md) to `<slug>.md` here and fill it in. `kind:` is
   - `parser`: code that reads a card's words or phase's tree;
   - `table`: a file somebody wrote by hand or by judgement;
   - `measured`: a data file a script wrote from counted games or cards. It names the script
     (`script:`) and gives each file's sha256 (`sha256:`, a list in the order of `files:`),
     and needs no ruling. A measured file edited by hand is refused: its sum is another. A
     file with one hand-written column is a `table`.
2. A `parser` or `table` note goes to a method checker while its verdict is `pending`: an agent
   that did not write it, searches for itself, and rules.
3. Then the file may be committed. The note alone, still pending, may be committed before.

## What its four parts say

- **WHAT IT DOES**: what goes in, what comes out, who reads it.
- **WHY NOTHING WE HAVE CAN DO IT**: the searches that were run and what they found. "Nothing
  fits" without them is no answer.
- **WHAT THE OWNER SAID ABOUT IT**: the decisions that touch it, by number, in your own words.
  THIS REPO IS PUBLIC: never quote the owner here, paraphrase and name the decision.
- **HOW IT ENDS**: what makes it unnecessary, and how we will notice.

## Who writes the verdict

The method checker alone, and only by

    cd <main checkout>/mtg-utils && uv run --offline dev-guards verdict <full path of the note> allowed "<why, in a line>"

with `allowed`, `refused` or `"ask the owner"` (it goes against something the owner said, or
nothing the owner said covers it). The command writes `verdict:`, `by:`, `date:` and `why:`
into the note and keeps the ruling outside the repo, under the text it was made on.
It writes no `allowed` on a note whose search in phase read only folders with no parser under
their `crates/` (a search there finds nothing whatever phase has), and says so where the note
names no folder.
`slice-kit merge` compares the two: a `verdict:` typed by hand, or a note changed after its
ruling, is refused, and the checker rules again. Whoever wrote the note, and the coordinator,
never run this command.
