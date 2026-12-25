# A card's own counts

On limited a card players were logged with is to read its own casts and uses, not its kind's. This holds what takes such
counts. No figure reads them yet, so none moves.

**One key a printed paragraph** (`unit_text.paragraph_key`, `unit_key`). Reminder text is left out; the card's name, its
short name and "this creature" are one word; symbols, dashes, quotes and spaces are written one way. The key is the start
of a hash, so nothing outside that file sees words. Two units of one paragraph share a key. It joins every one of the
5,113 lines an earlier search by likeness had joined. A card read by its faces (an
adventurer's halves, a Room's doors, a Plan's last line) answers on each as the whole card does; whose the card's casts are
is not settled here.

**A paragraph is counted once.** Of "when this enters and when you sacrifice it" the log cannot say which happened: the
arrival takes the card's casts, turn by turn, and the rest goes to the other events in equal parts. That split is ours.

**Who sets the line off is read from the typed unit**, one of three; of a paragraph's several units the strictest holds.

- `own`: the card's own cast, arrival, attack, block, hit, death, step, a payment of mana or a tap; a land count, a landfall
  and what an opponent does, since every deck has lands and an opponent; "if you attacked this turn", which any creature
  answers; energy, where the card's own lines bring the price once (their fixed amounts added up: Solstice Zealot); a price
  inside an effect, offered as the ability resolves. The count takes the place of the uses by turn.
- `ceiling`: it asks for something else its player has: a condition on their permanents, a partner by its name, two attackers
  or more, damage by a kind of source, a kind of creature the card is to be on; a kind given up, or exiled from the own
  graveyard ("a card" names no kind); energy the card does not bring (Roil Cartographer); a spell's price that was collected
  evidence, a bargain, casualty, surge or sneak. The count lowers a reading that is above it and never raises one.
- `printed only`: other cards set it off (spells cast, others entering, dying or attacking, discards, a second draw, being
  aimed at by its player's own spells). The count changes nothing.

**Where the log is short** (2026-12-25). It leaves triggers out, most of all those that go on the stack together, in some
releases nearly all of them. A kind of event it lists more than a twentieth short is counted by the event: "whenever this
creature attacks" by its declared attacks (CR 508.3a). A line that asks for more has its listed uses divided by the share
listed on the plain lines of its set. Where nobody can say that share, the count is a lower bound and its mark is `at least`,
whoever sets the line off: a reading below it comes up to it, one above it stands. The sheet says so beside the figure. The
half under which a share of other cards' events is not used, and the twentieth, are ours. The way it was counted, and the
shares: `docs/dev/methods/a-cards-own-counts-in-limited.md`.

**What a count holds.** A trigger with an "if" right after its event (CR 603.4) and an ability with "activate only if" (CR
602.5) are logged only where that held, so the condition, the gate that answers it and the row of its event are lifted; so
is a level, a solved Case or enough charge counters. What is asked as the ability resolves is asked again by itself (CR
608.2c). A condition that phase typed nowhere stays asked: such a reading can only be low. The count is of offers: the
share taken multiplies it, and where it is counted, the "if you do" or "when you do" of that "you may" is asked no more. An
"if you do" that follows no offer stays asked.

**Two boards for limited.** `BOARDS["limited"]` has the own counts on; `LIMITED`, which the other boards borrow from, has
not, and `body_presence.measured_board` hands out `LIMITED`. The two are equal in every other field and share the name.
A test puts made-up entries in and lowers every shared read of uses on the counted board: no figure of the others moves.
