# The last mends of round 3, before the blind check

The written points of the three last looks at round 3, on limited; every other figure stands. Ranges are in
`tests/mtg-utils/test_links_mend_next_91.py`.

- **A sweep of "mana value X"** is cast with the value, from none to what is left of the turn's mana, that catches most
  (`impact.with_x`): Crime // Punishment .24 to .72 of theirs.
- **A use that reads its card's own power** holds the counter its line puts first (`how_many.one_use`, `impact.put_first`), LOW:
  Rust Harvester's life .56 to 1.13.
- **What a wearer does** comes no earlier than the turn after the card and its equip are both paid for: Avacyn's Collar's Spirits 4.4
  to 2.9 points, Slayer's Plate 2.2 to 1.8.
- **"Artifacts and/or creatures" as a size** counts both: your creatures, your artifacts that are none (the counted artifacts less
  the counted artifact creatures, limited alone) and the maker (Thousand Moons Smithy).
- **What is done for each creature a removal takes** is read on the way the removal is (`families.figures_of`,
  `effect_events_impact.taken_before`): Winds of Abandon 1.07 searches to 1.97.
- **The Omens** are counted in games whose deck holds one copy of the card, every cast then that card's (ruling G817; CR 721.3d):
  Sagu Wildling's spell half .49 to .56 of its casts, and what followed an Omen is now written (.05 to .25).
- **A trigger's chosen mode** is a mode's sweep (Orcus, Prince of Undeath, yours .75 to .51); a permanent's sweep read by its
  kind's share says HIGH.
- **Words, no figure**: HIGH for a wearer taken to die and for divided damage dealt to the smallest first; LOW for a nonbasic land
  read from the pooled supply, for Desperate Measures and for a returned creature's first attack; a figure at 0 says why it is not counted; a
  way to cast a card is no option of a choice.

## BEFORE ANYTHING READS THESE NUMBERS

Twenty of limited's 7,226 cards move (`impact/mend-next-91/moved.tsv`), thirteen of them the Omens. No sweep's or search's word
is a figure. Nothing of the tuner's signals, lanes or presets was changed.
