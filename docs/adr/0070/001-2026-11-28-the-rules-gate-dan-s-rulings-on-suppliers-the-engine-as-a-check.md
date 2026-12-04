## Amendment, 2026-11-28: the rules gate, Dan's rulings on suppliers, the engine as a check

**A gate on the rules side.** The roster gate proved every phase effect was classified. Nothing
proved the routes were every rule that puts a creature into a graveyard. `links.death_rules`
holds two saved searches of the Comprehensive Rules and a row for each of the 108 rules they
hit: the route, keyword, effect node or state-based action that reads it, why no creature
dies, or a named gap. A test checks the rows against the newest local rules file. Classifying
them found the legend rule (CR 704.5j, read off `BecomeCopy` and `CopyTokenOf`), seven
keywords whose own rules sacrifice a creature (emerge, offering, champion, decayed, blitz,
mobilize, encore), and a Saga creature's sacrifice after its last chapter (CR 704.5s): 281
new links on 254 cards. A link also records whether its route gets past indestructible (CR
702.12b) and whether only tokens it made can die.

**Dan's rulings on what a death need is offered** (they stand until a computed impact number
replaces the stated order; the findings' "second round of decisions"):

- A repeatable link supplies the need whether it always kills or needs a big enough number:
  damage, fights and toughness reduction are how creatures are often made to die, and
  toughness reduction is one of the few kills that get past indestructible. A link aimed at
  your own creature supplies it too. A one-shot link stays in the weak list. So does a copy
  that only meets the legend rule (not Dan's ruling: it kills only a legendary creature you
  chose to copy).
- The page's order: repeatable, a sure kill, no aiming, every creature, cheaper.
- The broad line is judged on the need's sure suppliers (`Need.breadth`). "Your own creature
  dies" was 13% of a two-colour pool by every supplier, so it had never led a page; its sure
  suppliers are 3 to 5%, and every death commander checked now gets its page.
- A wait keeps what else it asks of the creature (`DeathWait.narrowed`: "with a counter on
  it"). A token and a card that sacrifices itself are no body for such a wait. Found when the
  first scoring run sent token makers to The Swarmlord.

Measured against the guides (reported, never a gate), N41 against N39: the 25, guide adds 120
to 121, plan line 496 to 508 (Fae Dominion); the held-out twenty, guide adds 115 to 107, plan
line 412 to 418 (Witherbloom Pestilence -5: Dina's page now leads with bodies and outlets over
Gray Merchant of Asphodel and the one-shot sacrifices; Dance of the Elements -3); the fresh
ten unchanged at 49, plan line +3.

**The engine as a second opinion.** A probe on phase's own engine (E14 in the findings'
result files) casts a card on a fixed board and records the typed events. It sees 2,914 of
the 5,122 death-link cards it could cast, agrees on whose creature in 89% of them, and found
with no table the gaps listed in the backlog (an artifact creature under "destroy target
artifact", about 300 cards). It reports one board and not what a card can do, so it is a
check on a derived read and a way to count events, not a replacement for the read.
