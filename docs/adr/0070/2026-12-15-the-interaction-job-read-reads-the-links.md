## Amendment, 2026-12-15: the interaction job read reads the links

The owner's ruling of 2026-12-12 (THE REMOVAL FAMILY'S BOUNDARIES, (3)): "the interaction
job read moves onto the links, as its own scored slice". The interaction job read
(`_analysis/job_quality/removal.py`, "how good an answer is this card") gates the tuner's
removal upgrades; until this slice it read the hand-written removal and edict walk
(`lanes.removal_tutors.removal_edict_answers`). Outputs:
`~/mtg/tuner-work/cause-graph/impact/job-read-links/`.

### The read as stated, before it changes (main 6f005a3c)

Doom Blade ("Destroy target nonblack creature."), read by the walk: 0.35.

| question | the walk's fact today | Doom Blade |
|---|---|---|
| is it an answer | a `Destroy` node `removal_edict_answers(card, "removal", soft=True)` yields; its tag not in `MASS_TAGS` | yes |
| what it answers | the node's filter types (`_perm_answer_types`; "any target" damage `Any`) | Creature: breadth 1 (+0.06) |
| how | the node's concept (`_mode`): destroy, exile, tuck, bounce, edict, damage, shrink, fight, counters | destroy |
| condition | a filter predicate other than `Another`, a mana-value floor, or the unit's `condition` | nonblack: conditional (no +0.15) |
| size | the node's fixed amount (`_amount`; X or a count read as a kill) | none |
| whose, one or each | the filter's controller `Opponent` (`opp_only`); an edict's player reach, `each` only where the link is `certain` | either side's; one |
| speed, kind | `at_instant_speed(tree, unit)`, `_unit_kind(unit)` of the node's unit | instant spell (+0.09) |
| cost | the card's cast cost (`_removal_cost`) | 2: cheap (+0.20) |
| total | 0.06 + 0.20 + 0.09 | 0.35 |
