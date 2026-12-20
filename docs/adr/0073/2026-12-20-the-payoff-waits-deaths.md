## Amendment, 2026-12-20: the payoff waits: deaths

Plan value's second slice. The death, leave and sacrifice waits move onto the shared wait
links of "the payoff waits: casts": each `deaths.DeathWait` of a trigger unit is wrapped whole
on a `WaitLink` (`links/waits.py`), and `deaths.feeds` stays the one reading of which link
feeds it. The number, `links/plan_value.py`, gains the deaths: what a deck's cards add to its
death payoffs' waits beyond the average deck, netted (decision 104). It lives in ADR-0073
because ADR-0073 holds plan value; the links it reads are ADR-0070's.

### The owner's decisions it builds

- 103: the deaths move onto the shared wait machinery in slice 2 (this one).
- 104: a payoff's plan value is NETTED against the average deck; it can be negative.
- 106: the tuner's decisions read none of it (the readout and the value tests only).

### The facts (`WaitLink`)

`waits.unit_death_wait_links(tree, index, unit)` wraps each `DeathWait` of
`deaths.unit_death_waits` and `unit_leave_waits` (unchanged) as `WaitLink.death`, with its
`event` (`dies`, `leaves`, `sacrificed`, `exploited`), `whose`, `types`, `subtypes` and
`narrowed` copied, the trigger's `limit`, `nth`, `zones` and `optional` read as a cast wait's
are, and one new fact, `carrier`: the trigger watches only the creature the card is attached
to (`reads.trigger_watched`'s `AttachedTo`). Its supply is a card's leave links
(`deaths.card_leave_links`); `waits.feeds_death(link, wait)` is `deaths.feeds` on the wrapped
wait, less a link whose creature is a target its controller picks (`DeathLink.targeted`) and a
link whose player the caster picks (`DeathLink.giver` `target` or `chosen`: an edict at one
player, CR 115.1: "The targets are object(s) and/or player(s) the spell or ability will
affect"; read as the opponent's, the same reading; `each` and `opponents` stay). A
`batched` trigger (phase's typed flag: "Whenever one or more creatures you control die") is
the new fact `WaitLink.batched`: CR 603.2c, "An ability triggers only once each time its
trigger event occurs", so it is one firing for the group, not one a creature.

| rule (rules-lookup, CR of 2026-11-06) | what it settles |
|---|---|
| 700.4: "dies" means "is put into a graveyard from the battlefield" | a death wait is fed by a link to the graveyard (`deaths.feeds`) |
| 603.6c: leaves-the-battlefield abilities trigger when a permanent moves from the battlefield to another zone | a leave wait is fed by every leave link (`blinks=True`) |
| 603.10a: leaves-the-battlefield and sacrifice triggers look back in time (its example: an artifact's "whenever a creature dies" triggers for creatures destroyed with it) | a creature dying at the same time as the watcher still sets it off: no reading needed |
| 111.7: a token that changes zones sets its triggers off before it ceases to exist | a token's death is a death (the deaths anyway include them) |
| 701.21a: a sacrifice is its controller's own act and is not a destruction | a sacrifice wait is fed by a sacrifice alone; the payoff's own sacrifices of other creatures feed its own wait |
| 113.6: abilities of a permanent function while it is on the battlefield | a wait off the battlefield, or on a spell, is unsized |
| 301.5a, 303.4b: the equipped and the enchanted creature | a wait on the creature the card is attached to is unsized |

### The number

For a sized death wait w of payoff p: P(t) the share of seen copies of p out on own turn t
(`impact.turn_weights`; a commander's on `impact.on_curve`); A(t) the average deck's events,
the rate the own number of such a trigger reads: your creatures dying or leaving per round
(`Board.your_creatures_leaving`: measured on limited, E25; E24's one rate on Brawl and
Commander), for a sacrifice wait the board's stated `event_rate`; E(t) the deaths anyway, A(t)
times the deck's creature casts through t over the average deck's (`cost_impact.own_casts`
`creature`; none for a sacrifice wait), plus seen(s) x K_s x the share of s's supply on t, in
the games that reach it, over the deck's other copies s, with K_s the removal number on your
side (`impact.impact(s, board, "yours", accepts=waits.feeds_death)`, per seen copy). F_D =
sum P(t) E(t) + K_p (the payoff's own links that feed its own wait, counted once: they happen
while it is out); F_A = sum P(t) A(t); plan_w = V_f / F_A' x (F_D - F_A) as for the casts.
`plan_value(..., events=)` and `deck_plan(..., events=)` read one wait family's events
(`plan_value.CAST_EVENTS`, `DEATH_EVENTS`); the readout reads each family on its own.

Sized: yours, no limit, a battlefield trigger of a permanent, not the card's own death, not
the creature it is attached to, not a "one or more" trigger, a creature of no narrower kind
(a sacrifice of any type named), a unit some family sizes. A NONTOKEN narrowing is sized and
read as any creature (Grim Haruspex, Midnight Reaper: `tokens` is False and the deaths anyway
are counted with tokens in them, BEFORE 1). The carrier word comes before the whose words
(an Aura's "When enchanted creature dies" reads as the creature it is attached to); a
sacrifice wait any player's feeds has a word of its own, "permanents", not "creatures".
Words: "unsized: a 'one or more' wait"; "unsized: a wait any player's sacrifices set off";
"unsized: the card's own death"; "unsized: a wait on
the opponents' creatures"; "unsized: a wait any player's creatures set off"; "unsized: the
kind that dies is unread"; "unsized: a wait on the creature it is attached to"; and the casts'
"unsized: the trigger's limit is unread", "unsized: the wait works from outside the
battlefield", "unsized: the payoff is unread".

### Built from the shared reads, extended, never cloned

`deaths.unit_death_waits`, `unit_leave_waits`, `feeds`, `card_leave_links` and
`impact.impact(..., accepts=)` unchanged (the need pages' `need_reads.death_impact` reads the
same call); `reads.trigger_constraint_tag`, `trigger_constraint_n`, `trigger_watched`.

### The registry and the coverage words

`families.PLAN_FAMILIES` gains `PlanFamily("deaths", ...)` (its events, waits, supplies,
feeding rule, number, each input's standing), apart from `FAMILIES`: the coverage meter does
not move. The casts row passes `events=CAST_EVENTS`.

### The census

The played pool (nonland), recounted after the fix round: 687 cards with a death or leave
wait (5.20% of nonland play weight); sized 83 (0.83%); the card's own death 354 (2.86%); the
kind that dies 95 (0.45%); any player's creatures 57 (0.44%); the opponents' 32 (0.34%); the
creature it is attached to 27 (0.11%); the payoff unread 24 (0.16%); a "one or more" wait 12
(0.11%); a limit 8 (0.04%); any player's sacrifices 7 (0.02%); off the battlefield 2 (0.00%)
(a card under every word one of its waits has); no sized unit holds two death waits. No
`FAMILIES` figure moves.

### What the fix round changed

- `waits.feeds_death` drops a link whose `giver` is `target` or `chosen` (Diabolic Edict
  feeds no wait of yours now; Fleshbag Marauder's "each player" still does).
- A `batched` trigger is unsized with its own word (`WaitLink.batched`).
- The carrier check runs before the whose words; the sacrifice wait has its own word.
- The registry's `your_deaths` row and the scale's denominator say where they were measured
  (BEFORE 1, 5); the backlog item holds the denominator.

### Left out

The card's own death; the opponents' and any player's creatures; narrowed kinds and a wait
on the creature it is attached to; per-turn limits; tokens made as deaths anyway; a cap on
caused deaths; a kill spell aimed at your own (backlog: "Plan value, the deaths: what slice 2
left").

### BEFORE ANYTHING READS THIS NUMBER

1. The deaths anyway are scaled by the deck's creature CASTS (first casts, by arrival) over
   the average deck's (all casts, recasts included): a deck of fifteen 2-drops reads 1.24 to
   1.87 times the average from turn 4 to 14. The average's deaths (`Board.your_deaths`, E25)
   include tokens' deaths; the scale's casts do not (tokens are unread on the scale).
   On Brawl and Commander the scale's denominator is LIMITED's average deck
   (`own_casts`, measured on limited) against a 100-card deck on the board's own arrival
   with the commander on curve: the ratio R reads 3.10 (turn 2) down to 0.74 (turn 14) for
   30 two-drops and a 3-drop commander; the denominator is carried from limited.
2. The average deck's own sacrifices are inside `Board.your_deaths`, so a deck's sacrifices
   are counted beyond deaths that already hold the average's (a small positive bias).
3. A sacrifice wait nets against the stated `event_rate` (0.5 a turn) its own number reads:
   its plan part takes back most of an own number decks rarely earn.
4. The life parts of one unit are one plan part (your life gained and the opponents' lost
   added: slice 1's `_worths` reads the coverage row, whose life links carry no side).

## Merged (2026-12-20)

- The merge gate on `75c54eb15` (on main `843403050`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 0; none; cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (929ee93cbc2f)
- CI's checks (run the way CI sees the machine): 9 suites done, 23185 tests passed (19707, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Independent review (Opus) against real cards read from their oracle text: MERGE AFTER FIXES (an edict on a picked player fed your own death waits; a 'one or more' wait was sized once a death; the carrier's word); the fix round verified by a third agent (the Edict probe back at 2.105; plain waits identical to the parent); the census paragraph and the backlog's count corrected to the recount (83 sized) by the coordinator.
