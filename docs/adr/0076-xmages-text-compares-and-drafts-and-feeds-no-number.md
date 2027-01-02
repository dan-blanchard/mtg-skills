# XMage's text compares and drafts, and feeds no number

Our own parser reads the sentences phase leaves unread, by a rule for each pattern
(`.claude/skills/parser-rules/SKILL.md`). Two things were slow: finding the form our records have
for a sentence, and noticing that a rule reads a card wrong. The XMage engine has a file of code for
nearly every card, most of it put together from shared classes, so its files say what a card's
sentences mean in a form a program can read.

**Decision** (the owner, 2027-01-01, decision 282; the shape of the tool is ours):

1. **`xmage-kit` reads XMage's card files as text**, from a folder outside the repository. Nothing of
   it is compiled or run, and nothing of its text comes into the repository: only the names of its
   classes and the order of their arguments, in `_xmage/pieces/`.
2. **It compares and it drafts.** It shows every card that uses a class beside our records
   (`examples`), what we and XMage read differently (`compare`), and a start for a record we lack
   (`draft`). It writes no card data, nothing in production imports it, and no number reads it.
3. **The printed card and the rules decide every difference.** Of the first forty-four, 24 were XMage's
   mistakes, 11 ours, and 9 neither's. So the pre-review shows new differences to the reviewer
   and never sends a slice back for one.
4. **Nothing is guessed.** An ability with one piece nobody mapped is skipped whole and counted under
   the piece's name; a draft has a hole there. A draft is headed "checked by nobody", and a rule is
   written from the card.
5. **A piece is proved on cards**: read beside our records on every card that has it, each difference
   sorted by hand, and never fitted to our record against the card.

**Considered and not done**: feeding XMage's reading into our records where ours is missing (its
mistakes would come in unseen, and phase could not take them over); a mapping learned by a program
from our own records (it would agree with our mistakes); a list of judged differences (the base's own
run is the list); reading the code written for one card alone.

**Consequences**: a developer without XMage's text loses nothing: the command ends with 2 and says
that nothing was compared, and the tests use a folder of their own making. XMage's licence (MIT) asks
for its notice wherever its code is ported, so a draft prints it. The manual is
[`docs/xmage-kit.md`](../xmage-kit.md).
