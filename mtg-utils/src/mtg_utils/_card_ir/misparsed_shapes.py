"""Shapes phase misparses, rewritten on the raw face records before strict load.

Beside the other raw-record corrections (``branches`` drops a branch phase
misreads, ``dropped_keywords`` restores a keyword it leaves out, ``shape_compat``
writes a renamed shape back in its old form): a row here is a clause phase types
as the wrong node, rewritten to the node phase types the same meaning as
elsewhere, so every read sees the clause the way it reads that node, with no read
taught a special case. Keyed on phase's structure, never the card's name or text.

* **A self-damage sweep.** "Each creature deals damage to itself equal to its
  power" (Solar Blaze, Wave of Reckoning; The Akroan War's chapter III, "Each
  tapped creature …") is parsed as the targeted form's damage effect with the
  target dropped. The targeted form ("Target creature deals damage to itself
  equal to its power" — Repentance) is a ``TargetOnly`` followed by
  ``DealDamage{amount: Power of Target, target: ParentTarget, damage_source:
  Target}``. Here the ``DealDamage`` heads its ability (an ``abilities`` entry or
  a trigger's ``execute``), so its ``ParentTarget`` names nothing and no read sees
  a population. Any object can deal damage (CR 120.2) and damage dealt to a
  creature is marked on it (120.3e), so each creature is marked with damage equal
  to its power, and one with toughness no greater than that is destroyed
  (704.5g): a sweep. It is rewritten to the ``DamageAll`` over every creature that
  phase types for "deals N damage to each creature", keeping phase's own
  ``amount`` and ``damage_source`` (each creature deals the damage, by its own
  power). The ``Power`` amount is the gate: a heading ``DealDamage`` of a fixed
  amount is "this creature deals N damage to itself" (Stuffy Doll; Vrondiss, Rage
  of Ancients), the card alone. The Akroan War's "tapped" is not in phase's
  record; it is read as every creature, which is a sweep either way.
  ``test_self_damage_sweep_canary`` fails once phase types the population itself.

* **A coin flip split in two.** "Flip a coin. If you win the flip, … If you lose
  the flip, …" (Desperate Gambit) is parsed as two flips: a ``FlipCoins`` with
  only its ``win_effect``, then, as its ``sub_ability``, a second ``FlipCoins``
  with the same ``flips`` and only its ``lose_effect``. The card flips one coin,
  which its flipper wins or loses (CR 705.2), and phase types every other flip
  that names both outcomes as one ``FlipCoins`` (Orcish Captain): the second
  flip's ``lose_effect`` is moved onto the first, and the second flip leaves the
  chain. The delayed form names only the losing outcome ("Flip a coin at the
  beginning of the next end step. If you lose the flip, sacrifice that
  creature" — Goblin Kites; Fickle Efreet's "flip a coin at end of combat"):
  phase types an outcome-less ``FlipCoins`` followed by the lose-only one, read
  the same way. ``test_split_coin_flip_canary`` and
  ``test_split_delayed_coin_flip_canary`` fail once phase types the one flip.

* **A kicked "instead of one" typed as a second search.** "Search your library
  for a basic land card, reveal it, put it into your hand, then shuffle. If
  this spell was kicked, search your library for two basic land cards instead
  of one" (Reclaim the Wastes) is parsed as the whole first instruction, then,
  as a new sentence under phase's plain kicker condition
  (``AdditionalCostPaid``), the same ``SearchLibrary`` again with the larger
  count and its move to the hand: one land and then two more when kicked. An
  effect that uses "instead" is a replacement effect (CR 614.1a): the kicked
  search replaces the first, so a kicked cast finds two lands, not three.
  Phase types every other re-issue of an ability's first instruction with only
  its count changed under an "instead" condition placed right after that
  instruction, the continuation of the unkicked arm on its ``else_ability``
  (Grow from the Ashes, Primal Growth, Sadistic Sacrament:
  ``AdditionalCostPaidInstead``; Farsight Ritual, Increasing Ambition, Far
  Wanderings), and its own parse warning names the swallowed "instead"
  (``Replacement_Instead``). The re-issue — the same instruction type and
  ``filter`` as the ability's first, another ``count``, later in its chain
  under plain ``AdditionalCostPaid`` — is moved there in Grow from the Ashes'
  form: the condition becomes ``AdditionalCostPaidInstead``, the instructions
  between the two become its ``else_ability``, and the unkicked arm's last
  instructions the re-issue's own chain lacks (the shuffle) are copied after
  it. One card at v0.133.0, the one true match (Reclaim the Wastes); of the
  seven other instructions re-issued with another count, the six under an
  "instead" condition are phase's own form and Preferred Selection's is under
  an "if you do" (``EffectOutcome``), no kicker: both are left. The row also
  asks for that parse warning on the record, so a future kicker that adds a
  search and is typed this way rightly is left alone (the review of slice 2e).
  ``test_kicked_reissue_canary`` fails once phase types the "instead".

* **A condition on the sacrificed object dropped.** "As an additional cost to
  cast this spell, sacrifice a creature or sacrifice a modified creature.
  Destroy target creature or planeswalker. If the modified creature was
  sacrificed, draw a card" (Lethal Throwdown) is parsed with the draw as an
  unconditional new sentence; phase records the condition it could not parse
  in its own parse warning (``unparsed_condition``, its ``guard`` "the
  modified creature was sacrificed"). An additional cost is a cost
  (CR 118.8), and phase types "if the sacrificed permanent was a Vehicle,
  draw a card" on the object the cost was paid with (Hellish Sideswipe:
  ``CostPaidObjectMatchesFilter`` over the cost's type and the quality;
  Falkenrath Aristocrat's "If the sacrificed creature was a Human"). Where
  the shared clause grammar reads a guard as a quality of the sacrificed
  object (``clause_grammar.sacrificed_guard``: "the sacrificed creature was
  legendary", "the modified creature was sacrificed") on an ability whose
  cost or the face's additional cost sacrifices, that condition is written on
  the body that begins the sentence opening "If <guard>,"
  (``clause_grammar.guard_sentence``; a sentence is a ``SequentialSibling``
  body), with the guard's card type and its supertype (``HasSupertype``) or
  ``Modified`` property. Three cards at v0.133.0, all true matches: Lethal
  Throwdown, Gríma Wormtongue ("If the sacrificed creature was legendary,
  amass Orcs 2"), Splitting the Powerstone ("If the sacrificed artifact was
  legendary, draw a card"); of the 167 guards phase left unparsed, the
  grammar reads no other (Anchor to Reality's "less than the sacrificed
  permanent's mana value" and Feast of Worms's "that land was legendary"
  are not it). ``test_sacrificed_guard_canary`` fails once phase types the
  condition.

* **A chosen card type read as a creature type.** "Choose artifact or
  enchantment. Destroy all permanents of the chosen type" (Season of
  Gathering's second mode) is parsed as a ``Choose`` among ``Labeled``
  options naming card types, then a mass effect over ``Permanent`` with
  ``IsChosenCreatureType`` — a sweep of every permanent of a creature type,
  creatures included, where the card destroys only artifacts or only
  enchantments. The filter is rewritten to the listed card types (an ``Or``
  of one typed filter each), the most the choice can reach: Tinker Time took
  Season of Gathering as a creature sweeper (2026-11-02).
  ``test_chosen_card_type_sweep_canary`` fails once phase types the choice.

* **"Its controller manifests dread" with no player.** "Destroy target
  creature. Its controller manifests dread" (Unwanted Remake) types the
  manifest as a bare ``ManifestDread`` sub-ability, so every read takes it as
  yours. Phase types "Its controller investigates" after the same destroy as
  the sub-ability's ``player_scope: ParentObjectTargetController`` (Fateful
  Absence); that scope is written onto a bare ``ManifestDread`` whose parent's
  description says its controller manifests. ``test_its_controller_manifests_
  canary`` fails once phase types the player.

* **"Attack with one or more equipped creatures" with no filter.** "Whenever
  you attack a player with one or more equipped creatures, draw a card"
  (Akiri, Fearless Voyager) is a trigger whose mode phase leaves ``Unknown``
  (the clause's text), so no attack trigger at all. Phase types "Whenever you
  attack with one or more Zombies" with the attackers on ``valid_card``
  (Varina, Lich Queen) and an equipped creature as
  ``HasAttachment{Equipment}`` (Stone Haven Outfitter):
  that filter and the ``YouAttack`` mode are written on, for an equipped or
  enchanted attacker the parked clause names (read by the shared clause
  grammar, ``clause_grammar.attached_attackers_kind``).
  ``test_equipped_attack_canary`` fails once phase types the trigger.

* **A keyword grant to a subtype you control left unparsed.** "Auras attached
  to permanents you control have umbra armor" (Umbra Mystic) is an
  ``Unimplemented`` ``static_structure`` ability: phase's static parser failed
  on the line. Phase types umbra armor as the ``TotemArmor`` keyword (Hyena
  Umbra) and a keyword your permanents of a subtype have as a ``Continuous``
  static adding it (Puresteel Paladin's Equipment): a parked line the shared
  clause grammar reads as such a grant, and nothing else
  (``clause_grammar.subtype_keyword_grant``), is rewritten as that static over
  the subtype's permanents you control (an Aura attached to your permanent is
  read as yours). ``test_umbra_armor_grant_canary`` fails once phase types the
  static.

* **A spell exiled "instead" read as a move out of the graveyard.** "Counter
  target spell. If that spell is countered this way, exile it instead of putting
  it into its owner's graveyard" (Dissipate, Force of Negation, No More Lies; 21
  cards in v0.118.0, every one with that "instead") is parsed as the ``Counter``
  followed by a ``ChangeZone`` of its ``ParentTarget`` with ``origin: Graveyard``,
  ``destination: Exile``. A countered spell is put into its owner's graveyard
  (CR 701.6a), and an effect that uses "instead" is a replacement effect (614.1a):
  the spell goes from the stack to exile and never reaches the graveyard, as
  Arena logs it (one ``Countered`` move, Stack to Exile). A cast trigger's "exile
  that card instead of putting it into your graveyard as it resolves" (Gandalf of
  the Secret Fire, Goliath Daydreamer: the 2 ``SpellCast`` triggers carrying a
  ``ChangeZone`` of the cast spell out of the graveyard, both with that
  "instead") is the same misread. Phase types a spell leaving the stack with no
  ``origin`` and the spell as its target (Unsubstantiate's ``Bounce`` of a
  ``StackSpell``), so the ``origin`` is cleared: the move keeps its exile, and
  Goliath's dream counter, from no other zone. Phase's own forms hold neither:
  ``Counter.countered_spell_zone`` takes only ``Hand`` and ``Library``, and
  ``ExileResolvingSpellInsteadOfGraveyard`` (Feather, the Redeemed) no counters.
  ``crosswalk.diverts_from_graveyard`` reads the corrected shapes.
  ``test_countered_exile_instead_canary`` and
  ``test_cast_trigger_exile_instead_canary`` fail once phase types them.

* **A pump phase parks.** "Whenever ~ attacks or blocks, it gets
  +X/+X until end of turn, where X is the greatest power and/or toughness among
  other creatures you control" (Freelance Muscle) leaves an ``Unimplemented``
  ``where_x_binding`` residue holding only "where X is …": the pump itself is
  dropped, so no read sees one. Phase types a pump by an X it leaves unresolved
  as ``Pump`` / ``PumpAll`` with a ``Variable`` amount ("{X}, {T}: Target
  creature gets -X/+X until end of turn" — Belbe's Armor), on ``SelfRef`` for
  "~ gets" (Shivan Dragon), a creature filter with ``EquippedBy`` for "equipped
  creature gets" (Adventuring Gear) and one with ``controller: You`` /
  ``Another`` / ``Attacking`` for a group (Aardwolf's Advantage, Ambergris,
  Army of Allah). The residue is rewritten to that node where the shared clause
  grammar reads its sentence as a pump and nothing more
  (``clause_grammar.parked_pump``); a trigger's "it" is the trigger's own
  source, ``SelfRef`` where the trigger watches only itself and
  ``TriggeringSource`` otherwise, phase's two forms for it. Ten cards at
  v0.131.0. A clause parked whole that is such a pump is the same row: "Untap
  all creatures you control. Those creatures get +1/+1 until end of turn"
  (Gideon, Martial Paragon's ``plural_rider_after_mass_tap_population``),
  whose "those creatures" is the ``TrackedSet`` phase writes for "they" after
  a mass effect (Savage Offensive). A pump with a condition or a grant beside
  it is not ("if your team controls another Warrior, ~ gets +1/+1": the
  parked condition is the gap, and a ledger row serves it).
  ``test_parked_pump_canary`` fails once phase types the pump. A targeted
  creature is one such subject ("Target creature gets -X/-X until end of
  turn, where X is the toughness of the card returned this way" — Foul
  Renewal), written as a ``Pump`` on a ``Typed`` creature, phase's form for
  "Target creature gets -X/+X until end of turn" (Belbe's Armor);
  ``test_parked_targeted_pump_canary`` fails once phase types it.

* **A static pump by an X phase's static parser fails on.** "Enchanted
  creature gets -X/-X, where X is the number of creature cards in its
  controller's graveyard" (Death's Approach) is an ``Unimplemented``
  ``static_structure`` ability. Phase types "Enchanted creature gets -X/-0,
  where X is the number of cards in your graveyard" (Fear of Death) as a
  ``Continuous`` static on the ``EnchantedBy`` creature with an
  ``AddDynamicPower`` of the count, negative as a ``Multiply`` by -1, and no
  modification for the 0. A line the shared clause grammar reads as a pump of
  the attached creature by an X and nothing more
  (``clause_grammar.static_pump_line``) is written as that static, the X the
  bare ``Variable`` X phase leaves unresolved ("Roll X six-sided dice"), its
  binding unread as the parked pump row leaves one: phase has no quantity for
  a count in the enchanted creature's controller's graveyard. Two cards at
  v0.133.0 (Disturbing Conversion's "-X/-0" the other).
  ``test_parked_static_pump_canary`` fails once phase types the static.

* **A pump typed on a player.** "Target player creates X 2/2 black Zombie
  creature tokens, then up to one target creature gets -1/-1 until end of
  turn for each Zombie that player controls" (Dark Salvation) is typed as the
  ``Pump`` alone, its ``target`` a bare ``Player``: the token clause and the
  creature target are dropped. A player has no toughness (CR 302.4); the
  pump's own subject, read off its sentence by the shared clause grammar
  (``clause_grammar.pumped_subject``), is written as its target, "up to one"
  as the body's ``multi_target``. The token clause stays dropped.
  ``test_player_target_pump_canary`` fails once phase types the target.

* **Counters a die's results put, parked.** "Choose target creature. Roll X
  six-sided dice. For each even result, put two -1/-1 counters on that
  creature." (Attempted Murder) is typed as the ``TargetOnly``, a ``RollDie``
  with no results and an ``Unimplemented`` ``unparsed_quantity`` residue for
  the counters: phase has no quantity for a count of results over several
  dice. A residue right after such a roll that the shared clause grammar reads
  as counters on "that creature" for each even or odd result
  (``clause_grammar.die_result_counters``) is written as a ``PutCounter`` of
  that kind on the ``ParentTarget``, its count the dice's own count (a count
  of no fixed size: the coordinator's G141). The token half stays parked.
  ``test_die_result_counters_canary`` fails once phase types the counters.

* **An add of mana phase parks in a form it types elsewhere.** "{T}: A player
  of your choice adds {C}" (Victory Chimes) and "{T}: Add one mana of a chosen
  color" (Desert Cenote) are left as ``Unimplemented`` residues, where phase
  types "Add {C}" as a ``Mana`` of ``Colorless`` (Mind Stone), "Add one mana of
  the chosen color" as ``ChosenColor`` (Coldsteel Heart) and a player the card
  picks as the ``Player`` recipient ("Target player adds …" — Jetfire,
  Ingenious Scientist). Where the shared clause grammar reads the residue
  whole as one of those forms (``clause_grammar.parked_mana``'s ``form``) with
  its controller or a player of their choice adding it (CR 106.3: a spell or
  ability "instructs a player to add that mana"), the ``Mana`` is written in
  its place. Any other parked add stays parked (the recovery stage marks it,
  ``recovery.mark_parked_adds``). ``test_parked_typed_add_canary`` fails once
  phase types the add.

* **A perpetual pump phase parks.** "Those creatures perpetually get +2/+0"
  (Chaos Balor, after "deals 2 damage to each creature target player
  controls"), "~ and that creature perpetually get +1/+1" (Leaf-Leap Guide) are
  ``perpetual_modify_pt`` / ``unbound_subject`` residues. Phase types "~
  perpetually gets +1/+1" as ``ApplyPerpetual{target, modification:
  ModifyPowerToughness}`` (Accident-Prone Apprentice), which
  ``crosswalk.perpetual`` reads as a pump on a creature on the battlefield (the
  lane's own decision; "perpetually" is Arena-only, outside the Comprehensive
  Rules — the repo's digital supplement, DD1.1, defines it). A residue the
  shared clause grammar reads as such a change (``clause_grammar.split_pump``)
  is written in that form, one change per subject that names a creature on
  the battlefield, on the target phase writes for the words: ``Any`` for "~"
  (Wary Zone Guard), ``SelfRef`` for an "it" after an instruction that leaves
  "~" on the battlefield or returns it there
  (Hex, Kellan's Companion; ``clause_grammar.lead_object``, which also tells a
  lead that takes the card away — "return ~ to its owner's hand and it …" stays
  parked), ``ParentTarget`` for "that Elf" after an untap of it or an "it"
  after "return it to the battlefield" (Vladimir and Godfrey),
  ``TriggeringSource`` for the creature whose entering triggered it (Lulu,
  Forgetful Hollyphant), ``TrackedSet`` for "those creatures" after a
  mass effect over them (Circadian Struggle), a ``Typed`` filter for a target
  (Davriel's Withering), the keywords it gains beside (Jaheira, Stirring
  Harper) and "up to one" as ``multi_target``. Where it lands is asked of
  ``_card_ir.perpetual_rules``, the rules ``crosswalk.perpetual`` asks of the
  typed tree. A residue that holds more — the
  instruction before the pump ("return ~ from your graveyard to the battlefield
  tapped and it perpetually gets +1/+0": Benalish Partisan, Managorger Phoenix,
  Hurkyl's Prodigy), a quoted ability (Sewer Plague), a grant the grammar can't
  read whole ("and gains reach, trample, and ward {2}": Wilson, Majestic Bear),
  a subject naming cards
  ("~ and that Dragon card": Darigaaz's Whelp; Freyalise, Skyshroud Partisan)
  — stays, the change chained after it (before it, where its ``ParentTarget``
  names the effect before the residue). Left parked: a subject naming only
  cards outside the battlefield (most of them: "creature cards in your
  graveyard", "the topmost creature card in your library" — read in place by
  ``crosswalk.perpetual.card_boost_zones``, the ``card_boost`` lane), a group
  (the next row's), a creature "of your choice" (Alora, Cheerful Thief: chosen,
  not targeted), an X, a condition (Mace of Disruption).
  ``test_parked_perpetual_pump_canary`` fails once phase types them.

* **A perpetual boost to your team phase parks.** "Creatures you control
  perpetually get +1/+1" (Legion of Clay) is a ``perpetual_modify_pt`` residue,
  and phase has no perpetual form for a population on the battlefield (its
  engine enumerates one only in another zone). Dan's ruling (2026-11-25): it is
  written as a team pump with no end date, phase's ``PumpAll`` over the group
  (the ``Typed`` filter "creatures you control" types, with ``Another`` for
  "other", the subtype for "other Dinosaurs", ``IsChosenCreatureType`` for "of
  the chosen type") on a body lasting ``Permanent`` (phase's ``Duration`` for no
  end date, which GenericEffect bodies carry) — a direct rewrite, not a
  ``PumpAll`` the pump view marks perpetual: the view keys on
  ``ApplyPerpetual``, and a perpetual change over a group would have to be a
  node phase doesn't write before the view could read it. Every team lane then
  reads it as any other one-shot team pump. A clause naming cards beside the
  group ("creatures you control and creature cards in your hand, library, and
  graveyard" — Arming Gala; Coalition Construct, Stalwart Speartail, Lae'zel,
  Primal Warrior) keeps its residue for the cards, the pump chained after it;
  phase cut Arming Gala's residue at its zone list's comma, so its clause is
  read from the description (``clause_grammar.residue_clause``). A change to
  every card you own reaches your permanents of them too ("All creature cards
  you own with mana value 2 or less perpetually get +1/+0" — Naktamun Shines
  Again; Network Marauder, Unbreakable Remnant): that half is the same team
  pump over your owned permanents of those cards (``Owned``, with the cards'
  types, subtype, ``Cmc`` bound or ``Named``), the residue kept for the cards
  in every other zone. The subject is read by
  ``clause_grammar.perpetual_change``. Eight cards at v0.131.0.
  ``test_parked_perpetual_team_pump_canary`` and
  ``test_parked_perpetual_owned_team_pump_canary`` fail once phase types
  them.

* **A pump as a clause's second instruction.** "Draw X cards and the chosen
  creatures get +X/+X and gain trample" (Spry and Mighty) is one
  ``unparsed_verb_arguments`` residue, which the recovery reads as the draw. The
  pump is typed after it as the ``Pump`` on the creatures the ``TargetOnly``
  chose (``ParentTarget``); the residue stays for the draw and the grant.
  ``test_second_verb_pump_canary`` fails once phase types it.

* **A static pump line parked beside a grant.** "Equipped creature gets +2/+1
  and has \"{T}, Unattach ~: Destroy target creature.\"" (Heartseeker) is a
  ``granter_reference_unreached`` ability. The pump is added as the
  ``Continuous`` static phase types for "Equipped creature gets +2/+0"
  (Bonesplitter); the residue stays for the granted ability.
  ``test_static_pump_line_canary`` fails once phase types it.

* **A keyword's pump with no duration.** Exalted, battle cry and bushido are
  triggered abilities whose pump lasts until end of turn (CR 702.83a: "that
  creature gets +1/+1 until end of turn"; 702.91a: "each other attacking
  creature gets +1/+0 until end of turn"; 702.45a: "it gets +N/+N until end of
  turn"). Phase expands each keyword into its trigger (Akrasan Squire, Accorder
  Paladin, Samurai of the Pale Curtain) but leaves the body's ``duration``
  ``null``, which it writes ``UntilEndOfTurn`` for the same pump printed out
  (Glaze Fiend). Phase's intended shape, not a misparse: its engine resolves a
  pump with no duration as until end of turn (``pump::resolve``;
  vetting-2026-11-27), so this row writes the engine's default out for our
  reads, which see a timed pump only (51 of the 89 cards with one of the
  keywords would lose ``effect_boost``, measured 2026-11-27). A trigger with the
  keyword's own shape — its mode, the object it watches, the pump and where it
  lands — on a face that has the keyword gets the duration. It never retires, so
  it carries no canary (``test_keyword_pump_duration_is_the_engine_default_
  written_out`` pins it).

* **A trigger's "it" phase binds to the wrong object.** Four shapes, each
  read off the structure alone. (1) "Whenever ~ attacks, you may pay {E}{E}.
  If you do, put a +1/+1 counter on it" (the Thriving cycle, Riparian Tiger,
  Voltaic Brawler; 16 cards): the pump, counter or grant after only a
  ``PayCost`` is written on ``ParentTarget``, which names no earlier object;
  in a trigger that watches only the card, the "it" is the card, phase's
  ``SelfRef``. (2) Heroic's "Whenever you cast a spell that targets ~, put a
  +1/+1 counter on it" (Fabled Hero; 4 cards) writes the counter on
  ``TriggeringSource``, the spell; a counter goes on a permanent, and the spell
  targets the card, so it is ``SelfRef``. (3) A noncreature Aura's "it gets
  +3/+3" (Paroxysm) is written on ``SelfRef``, but a noncreature permanent has
  no power or toughness (CR 208.3): it is the enchanted creature.
  (4) A +1/+1 counter on "it" right after a move to a hand or to exile (First
  Responder, Torrent Sculptor): a counter on a card off the battlefield grows
  nothing, and the text names the card, so it is ``SelfRef``.
  ``test_paid_then_it_canary``, ``test_heroic_it_canary``,
  ``test_aura_self_pump_canary`` and ``test_moved_away_it_canary`` fail once
  phase binds them.
* **A pump in a verb list whose subject phase dropped.** "Until end of turn,
  target creature becomes black, gets +1/-1, and gains \"{B}: Regenerate ~.\""
  (Defiling Tears) is one ``unparsed_verb_arguments`` residue holding the verbs
  alone ("become black, gets +1/-1, and gains …"), with the body's
  ``UntilEndOfTurn`` and no target. The subject is read from the description
  (``clause_grammar.verb_list_pump``: the words before the list's first verb,
  the rest of the clause the residue's own), and the pump typed ahead of the
  residue as phase types "Target creature gets +2/-2 until end of turn" (Lash
  of Malice): a ``Pump`` on the ``Typed`` target, which phase dropped. The
  residue stays for the colour change and the granted ability, which no typed
  form here says faithfully. ``test_verb_list_pump_canary`` fails once phase
  types it.
* **A boon flattened into a pump.** "You get a boon with \"When you cast your
  next creature spell, it perpetually gets +1/+0.\"" (Flaming Fist Duskguard)
  is a ``Pump`` on the controller; Valiant Farewell's, a ``Pump`` on the "it" of
  its leaves-the-battlefield delayed trigger. Both are rewritten to phase's own
  ``CreateBoon`` (Jaheira, Stirring Harper's), so the card reads as boosting a
  creature spell. A pump on a player or on a creature that just left changes
  nothing; the boon text tells the two from Dark Salvation's player ``Pump``.
  ``test_flattened_boon_canary`` fails once phase types them.
* **A bite's target written on its dealer.** "Tap target untapped creature you
  control. If you do, it deals damage equal to its power to target attacking
  or blocking creature an opponent controls" (Spirit Flare; Crush Underfoot,
  Thorin, Mountain-king) types the damage on ``ParentTarget`` — the creature of
  yours the earlier effect named, which deals it — so the card reads as damage
  to itself, no bite. Where the description names a target creature as the
  recipient (``clause_grammar.power_damage_target``), the target is written
  back as phase types its own bites (Sylvan Smite: the ``Typed`` creature and
  ``damage_source: Target``, the earlier effect's creature dealing it;
  Catti-brie of Mithral Hall's ``Or`` of an attacking and a blocking one; "up
  to one" as ``multi_target``). ``test_bite_target_canary`` fails once phase
  types it.
* **A choice typed as a target.** "Choose a Giant creature you control" (Crush
  Underfoot) is a heading ``TargetOnly``, as if it targeted, and so is every
  selection of an ability that states a choice and names no target ("Choose
  five permanents you control" — Clarion Ultimatum; "then choose any number of
  permanents you control" — Ripples of Potential); the word "target" names no
  such object (CR 115.10a), so the choice is marked as made on resolution,
  phase's ``target_choice_timing: Resolution`` (``clause_grammar.
  opens_with_choice`` / ``chooses_without_target``). ``test_untargeted_choice_canary``
  fails once phase marks it.
* **One object a player controls named without "target".** "Create a token that's a
  copy of a permanent you control" (Awaken the Maelstrom), "transform an
  Incubator token you control" (Sunder the Gateway's mode, read off the card's
  mode description), "turn a creature you control face up" (Bustle), "may
  choose a creature they control" (Flaming Gambit: that player's creature)
  are typed as targets; the
  one such effect of its tag gets phase's resolution mark
  (``clause_grammar.untargeted_object_effects``). ``test_untargeted_object_
  canary`` fails once phase marks them.
* **A parked "For any number of opponents" head.** Windgrace's Judgment's head
  is an ``unrecognized_clause_head`` before a ``Destroy`` typed ``You``; it is
  written as Juvenile Mist Dragon's one target per opponent
  (``clause_grammar.per_opponent_head``). ``test_parked_per_opponent_head_
  canary`` fails once phase types it.
* **Three Alchemy "it"s and a draw trigger.** Penregon Besieged's parked
  "choose a creature with the least toughness among creatures your opponents
  control" (``clause_grammar.chosen_creature``) is typed as Crush Underfoot's
  ``TargetOnly`` choice made on resolution, so its "It perpetually gets -1/-1"
  lands on that creature; Territorial Strike's "If a Dragon creature was beheld, it
  perpetually gets +2/+2", written on the destroyed permanent, is written on
  phase's ``CostPaidObject`` (the beheld Dragon, CR 701.4a); Scour the Scene's
  "choose a creature card in your hand or a creature you control", a choice
  from the hand alone, gets the battlefield as phase's ``additional_zones``;
  Darigaaz's Whelp's ``Unknown`` "Whenever you draw a Dragon card" is phase's
  ``Drawn`` mode with the subtype on ``valid_card``
  (``clause_grammar.drawn_card_subtype``). ``test_parked_choice_canary``,
  ``test_beheld_it_canary``, ``test_hand_or_battlefield_choice_canary`` and
  ``test_parked_draw_trigger_canary`` fail once phase types them.
* **A starting-player "enters tapped" with its condition dropped.** "If you were
  the starting player, ~ enters tapped" (Desert Cenote, Potential Horizon,
  Rising Chicane) and "During your first three turns of the game, ~ enters
  tapped if you were the starting player" (Captivating Crossroads) are typed as
  a plain "~ enters tapped": a ``Moved`` replacement tapping ``SelfRef`` with no
  ``condition``, the same node as a Guildgate's, so every read takes them as
  lands that always enter tapped. The starting player is the player chosen to
  take the first turn (CR 103.1); phase types that as ``WasStartingPlayer``
  (Lonely End's "If you weren't the starting player"), and it is written on as
  the replacement's ``condition`` where the shared clause grammar reads the
  description as such a clause and nothing more
  (``clause_grammar.starting_player_tapped``). Captivating Crossroads's "during
  your first three turns" is not written: phase's ``And`` takes no
  ``WasStartingPlayer``, and every read takes a stated condition the same way.
  ``test_starting_player_tapped_canary`` fails once phase types the condition.

* **Double team as a token copy.** Phase builds the ``DoubleTeam`` keyword
  (Amber-Plate Ainok, Gnoll Hunting Party; 19 cards at v0.133.0) as an attack
  trigger that creates a tapped and attacking token copy of the card. Double
  team conjures a duplicate of the card into its controller's hand (DD10.1 of
  the rules file's digital supplement): no token, so no creature of yours
  enters the battlefield. The trigger's effect is rewritten to the ``Conjure``
  phase types for "conjure a duplicate of this card into your hand" (Endless
  Corridor), and the once-only ("both that creature and the duplicate
  perpetually lose double team") is written as the trigger's ``constraint``
  ``OncePerGame``, the form phase gives "This ability triggers only once"
  (Sapphire Collector), the one form it has for a trigger that fires once.
  ``test_double_team_canary`` fails once phase types the conjure.

* **A revealed card a later instruction moves, typed as kept in a hand.**
  "Reveal cards from the top of your library until you reveal a nonland card
  with mana value 3 or greater. Exile that card with three time counters on
  it" (Sibylline Soothsayer) types the ``RevealUntil`` with
  ``kept_destination: Hand``, phase's default, and then moves the card
  (``ParentTarget``) itself: into exile, onto the battlefield (Telemin
  Performance), on top of a library (Tunnel Vision). The kept card ends where
  that move puts it, never in a hand: ``kept_destination`` is rewritten to the
  move's zone. A ``RevealUntil`` with nothing after it is phase's default and
  its true hand alike (Kaboom!'s cast or bottom, Chaos Mutation's
  battlefield, against Hermit Druid's hand): no structure tells them apart,
  and it is not rewritten. ``test_moved_reveal_canary`` fails once phase
  types the destination.

* **A search by the players a ``TargetOnly`` chose, with no searcher.**
  "Choose two target players. Each of them searches their library for a card,
  then shuffles and puts that card on top" (Scheming Symmetry) types the
  players on a heading ``TargetOnly`` and the ``SearchLibrary`` after it with
  no ``target_player``, so every read takes the search as yours. The search's
  ``target_player`` is written as the back-reference phase types for a later
  instruction of the players a clause declared (``DeclaredPlayer{group}`` —
  Sign in Blood's "loses 2 life"). ``test_targeted_searcher_canary`` fails
  once phase types the searchers.

* **An opponent's option to have you create a token, typed as theirs.**
  "Target opponent may have you create two Lander tokens" (Terrapact
  Intimidator) is typed as an optional body under ``player_scope: Opponent``
  over a ``Token`` the controller makes (``owner: Controller``), field for
  field the form of "each opponent may create a Treasure token" (Tempting
  Contract), whose tokens are the opponents' (CR 111.2: "The player who
  creates a token is its owner"). Phase types the draw of the same option
  ("target opponent may have you draw a card" — Palantír of Orthanc) with
  ``OriginalController`` under the opponent: the token's ``owner`` is
  rewritten to it, where the clause grammar reads the option
  (``opponent_has_you_create``), so the shared read of an instruction's
  player takes the token as yours, the opponent deciding.
  ``test_opponent_option_token_canary`` fails once phase types the creator.

* **A bite's "instead" written on the creature dealing it.** "Target creature
  you control deals damage equal to its power to target creature an opponent
  controls. If this spell was kicked, the creature you control deals twice
  that much damage instead" (Chocobo Kick) types the kicked damage as an
  "instead" ``DealDamage`` on ``ParentTarget`` with no ``damage_source``,
  under the bite it replaces (``DealDamage`` with ``damage_source: Target``
  on the opponent's creature). The replaced event is the bite's (CR 614.1a,
  614.6): the same creature of yours deals the doubled damage to the same
  target; an "it" with no source reads as damage the spell deals to the first
  object the spell named, the creature of yours. The bite's ``target`` and
  ``damage_source`` are written on the "instead". One card at v0.133.0.
  ``test_restated_bite_canary`` fails once phase types it.

* **"This creature deals N damage to itself" in a coin flip's outcome.** "Then
  flip a coin. If you lose the flip, this creature deals 2 damage to itself"
  (Goblin Kaboomist; Goblin Bangchuckers' "If you lose the flip") types the
  damage as the targeted form's ("Target creature deals damage to itself" —
  a ``DealDamage`` on ``ParentTarget`` with ``damage_source: Target``) in an
  ability that targets no creature before its flip, so the "it" reads as the
  last object anything named (Kaboomist's Land Mine's attacking creature,
  Bangchuckers' winning flip's "any target"), either side's creature. Phase
  types the card dealing damage to itself as a ``DealDamage`` on ``SelfRef``
  with no source ("and 3 damage to itself" — Psionic Entity): written so.
  Two cards at v0.133.0, the only flip outcomes of that form
  (``impact/outcomes-s2-s3/item3/census-raw.json``, shape C).
  ``test_flip_self_damage_canary`` fails once phase types it.

* **A coin flip's two outcomes on one "it".** "You choose target creature an
  opponent controls, and that opponent chooses target creature. Flip a coin.
  If you win the flip, destroy the creature you chose. If you lose the flip,
  destroy the creature your opponent chose" (Mogg Assassin) declares two
  targets (two ``TargetOnly``, the second's ``target_chooser`` the first's
  controller) and types both outcomes as the same ``Destroy`` on
  ``ParentTarget``, so both destroy the first target, the opponent's
  creature. Phase names the n-th declared target ``ParentTargetSlot``
  (Duel for Dominance's "that creature"): the win is written on the first,
  the loss on the second, as the text pairs them. One card at v0.133.0.
  ``test_flip_two_targets_canary`` fails once phase types the slots.

* **A keyword "if" typed as an "instead".** "Burn the Impure deals 3 damage
  to target creature. If that creature has infect, Burn the Impure deals 3
  damage to that creature's controller" and "Target creature you control
  gets +2/+2 until end of turn. If that creature has toxic, draw a card"
  (Compleat Devotion) gate the added instruction on phase's
  ``TargetHasKeywordInstead``, whose override swaps the instruction it hangs
  on ("If [target] has [keyword], [override effect] instead", CR 608.2c), so
  the damage to the creature or the pump never happens when the target has
  the keyword. Neither text says "instead": the instruction is added. Where
  the gated instruction is another effect than the one it hangs on, or names
  another object (its ``target`` not the ``ParentTarget``), the condition is
  written as phase's ``TargetMatchesFilter`` over a target with the keyword
  (``WithKeyword``), a condition and no swap. Two cards at v0.133.0; the
  three true "instead"s on that condition restate their instruction on
  ``ParentTarget`` (Hexgold Slash, Porcelain Zealot) or are the one
  instruction beside a ``TargetOnly`` (Cut Propulsion, row DEATH L8c's) and
  are left (``impact/outcomes-s2-s3/item3/census-thki.json``).
  ``test_keyword_if_canary`` fails once phase types it.

* **An escape's linked trigger parked whole.** "This creature escapes with
  two +1/+1 counters on it. When it enters this way, each opponent
  sacrifices a non-Gorgon creature of their choice" (Pharika's Spawn) is
  parked as one ``Spell`` ability whose effect is an ``Unimplemented``
  ``enters_with_clause``, so its edict reads as the cast's own effect, on
  the cast from the hand. "Escapes with" means "If this permanent escaped,
  it enters with [those counters]", and such an ability "may have a
  triggered ability linked to it that triggers 'When it enters this way'"
  (CR 702.138c); escape casts the card from a graveyard (CR 702.138a).
  Where the shared clause grammar reads the parked clause as an escape's
  +1/+1 counters and its linked trigger
  (``clause_grammar.escape_trigger``), on a face with escape, the ability
  is replaced by the two nodes phase types for the pair elsewhere: the
  ``Moved`` replacement under ``CastViaEscape`` that puts the counters on
  the card (Woe Strider and the ten other typed escape faces), and an
  enters trigger of the card under ``CastVariantPaid`` ``Escape`` (phase's
  condition on a trigger asking whether the card escaped: Kroxa, Titan of
  Death's Hunger), its instruction the parked clause, which the recovery
  stage reads as before. ``reads.cast_zone_holds`` reads both conditions as
  never met on the cast from the hand. One card at v0.133.0 (of the 13
  "escapes with" faces, the only one with a linked trigger:
  ``impact/small-fixes-1/probe/census-escape.txt``).
  ``test_parked_escape_trigger_canary`` fails once phase types the pair.

* **"That player controls" under "for each opponent", written as yours,
  before "its controller may".** "For each opponent, choose up to one target
  artifact or enchantment that player controls. For each permanent chosen
  this way, its controller may exile it." (Disorienting Choice): phase types
  the choice as a ``TargetOnly`` repeated for each opponent (``repeat_for``
  of a ``PlayerCount`` of opponents) over filters it writes ``controller:
  You``, and the next clause as done by the chosen object's controller
  (``ParentTargetController``), who cannot be the controller where the
  object is theirs (then the text says "you may"). The filters are written
  ``controller: Opponent`` (each object one opponent's), so the record
  names that opponent the exile's decider (``terms._Builder.
  _object_controller``). Census at v0.133.0 (``impact/record-fixes-4/
  probe/each_opp_census.txt``, every clause of the bulk repeated for each
  opponent): one card has the three together. Three more type "for each
  opponent, choose up to one target creature that player (or they)
  controls" as a ``TargetOnly`` of ``controller: You`` with no "its
  controller" clause after it (Mega Flare, Shellshock, Tolarian Contempt:
  the same misparse) and one is right (Nihiloor's "tap up to one untapped
  creature you control" is a ``SetTapState``, no ``TargetOnly``): the
  three are left to a row of their own, which moves their removal numbers
  (the backlog). ``test_each_opponents_object_written_as_yours_canary``
  fails once phase writes the filter.

* **A mass verb's "instead" typed as its one-object form.** "Creatures target
  player controls get -1/-1 until end of turn. If this spell was kicked, those
  creatures get -2/-2 until end of turn instead." (Marsh Casualties) is parsed
  as a ``PumpAll`` over the creatures, then, as its ``sub_ability`` under
  ``AdditionalCostPaidInstead``, a ``Pump`` on ``ParentTarget``: one object,
  where "those creatures" are the ones the replaced instruction affects (an
  effect that uses "instead" is a replacement effect, CR 614.1a). The
  ``sub_ability`` is rewritten to the mass verb over the same filter (a copy
  of the ``PumpAll``'s ``target``), so the record holds the kicked arm on the
  objects of the arm it replaces and the numbers weigh the "instead". Gate:
  the replaced instruction is the ``XAll`` of the "instead"'s own verb ``X``
  and the "instead" names ``ParentTarget``. Census at v0.133.0 (every ability
  body of the bulk, ``impact/record-fixes-6/probe/shapecensus.txt``, shape
  (a)): four cards, each "those creatures" of the replaced instruction
  (Marsh Casualties; Dauntless Unity's kicker, Guul Draz Overseer's Swamp and
  Pride of Conquerors' city's blessing, pumps of your own creatures); the
  other "instead" after a ``PumpAll`` (Golden Demise's "instead only
  creatures your opponents control get -2/-2") names ``Any``, other objects,
  and is left alone. ``test_mass_instead_as_one_object_canary`` fails once
  phase types the mass form.

* **A card's own name cut at its comma in a discard cost.** "Grandeur —
  Discard another card named Korlash, Heir to Blackblade: …" (grandeur is an
  ability word, CR 207.2c) is parsed as a ``Discard`` whose ``Named`` filter
  holds the name up to its comma ("korlash") and, as the next cost leaf, an
  ``Unimplemented`` leaf holding the rest ("Heir to Blackblade"): a cost no
  read can place, beside a discard of a card named "korlash", which no card
  is. The
  leaf is dropped and the name written whole, in phase's spelling (lower
  case). Gate: the ``Named`` name, a comma, and the next leaf's description
  are the face's own name. Census at v0.133.0 (every cost of the bulk,
  ``impact/record-fixes-6/probe/shapecensus.txt``, shape (b)): six cards
  (Baru, Fist of Krosa; Korlash, Heir to Blackblade; Linessa, Zephyr Mage;
  Oriss, Samite Guardian; Page, Loose Leaf; Skoa, Embermage), every
  ``Unimplemented`` leaf after a ``Discard`` naming a card.
  ``test_name_split_discard_canary`` fails once phase keeps the name whole.

* **A made token's own "unless" written on the trigger that makes it.** "When
  this creature enters, create a 1/1 blue Wizard creature token with "{1},
  Sacrifice this token: Counter target noncreature spell unless its
  controller pays {1}."" (Mage's Attendant) is parsed as a ``Token`` with no
  ability of its own on a trigger whose ``unless_pay`` is "{1}" paid by the
  triggering spell's controller (``TriggeringSpellController``): the token's
  activated ability is dropped and its "unless" is put on the trigger, so
  every read takes the token as made only where another player declines to
  pay. The trigger is an enters trigger: no spell triggers it, and the
  "unless" belongs to the ability the token has (CR 118.12a: "[Do something]
  unless [a player does something else]" binds it to its own "[do
  something]"). The trigger's ``unless_pay`` is removed; the token's ability
  is not restored (no read counts it). Gate: an ``unless_pay`` whose payer is
  ``TriggeringSpellController`` on a trigger whose ``execute`` chain counters
  nothing (no ``Counter``). Census at v0.133.0 (every trigger of the bulk with
  an ``unless_pay``, ``impact/body-rows/probe/census-unless.txt``): nine
  triggers name that payer; eight counter the spell or ability they watch,
  the "unless" their own (Frost Titan, Strict Proctor, Complicate, Silumgar
  Spell-Eater, Amulet of Safekeeping, Diffusion Sliver, Unsettled Mariner,
  Valkmira, Protector's Shield), and are left alone; the ninth is Mage's
  Attendant. ``test_token_trigger_unless_canary`` fails once phase writes
  the "unless" on the token's own ability.

* **A self-exile returned under an opponent's control, with the controller
  dropped.** "• Exile Sol'Kanar, then return it to the battlefield under an
  opponent's control." (Sol'Kanar the Tainted; Zuko, Conflicted's "return
  him") is parsed as a mode exiling the card itself (a ``ChangeZone`` of
  ``SelfRef`` to ``Exile``) and then a plain ``ChangeZone`` of it to the
  ``Battlefield`` with no ``enters_under``: by CR 110.2a ("that object
  enters the battlefield under that player's control unless the effect
  states otherwise") every read takes it as returned to its controller, a
  blink. The return's ``enters_under`` is written ``Opponent``, the value
  phase types for "enters under the control of an opponent of your choice"
  (Xantcha, Sleeper Agent's replacement); phase writes no ``ChangeZone``
  with another player's ``enters_under`` (281 carry one: ``You`` 277,
  ``ParentTargetOwner`` 2, ``ScopedPlayer`` 2). Gate: a mode (one of
  ``mode_abilities``, its text the ``modal.mode_descriptions`` entry in the
  same place) exiling ``SelfRef``, its next body a ``ChangeZone`` to the
  battlefield of what that took (``reads.returns_what_it_took``) with no
  ``enters_under``, and the mode's text read by the clause grammar as a
  return under an opponent's control
  (:func:`~mtg_utils._card_ir.clause_grammar.returns_to_an_opponent`). The
  description check is what tells the two from a mode returning the card
  under its owner's control: census at v0.133.0 (every mode of the bulk,
  ``impact/blink-link-gaps/fix1-rowcensus.txt``), the structure alone takes
  four modes, Ojutai Exemplars's and MagicConsecrated Sphinx's ("return it
  to the battlefield [tapped] under its owner's control", left alone) and
  these two; of the 63 cards whose record exiles the card itself and then
  returns it to the battlefield (``fix1-census.txt``) no other has it in a
  mode, and no card phase parses returns a card it exiled to the
  battlefield under an opponent's control (``fix1-opp.txt``: Plague
  Reaver's "Sacrifice this creature: … Return this creature to the
  battlefield under that player's control" is a sacrifice and a later
  return, which phase leaves unparsed).
  ``test_self_exile_returned_to_an_opponent_canary`` fails once phase
  writes the controller.

* **A self-exile returned transformed, typed on the earlier target.** "{T}:
  Chandra deals 1 damage to target player or planeswalker. If Chandra has
  dealt 3 or more damage this turn, exile her, then return her to the
  battlefield transformed under her owner's control." (Chandra, Fire of
  Kaladesh) is parsed as the damage, then an unconditional ``ChangeZone``
  to ``Exile`` of ``ParentTarget`` (the damage's target) and nothing after
  it: phase swallows the condition and the return (its parse warning
  ``SwallowedClause``), so every read takes it as an exile of the player's
  planeswalker the damage was aimed at. By the text it is the card itself
  exiled and returned with its back face up (CR 712.11a), a new object
  (CR 400.7). It is rewritten to the form phase types for "If there are
  five or more cards in your graveyard, exile Jace, then return him to the
  battlefield transformed under his owner's control" (Jace, Vryn's
  Prodigy): the exile of ``SelfRef``, then a ``ChangeZone`` of its
  ``ParentTarget`` to the ``Battlefield`` with ``enter_transformed``, each
  under the condition, here phase's form for "~ has dealt N or more damage
  this turn" (``QuantityComparison`` of ``DamageDealtThisTurn`` with the
  card as its ``source``: Whirling Dervish). Gate: a body exiling
  ``ParentTarget`` after an earlier body that names an object, with no
  condition and nothing after it, whose ability's description the clause
  grammar reads as the card exiling itself and returning transformed
  (:func:`~mtg_utils._card_ir.clause_grammar.self_exile_transformed`). The
  description check tells it from a plain exile of the earlier target:
  census at v0.133.0 (``impact/exile-misparses/rowcensus.txt``), the
  structure alone takes 63 faces, the grammar keeps
  Chandra's alone. ``test_self_exile_transformed_canary`` fails once phase
  types the card or the return.

* **Token copies parked, their haste and delayed exile typed on the chosen
  creatures.** "Choose up to two target creatures you don't control. For
  each of those creatures, create a token that's a copy of that creature.
  Those tokens gain haste. Exile them at the beginning of the next end
  step." (Hate Mirage) is parsed as the ``TargetOnly``, the copies parked
  (an ``Unimplemented`` ``unparsed_quantity``), then the haste grant and a
  delayed ``ChangeZone`` to ``Exile`` both on ``ParentTarget``: the chosen
  creatures, another player's. By the text the tokens are made and owned
  by the spell's controller (CR 111.2) and they are what gains haste and is
  exiled. The copies are written in the form phase types for "For each of
  them, create a token that's a copy of that creature" (Twinflame: a
  ``CopyTokenOf`` of ``ParentTarget``, one each, owned by the
  ``Controller``), and the grant and the exile in the form it types for
  "Those tokens gain haste. Exile those tokens at the beginning of the next
  end step" (Saheeli, the Gifted's [-7]: the grant on ``LastCreated`` for
  good, the delayed exile of the ``TrackedSet`` from the battlefield with
  ``uses_tracked_set``). Gate: a chain headed by a ``TargetOnly`` holding an
  ``Unimplemented`` whose clause the clause grammar reads as one token copy
  of each chosen creature
  (:func:`~mtg_utils._card_ir.clause_grammar.copies_each_chosen`) and,
  after it, a delayed trigger exiling ``ParentTarget``. Census at v0.133.0
  (``impact/exile-misparses/rowcensus.txt``): the structure alone takes
  Hate Mirage alone; the grammar reads the parked clause the row writes.
  ``test_parked_copies_exiled_canary`` fails once phase types the copies.

* **"Tokens created with this creature" with the link dropped.** "At the
  beginning of your upkeep, you may exile any number of tokens created with
  this creature." (Tetravus) and "Then exile all other tokens created with
  this creature." (Faerie Artisans) are parsed as an exile of a typeless
  ``Typed`` ``Token`` filter with no controller: any token, any player's.
  The ability refers only to the tokens the card's own ability created
  (CR 607.2c), and where every token instruction of the card is its
  controller's own (a ``Token`` or ``CopyTokenOf`` owned by the
  ``Controller``, no player scope), those are tokens its controller created
  and controls (CR 111.2). Phase has no form for "created with": the filter
  is written with ``controller: You``, the form it types for a token of
  yours (Chitterspitter's "you may sacrifice a token"), the nearest it
  holds: every token it names is yours, the population wider than the text
  on your own side only. Gate: an instruction on such a filter (``Token``,
  with ``Another`` at most), on a face holding at least one token
  instruction and none another player's, whose ability's description the
  clause grammar reads as naming the tokens created with the card
  (:func:`~mtg_utils._card_ir.clause_grammar.tokens_created_with_the_card`).
  Census at v0.133.0 (``impact/exile-misparses/rowcensus.txt``,
  ``tokcensus.txt``): the structure alone takes five faces (Cheer, Killer
  Service and Stangg, Echo Warrior besides, each a token filter of its own:
  a target token, a sacrifice, "tokens created this way"); the
  grammar keeps Tetravus and Faerie Artisans. The other "created with"
  cards are left: Arcane Artisan ("that player creates") and Dual Nature
  ("its controller creates") make tokens for another player too, and
  Tombstone Stairwell for each player, so their tokens can be anyone's;
  Saproling Burst's token instruction is parked, so its maker is not read.
  All six carry ``tokens_only`` by the recovery stage's mark
  (``recovery.mark_created_with``, ADR-0070's amendment "own-token cleanups");
  this row now decides only ``whose``.
  ``test_tokens_created_with_it_canary`` fails once phase types the link.

* **A dug card's exile typed on an earlier target.** "Nahiri's Warcrafting
  deals 5 damage to target creature, planeswalker, or battle. Look at the
  top X cards of your library, where X is the excess damage dealt this way.
  You may exile one of those cards. …" is parsed as the damage, a ``Dig``,
  then a ``ChangeZone`` to ``Exile`` of ``ParentTarget``, which every read
  binds to the damage's target, the permanent dealt damage. By the text the
  exiled card is one of those looked at in the library, no permanent
  (CR 110.1: "A permanent is a card or token on the battlefield"), and
  nothing leaves the battlefield. It is rewritten
  to the form phase types for "Look at the top three cards of target
  player's library. Exile any number of those cards" (Dimir Machinations:
  the exile of the ``TrackedSet`` the ``Dig`` set aside). Gate: an exile of
  ``ParentTarget`` right after a ``Dig``, where a body before it names an
  object the ``ParentTarget`` can be read as; no description check, the
  structure alone being exact: census at v0.133.0
  (``impact/exile-misparses/rowcensus.txt``), of the eleven faces phase
  types with an exile of ``ParentTarget`` right after a ``Dig`` (Psychic
  Surgery, Sealed Fate, Vivien, Champion of the Wilds and eight more) this
  is the only one with an earlier object; on the others ``ParentTarget``
  can name only the dug card, no read misreads it, and they are left
  alone. ``test_dug_card_exile_canary`` fails once phase types the set.

* **An Aura's destroy after a reveal, typed on the revealed card.** "At the
  beginning of the upkeep of enchanted creature's controller, that player
  reveals the top card of their library. If that card is a land card,
  destroy that creature. Otherwise, it gets +3/+3 until end of turn."
  (Paroxysm) is parsed as a ``RevealTop``, then a ``Destroy`` of
  ``ParentTarget`` under a ``TargetMatchesFilter`` of ``Land``: every read
  takes the destroy as of the revealed land card, checked as a land. The
  revealed card is in a library, no permanent (CR 110.1), and only a
  permanent is destroyed or sacrificed (CR 701.8a, 701.21a): "that
  creature" is the one the Aura enchants (CR 303.4b). The destroy is
  written in the form phase types for "destroy enchanted creature"
  (Yoke of the Damned, Parallax Dementia: a ``Typed`` ``Creature`` with
  ``EnchantedBy``), and its condition in the form phase types for a check
  of the revealed card ("If it's a land card, untap this creature" —
  Harsh Deceiver's ``RevealedHasCardType``). Gate: a noncreature,
  non-bestow Aura's trigger body destroying or sacrificing
  ``ParentTarget`` right after a reveal, no earlier body naming an object;
  no description check, the structure alone being exact: census at
  v0.133.0 (``impact/removal-keys-2-fixes/paroxysm-census.txt``), of the 50
  bodies (48 faces) with a removal verb on ``ParentTarget`` right after a
  reveal it is the only destroy or sacrifice (the other 49 are a
  ``ChangeZone`` of the revealed card), and of the 39 bodies of noncreature
  Auras' triggers acting on
  ``ParentTarget`` with no earlier object the others follow no reveal
  (their ``ParentTarget`` is the trigger's own object, which the links
  read). ``test_aura_revealed_destroy_canary`` fails once phase types the
  enchanted creature.

* **A put from among the milled cards with the graveyard dropped.** "When
  Lluwen enters, mill four cards, then you may put a creature or land card
  from among the milled cards on top of your library." (Lluwen, Imperfect
  Naturalist) is parsed as a ``Mill`` of the controller's library, then a
  ``PutAtLibraryPosition`` of an ``Or`` of ``Creature`` and ``Land`` with no
  zone and no controller: every read takes it as a tuck of a permanent on
  the battlefield, either player's. To mill is to put cards from the top of
  a library into that player's graveyard (CR 701.17a), so the card put is a
  card in its controller's graveyard, no permanent (CR 110.1), and only one
  of the cards that mill put there. It is written in the form phase types
  for "an artifact, creature, or land card from among the milled cards"
  (Dredger's Insight, into a hand): a ``TrackedSetFiltered`` of the mill's
  set whose filter is the put's own ``Or``. A read that asks where such a
  set's cards are takes the zone the mill put them in
  (``crosswalk.zone_change_origins`` given the ability's root, over
  ``crosswalk.milled_set``): the card-draw ``select`` link and the
  ``topdeck_stack`` keys. A read of a filter's own zone sees none, so no
  graveyard recursion and no "cards reaching your graveyard" need is read
  off it: the card put was in the library when the ability began. Gate: a
  ``PutAtLibraryPosition`` right after a ``Mill`` of the ``Controller``'s
  library whose filter (a ``Typed``, or an ``Or`` of them) names no zone and
  no controller; no description check, the structure alone being exact:
  census at v0.133.0 (``impact/lluwen-milled-set/census.txt``), of the
  eight faces with a ``PutAtLibraryPosition`` after a ``Mill`` (four right
  after one) it is the only one whose filter names no zone (Glowspore
  Shaman, Halo-Charged Skaab, Sequestered Stash, Flitting Guerrilla and
  Stillness in Motion name the graveyard; Scroll Rack and Tibalt's Trickery
  put cards the card exiled); of the 67 instructions on 65 faces that act
  on a tracked set of milled cards once corrected, it is the only one that
  puts a card on a library (54 into a hand, 10 onto the battlefield, two
  plays). ``test_milled_card_put_canary`` fails once phase types the zone.

* **A target "you own" with the owner dropped.** "Exile target nontoken
  creature you own and the top two cards of your library in a face-down
  pile, shuffle that pile, then cloak those cards." (Become Anonymous) is
  parsed as a ``ChangeZone`` to ``Exile`` of a ``Typed`` ``Creature`` with
  ``NonToken`` and no ``Owned``: any player's creature. A permanent's owner
  is the owner of the card that represents it (CR 110.2). The filter is
  given phase's ``Owned`` of ``You``, the form it types for "target nontoken
  creature you own" (Time Machine) and "target creature you own"
  (Northampton Farm), which the links read as yours (the owner's ruling of
  2026-12-14, "Yours, everywhere"). Gate: a one-object instruction (no mass
  verb) on a ``Typed`` filter with no controller, no zone and no owner,
  whose string types sit inside one object phrase the ability's description
  names as one "you own", read by the shared clause grammar
  (:func:`~mtg_utils._card_ir.clause_grammar.targets_you_own`). The
  description check is what keeps every other one-object instruction out
  (the structure alone takes nearly every "destroy target creature"):
  census at v0.133.0 (``impact/removal-keys-2-fixes/owned-text-census.txt``),
  of the bodies whose ability the grammar reads as naming an object "you
  own" with a ``Typed`` filter holding no owner and no controller, three
  are left after the owned ones: Become Anonymous, the row's; Scarab of the
  Unseen's return of the Auras attached to the owned target and The Eagles
  Are Coming!'s return of each chosen creature, both mass verbs over a
  target whose own ``TargetOnly`` holds the ``Owned``; five more whose "you
  own" names another object than the filter (Word of Undoing's "white
  Auras you own", Remove Enchantments, Cloudkill, Mycelic Ballad, Rarity)
  are kept out by the types or the mass verb.
  ``test_dropped_owned_target_canary`` fails
  once phase types the owner.

* **One cast from among the cards just exiled, its limit dropped.** "exile
  them face down. Then you may cast a Hero or noncreature spell from among
  cards exiled with ~ without paying its mana cost." (Scarlet Witch, Chaotic
  Avenger) is typed as a ``CastFromZone`` with no ``driver``, as "cast any
  number of spells from among cards exiled with ~" is (Forger's Foundry).
  Phase types the same offer elsewhere with the casts it allows
  (``driver: {ResolutionWindow: {bounds: {max_casts: 1}}}`` — Herald of
  Amity's "You may cast an Aura spell from among them without paying its mana
  cost"), and that is written on. Gate: a ``CastFromZone`` with no ``driver``
  and no ``duration`` right after an ``ExileTop``, in an ability whose
  description lets you cast one spell from among the cards exiled with the
  card (the shared clause grammar, :func:`~mtg_utils._card_ir.clause_grammar.
  casts_one_from_among`; the structure alone also holds Ral, Leyline
  Prodigy's "cast instant and sorcery spells from among them this turn"); one
  card at v0.133.0. ``test_one_cast_from_among_canary`` fails once phase types
  the limit.

* **Damage to a spell's controller typed as damage to the spell.** "Whenever
  a red creature or spell deals damage, ~ deals that much damage to that
  creature's or spell's controller" (Justice) is typed as a ``DealDamage`` of
  ``TriggeringSource``, the source itself. A spell is dealt no damage (CR
  120.1: battles, creatures, planeswalkers and players are), so where the
  damage trigger's source can be a spell (a ``Typed`` ``Card`` arm of its
  ``valid_source``) the recipient is written as phase writes "that source's
  controller" (Flameblade Angel: ``ParentTargetController``). Of the three
  damage triggers dealing damage to their ``TriggeringSource`` at v0.133.0,
  Justice is the only one whose source can be a spell (Guilty Conscience's
  enchanted creature and Tephraderm's creature are rightly dealt it): no
  description check. ``test_spell_source_damage_canary`` fails once phase
  types the controller.

* **"Any target" for a player phase could not read.** "~ deals 4 damage to
  the controller of the last red instant or sorcery spell that dealt damage
  to you this turn" (Suffocation) is typed as a ``DealDamage`` of ``Any``
  with a ``TargetFallback`` parse warning ("parse_target could not
  classify") naming the phrase. Where the shared clause grammar reads that
  phrase as a player (:func:`~mtg_utils._card_ir.clause_grammar.
  names_a_player`), the recipient is written as phase writes "that
  creature's controller" (Chandra's Outrage: ``ParentTargetController``), a
  player: no permanent is dealt the damage. Census at v0.133.0: of the three
  faces with a ``DealDamage`` of ``Any`` and such a warning, the grammar
  reads two (Suffocation; Your Inescapable Doom, legal nowhere); Dual
  Doomsuits's "instead" names no player. ``test_fallback_player_damage_
  canary`` fails once phase types the player.

* **"That player" typed as the enchanted object.** "At the beginning of the
  upkeep of enchanted creature's controller, that player may pay {3}. If
  they don't, ~ deals 2 damage to that player and you tap that creature"
  (Mind Whip) is typed with the damage on ``ParentTarget``, the object every
  other verb of such a trigger names. Phase types every other damage of a
  trigger at a step of the attached object's controller's turn
  (``valid_target`` ``ParentTargetController``) on that player (Cursed Land,
  Festering Wound, Power Leak: ``TriggeringPlayer``), which the damage is
  written as. Of the 34 such triggers at v0.133.0, Mind Whip's is the only
  ``DealDamage`` of ``ParentTarget``: no description check.
  ``test_attached_controller_damage_canary`` fails once phase types the
  player.

* **"Destroy the rest" typed as the chosen.** "Each player chooses a creature
  they control. Destroy the rest." (Divine Reckoning) and "Choose a creature
  at random, then destroy the rest." (Last One Standing) are typed as a
  ``Destroy`` of the choice's ``TrackedSet``: the chosen creatures, where the
  text destroys every other one. Phase writes "Choose up to one creature.
  Destroy the rest." (Duneblast) as a ``DestroyAll`` of the type with
  ``Not`` ``InTrackedSet``, which the ``Destroy`` is written as. The
  structure alone over-matches (39 abilities destroy, sacrifice or damage a
  ``TrackedSet``: "destroy those lands" — Sundering Titan; "Destroy those
  creatures" — Highcliff Felidar), so the description is read by the shared
  clause grammar (:func:`~mtg_utils._card_ir.clause_grammar.
  rest_destroyed`: a choice of a card type, then "destroy the rest"); the
  two are the cards it reads at v0.133.0. Global Ruin and Stick Together
  ("then sacrifices the rest") are a sacrifice, whose phase form
  (``ChooseAndSacrificeRest``) names card types and no basic land type or
  party: left. ``test_rest_destroyed_canary`` fails once phase types the
  rest.

* **An Aura's trigger on its enchanted permanent with the enchant
  restriction dropped.** "Enchant nonbasic land / When enchanted land
  becomes tapped, destroy it." (Uncontrolled Infestation) has no ``Enchant``
  keyword in phase's record (phase drops an enchant restriction it cannot
  parse: 27 faces at v0.133.0 open on one and carry no keyword), and its
  trigger watches ``AttachedTo``, so nothing types the permanent (CR
  303.4a), and the destroy names no type.
  Where the trigger opens on "When[ever] enchanted <type>" (the shared
  clause grammar, :func:`~mtg_utils._card_ir.clause_grammar.
  enchanted_trigger_type`), its ``valid_card`` is written as phase writes
  "When enchanted artifact is put into a graveyard" (Gremlin Infestation: a
  ``Typed`` of the type with ``EnchantedBy``). Two at v0.133.0: Uncontrolled
  Infestation and Decomposition ("When enchanted creature dies, its
  controller loses 2 life"). ``test_untyped_enchanted_trigger_canary``
  fails once phase types the keyword.

* **A choice of a land of each basic land type left unparsed.** "When ~
  enters or leaves the battlefield, choose a land of each basic land type,
  then destroy those lands" (Sundering Titan) parks the choice
  (``Unimplemented``), so "destroy those lands" (a ``Destroy`` of its
  ``TrackedSet``) names no type. Where the shared clause grammar reads the
  parked clause as that choice (:func:`~mtg_utils._card_ir.clause_grammar.
  basic_type_choice`) and a destroy of the set follows, it is typed as
  phase types "Choose a Giant creature you control" (Crush Underfoot: a
  ``TargetOnly`` chosen as the ability resolves, CR 115.10a). Its two
  triggers, the one card at v0.133.0. ``test_basic_type_choice_canary``
  fails once phase types the choice.

* **A second target dropped after a card is moved.** "You may put target
  creature card from your graveyard on top of your library. If you do, ~
  deals damage equal to that card's power to target creature." (Dead
  Reckoning) is typed with the damage on ``ParentTarget``: the card moved,
  in a graveyard, which is dealt no damage (CR 120.1; a card in a graveyard
  is no permanent, CR 110.1). Where the object the chain named just before
  is a card in a graveyard, hand, library or exile and the description
  names a target creature as the recipient (the shared clause grammar,
  :func:`~mtg_utils._card_ir.clause_grammar.power_damage_target`, which now
  reads "that card's power" too), the target is written as phase writes "~
  deals 4 damage to target creature" (Flame Slash: a ``Typed``
  ``Creature``). The one ``DealDamage`` of ``ParentTarget`` after such a
  card at v0.133.0. ``test_card_zone_recipient_canary`` fails once phase
  types the target.

* **The target player's board written as yours.** "Creatures target player
  controls can't block this turn. ~ deals 1 damage to each white and/or blue
  creature that player controls." (Ember Gale): phase writes the first
  filter ``controller: TargetPlayer`` and the damage's ``controller: You``.
  Where an effect after one naming ``TargetPlayer`` writes ``You`` and the
  ability's text names permanents "that player controls" and none "you
  control" (the shared clause grammar, :func:`~mtg_utils._card_ir.
  clause_grammar.names_that_players_not_yours`), the later filters are
  written ``TargetPlayer``. The structure alone also holds Nature's Will
  ("tap all lands that player controls and untap all lands you control"),
  which the grammar keeps; one card at v0.133.0.
  ``test_target_players_board_as_yours_canary`` fails once phase writes it.

* **The permanents tapped to pay for the card's abilities, written as every
  one.** "When ~ dies, destroy all Merfolk tapped this turn to pay for its
  abilities." (Vodalian War Machine): phase drops "tapped … to pay" and
  destroys every Merfolk, with no controller. Where the trigger's text says
  so (:func:`~mtg_utils._card_ir.clause_grammar.
  tapped_to_pay_for_its_abilities`) and the card's own activated abilities
  tap permanents of the destroyed filter's types as a cost ("Tap an untapped
  Merfolk you control"), the filter is given that cost's controller (the
  cost's own "you control"). The "tapped this
  turn" stays unread (the destroy still reads all of your Merfolk); one card
  at v0.133.0. ``test_paid_taps_destroyed_canary`` fails once phase writes
  it.

Pure functions over plain dicts; nothing here reads the mirror or a tree.
"""

from __future__ import annotations

import copy
import itertools
import json
import re
from collections.abc import Iterable, Iterator
from typing import NamedTuple, cast

from mtg_utils._card_ir.clause_grammar import (
    CardGroup,
    ChosenCreature,
    EscapeTrigger,
    ParkedPump,
    PerpetualSubject,
    PowerDamageTarget,
    PumpSubject,
    SacrificedGuard,
    SelfTransform,
    SplitPump,
    attached_attackers_kind,
    basic_type_choice,
    binding_sentence,
    casts_one_from_among,
    chooses_without_target,
    chosen_creature,
    copies_each_chosen,
    die_result_counters,
    drawn_card_subtype,
    enchanted_trigger_type,
    escape_trigger,
    guard_sentence,
    lead_object,
    names_a_gate,
    names_a_player,
    names_that_players_not_yours,
    opens_with_choice,
    opponent_has_you_create,
    parked_conjure,
    parked_mana,
    parked_perpetual_change,
    parked_pump,
    per_opponent_head,
    power_damage_target,
    pumped_subject,
    rest_destroyed,
    returns_to_an_opponent,
    sacrificed_guard,
    self_exile_transformed,
    split_pump,
    starting_player_tapped,
    static_pump_line,
    subtype_keyword_grant,
    tapped_to_pay_for_its_abilities,
    targets_you_own,
    tokens_created_with_the_card,
    untargeted_object_effects,
    verb_list_pump,
)
from mtg_utils._card_ir.crosswalk.reads import (
    FLIP_OUTCOME_FIELDS,
    INSTEAD_CONDITIONS,
    returns_what_it_took,
)
from mtg_utils._card_ir.dropped_keywords import PHASE_KEYWORDS, add_keyword, static_def
from mtg_utils._card_ir.perpetual_rules import (
    PERPETUAL_RESIDUES,
    card_by_zones,
    earlier_object,
    tracked_population,
    trigger_object,
)

#: The fields that hold an ability's head body: a face's ``abilities`` entries
#: and a trigger's ``execute``. A ``sub_ability`` follows an earlier effect, whose
#: target its ``ParentTarget`` can name.
_HEAD_FIELDS = ("abilities", "execute")
_OWN_POWER = {"type": "Ref", "qty": {"type": "Power", "scope": {"type": "Target"}}}
_EACH_CREATURE = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": None,
    "properties": [],
}


def _head_bodies(node: object) -> Iterator[dict]:
    """Every ability body under ``node`` that heads its chain
    (:data:`_HEAD_FIELDS`), a granted or chapter ability's included."""
    if isinstance(node, list):
        for item in node:
            yield from _head_bodies(item)
        return
    if not isinstance(node, dict):
        return
    for key, value in node.items():
        if key in _HEAD_FIELDS:
            for body in value if isinstance(value, list) else (value,):
                if isinstance(body, dict):
                    yield body
        yield from _head_bodies(value)


def _is_self_damage_sweep(effect: object) -> bool:
    """A heading ``DealDamage`` each object deals to itself by its own power, with
    no earlier effect for its ``ParentTarget`` to name."""
    return (
        isinstance(effect, dict)
        and _deals_damage_to_itself(effect)
        and effect.get("amount") == _OWN_POWER
    )


def _deals_damage_to_itself(effect: object) -> bool:
    """Phase's targeted form of "deals damage to itself": a ``DealDamage`` on
    ``ParentTarget`` with ``damage_source: Target``."""
    return (
        isinstance(effect, dict)
        and effect.get("type") == "DealDamage"
        and effect.get("damage_source") == "Target"
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    )


def _ability_bodies(node: object) -> Iterator[dict]:
    """Every ability-shaped body under ``node``: a dict holding an ``effect``."""
    if isinstance(node, list):
        for item in node:
            yield from _ability_bodies(item)
        return
    if not isinstance(node, dict):
        return
    if isinstance(node.get("effect"), dict):
        yield node
    for value in node.values():
        yield from _ability_bodies(value)


def _is_split_flip(body: dict) -> bool:
    """A ``FlipCoins`` with no ``lose_effect`` (a ``win_effect`` only, or no
    outcome at all) whose ``sub_ability`` is a ``FlipCoins`` of the same
    ``flips`` with only a ``lose_effect``."""
    flip = body["effect"]
    second = (body.get("sub_ability") or {}).get("effect") or {}
    return (
        flip.get("type") == "FlipCoins"
        and second.get("type") == "FlipCoins"
        and flip.get("flips") == second.get("flips")
        and not flip.get("lose_effect")
        and bool(second.get("lose_effect"))
        and not second.get("win_effect")
    )


def _kicked_reissues(rec: dict) -> list[tuple[dict, dict, dict]]:
    """``(head, before, reissue)`` for each ability whose first instruction is
    issued again later in its chain under phase's plain kicker condition
    (``AdditionalCostPaid``) with the same type and ``filter`` and another
    ``count``; ``before`` is the body the re-issue follows. Only on a record
    whose own parse warning names the swallowed "instead" (phase's
    ``Replacement_Instead`` detector): a kicker that ADDS a second search
    would be typed the same way, rightly, and carries no such warning."""
    if not any(
        isinstance(warning, dict) and warning.get("detector") == "Replacement_Instead"
        for warning in rec.get("parse_warnings") or ()
    ):
        return []
    out: list[tuple[dict, dict, dict]] = []
    for head in _head_bodies(rec):
        first = head.get("effect") or {}
        if first.get("filter") is None:
            continue
        for before, body in itertools.pairwise(_chain(head)):
            effect = body.get("effect") or {}
            if (
                (body.get("condition") or {}).get("type") == "AdditionalCostPaid"
                and effect.get("type") == first.get("type")
                and effect.get("filter") == first.get("filter")
                and effect.get("count") != first.get("count")
            ):
                out.append((head, before, body))
                break
    return out


def _as_instead(head: dict, before: dict, reissue: dict) -> None:
    """Rewrite one :func:`_kicked_reissues` hit in place, in Grow from the
    Ashes' form."""
    kept = list(
        itertools.takewhile(lambda b: b is not reissue, _chain(head.get("sub_ability")))
    )
    before["sub_ability"] = None
    own = list(_chain(reissue))
    own_types = {_effect_type(b) for b in own}
    last = max(
        (i for i, b in enumerate(kept) if _effect_type(b) in own_types), default=-1
    )
    if last + 1 < len(kept):
        own[-1]["sub_ability"] = copy.deepcopy(kept[last + 1])
    reissue["condition"] = {"type": "AdditionalCostPaidInstead"}
    reissue.pop("sub_link", None)
    # ``head`` itself when nothing came between: its ``sub_ability`` is None now
    reissue["else_ability"] = head.get("sub_ability")
    head["sub_ability"] = reissue


def _effect_type(body: dict) -> object:
    """The ``type`` of a body's effect."""
    return (body.get("effect") or {}).get("type")


def _sacrifices(node: object) -> bool:
    """Whether a cost (or an additional cost) holds a ``Sacrifice``."""
    if isinstance(node, list):
        return any(_sacrifices(item) for item in node)
    if not isinstance(node, dict):
        return False
    return node.get("type") == "Sacrifice" or any(_sacrifices(v) for v in node.values())


def _sacrificed_guards(rec: dict) -> list[tuple[dict, dict]]:
    """``(body, condition)`` for each sentence an unparsed guard on the object
    a cost sacrificed gates (:func:`~mtg_utils._card_ir.clause_grammar.
    sacrificed_guard`): the condition phase types for it on Hellish
    Sideswipe, ``CostPaidObjectMatchesFilter``."""
    guards = [
        (guard, read)
        for warning in rec.get("parse_warnings") or ()
        if isinstance(warning, dict)
        and (gap := warning.get("gap") or {}).get("kind") == "unparsed_condition"
        and isinstance(guard := gap.get("guard"), str)
        and (read := sacrificed_guard(guard)) is not None
    ]
    if not guards:
        return []
    out: list[tuple[dict, dict]] = []
    extra = _sacrifices(rec.get("additional_cost"))
    for head in rec.get("abilities") or ():
        if not isinstance(head, dict) or not (extra or _sacrifices(head.get("cost"))):
            continue
        # the body each new sentence after the head's own begins with
        starts = [
            b
            for b in _chain(head.get("sub_ability"))
            if b.get("sub_link") == "SequentialSibling"
        ]
        text = str(head.get("description") or "")
        for guard, read in guards:
            index = guard_sentence(text, guard)
            # None, or 0: the head's own sentence, which phase gave no condition
            if (
                index
                and index <= len(starts)
                and starts[index - 1].get("condition") is None
            ):
                out.append((starts[index - 1], _cost_paid_condition(read)))
    return out


def _cost_paid_condition(read: SacrificedGuard) -> dict:
    """Hellish Sideswipe's condition over the sacrificed object's type and
    quality."""
    kind, value = read.quality
    prop = (
        {"type": "HasSupertype", "value": value}
        if kind == "supertype"
        else {"type": value}
    )
    return {
        "type": "CostPaidObjectMatchesFilter",
        "filter": {
            "type": "Typed",
            "type_filters": [read.card_type],
            "controller": None,
            "properties": [prop],
        },
    }


#: The card types a ``Labeled`` choice may name for a chosen-type sweep
#: (CR 205.2a's permanent types).
_PERMANENT_CARD_TYPES = frozenset(
    {"Artifact", "Battle", "Creature", "Enchantment", "Land", "Planeswalker"}
)


def _chosen_card_type_sweep(body: dict) -> list[str] | None:
    """The card types a ``Choose`` among ``Labeled`` card-type options names,
    when its ``sub_ability`` is a mass effect over ``Permanent`` filtered by
    ``IsChosenCreatureType``; else ``None``."""
    effect = body["effect"]
    if effect.get("type") != "Choose":
        return None
    choice = effect.get("choice_type")
    labeled = choice.get("Labeled") if isinstance(choice, dict) else None
    options = labeled.get("options") if isinstance(labeled, dict) else None
    if not options or not set(options) <= _PERMANENT_CARD_TYPES:
        return None
    nxt = (body.get("sub_ability") or {}).get("effect") or {}
    target = nxt.get("target") or {}
    props = [
        p.get("type") for p in target.get("properties") or () if isinstance(p, dict)
    ]
    if (
        target.get("type") != "Typed"
        or target.get("type_filters") != ["Permanent"]
        or props != ["IsChosenCreatureType"]
    ):
        return None
    return list(options)


#: A parent ability's description naming its target's controller as the one
#: who manifests (:func:`_bare_target_manifest`).
_CONTROLLER_MANIFESTS_RX = re.compile(r"\bIts controller manifests dread\b")


def _bare_target_manifest(body: dict, said: object) -> bool:
    """An ability whose ``sub_ability`` is a bare ``ManifestDread`` with no
    ``player_scope``, where the ability's own description (a trigger's, for the body
    it executes: ``said``) says "Its controller manifests dread". The structure alone
    over-matches: six cards carry a scopeless ``ManifestDread`` sub, and four of them
    (Glitch Interpreter, Stay Hidden, Stay Silent, Unnerving Grasp) have you manifest;
    Unwanted Remake and Fear of Impostors name the target's controller."""
    sub = body.get("sub_ability")
    return (
        isinstance(sub, dict)
        and (sub.get("effect") or {}).get("type") == "ManifestDread"
        and not sub.get("player_scope")
        and bool(_CONTROLLER_MANIFESTS_RX.search(str(said or "")))
    )


def _attached_attack_kind(trig: object) -> str | None:
    """``Equipment`` / ``Aura`` for a trigger phase left an ``Unknown`` mode,
    with no ``valid_card``, whose parked clause watches equipped / enchanted
    attackers
    (:func:`~mtg_utils._card_ir.clause_grammar.attached_attackers_kind`)."""
    if not isinstance(trig, dict) or trig.get("valid_card"):
        return None
    mode = trig.get("mode")
    clause = mode.get("Unknown") if isinstance(mode, dict) else None
    return attached_attackers_kind(clause) if isinstance(clause, str) else None


def _parked_subtype_grant(body: dict) -> dict | None:
    """The ``Continuous`` static phase types for a keyword grant to a subtype you
    control (Puresteel Paladin's form), for an ``Unimplemented``
    ``static_structure`` ability whose line the clause grammar reads as one
    (:func:`~mtg_utils._card_ir.clause_grammar.subtype_keyword_grant`); else
    ``None``. Of the 16 parked keyword-grant statics in phase v0.118.0's
    card-data, only Umbra Mystic's grants to one subtype you control and nothing
    else (census 2026-11-09)."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") != (
        "static_structure"
    ):
        return None
    line = str(effect.get("description") or "")
    grant = subtype_keyword_grant(line)
    adds = (
        [a for kw in sorted(grant[1]) if (a := add_keyword(kw, line))] if grant else []
    )
    if not grant or not adds:
        return None
    affected = {
        "type": "Typed",
        "type_filters": [{"Subtype": grant[0]}],
        "controller": "You",
        "properties": [],
    }
    return static_def(affected, adds, line)


#: A trigger returning a creature card "with power less than ~'s" (Mirko,
#: Obsessive Theorist), whose bound phase v0.118.0 drops from the target.
_RELATIVE_POWER_RETURN_RX = re.compile(r"\bcreature card with power less than ~'s\b")


def _relative_power_return(trig: object) -> dict | None:
    """The target filter of a trigger's graveyard-to-battlefield return that
    carries no power bound though its description says "with power less than
    ~'s", else ``None``."""
    if not isinstance(trig, dict) or not _RELATIVE_POWER_RETURN_RX.search(
        str(trig.get("description") or "")
    ):
        return None
    effect = (trig.get("execute") or {}).get("effect") or {}
    target = effect.get("target") or {}
    props = target.get("properties") or []
    if (
        effect.get("type") != "ChangeZone"
        or effect.get("destination") != "Battlefield"
        or target.get("type") != "Typed"
        or not any(
            p.get("type") == "InZone" and p.get("zone") == "Graveyard" for p in props
        )
        or any(p.get("type") == "PtComparison" for p in props)
    ):
        return None
    return target


#: The power bound phase types for "power less than this creature's"
#: (Apprentice Sharpshooter's form, with ``LT``).
_LESS_POWER_THAN_SOURCE = {
    "type": "PtComparison",
    "stat": "Power",
    "scope": "Current",
    "comparator": "LT",
    "value": {"type": "Ref", "qty": {"type": "Power", "scope": {"type": "Source"}}},
}


def _countered_graveyard_exile(body: dict) -> dict | None:
    """The ``sub_ability`` effect of a ``Counter`` that exiles its
    ``ParentTarget`` (the countered spell) with ``origin: Graveyard``, else
    ``None``. The structure is the key: all 21 cards carrying it say "exile it
    instead" (census 2026-11-09, v0.118.0)."""
    sub = (body.get("sub_ability") or {}).get("effect") or {}
    if body["effect"].get("type") == "Counter" and _graveyard_exile_of_parent(sub):
        return sub
    return None


def _exiles_parent(effect: dict) -> bool:
    """A ``ChangeZone`` to ``Exile`` of its ``ParentTarget``."""
    return (
        effect.get("type") == "ChangeZone"
        and effect.get("destination") == "Exile"
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    )


def _graveyard_exile_of_parent(effect: dict) -> bool:
    """A ``ChangeZone`` exiling its ``ParentTarget`` with ``origin: Graveyard``."""
    return _exiles_parent(effect) and effect.get("origin") == "Graveyard"


def _cast_trigger_graveyard_exile(trig: object) -> dict | None:
    """The effect of a ``SpellCast`` trigger that exiles its ``ParentTarget``
    (the cast spell) with ``origin: Graveyard``, else ``None``: the 2 cards
    carrying it say "exile that card ... instead of putting it into your
    graveyard as it resolves" (census 2026-11-09, v0.118.0)."""
    if not isinstance(trig, dict) or trig.get("mode") != "SpellCast":
        return None
    effect = (trig.get("execute") or {}).get("effect") or {}
    return effect if _graveyard_exile_of_parent(effect) else None


def _chain(body: object) -> Iterator[dict]:
    """An ability body and each ``sub_ability`` after it."""
    while isinstance(body, dict):
        yield body
        body = body.get("sub_ability")


class _Earlier(NamedTuple):
    """What precedes a body in its chain: any effect at all, one that names
    an object (a target, a filter) a later "it" could mean, and the effect just
    before it."""

    any: bool = False
    object: bool = False
    last: dict | None = None


#: An effect's ``target`` that names the card itself or a player, never an
#: object a later "it" could mean.
_NO_OBJECT_TARGETS = frozenset({"SelfRef", "Controller", "Player"})


def _names_object(body: dict) -> bool:
    target = (body.get("effect") or {}).get("target")
    return isinstance(target, dict) and target.get("type") not in _NO_OBJECT_TARGETS


def _with_earlier(chain: Iterable[dict]) -> Iterator[tuple[dict, _Earlier]]:
    earlier = _Earlier()
    for body in chain:
        yield body, earlier
        effect = body.get("effect")
        earlier = _Earlier(
            any=True,
            object=earlier.object or _names_object(body),
            last=effect if isinstance(effect, dict) else None,
        )


def _chains_with_modes(head: object) -> Iterator[tuple[dict, _Earlier]]:
    """The bodies of ``head``'s chain, and of each mode's chain a body of it
    offers (``mode_abilities``: Chaos Balor's "choose two at random")."""
    for body, earlier in _with_earlier(_chain(head)):
        yield body, earlier
        for mode in body.get("mode_abilities") or ():
            yield from _chains_with_modes(mode)


def _described_bodies(rec: dict) -> Iterator[tuple[dict, str, dict | None, _Earlier]]:
    """``(body, description, trigger, earlier)`` for every body of each ability's
    and each trigger's own chain, its modes' included: the description is the
    ability's or trigger's whole text, ``trigger`` the trigger a body runs for
    (``None`` in an ability), ``earlier`` what precedes the body in its chain."""
    for ability in rec.get("abilities") or ():
        if isinstance(ability, dict):
            description = str(ability.get("description") or "")
            for body, earlier in _chains_with_modes(ability):
                yield body, description, None, earlier
    for trig in rec.get("triggers") or ():
        if isinstance(trig, dict):
            description = str(trig.get("description") or "")
            for body, earlier in _chains_with_modes(trig.get("execute")):
                yield body, description, trig, earlier


def _pump_amount(written: str) -> dict:
    """Phase's amount node for a signed amount as written: ``Variable`` for X
    ("+X", "-X"), ``Fixed`` otherwise."""
    if written[1:].upper() == "X":
        return {"type": "Variable", "value": written.lstrip("+").upper()}
    return {"type": "Fixed", "value": int(written)}


def _pump_target(pump: ParkedPump, trig: dict | None, earlier: _Earlier) -> dict | None:
    """The target phase writes for ``pump``'s subject; ``None`` for a pronoun
    that names nothing this row can know: an "it" outside a trigger or after an
    effect that names an object (it may be that object, phase's
    ``ParentTarget``; after "you get {E}" it is still the trigger's source —
    Razorfield Ripper), a "those creatures" with no earlier effect for it to
    name."""
    who = pump.subject
    if who.recipient == "self":
        return {"type": "SelfRef"}
    if who.recipient == "it":
        if trig is None or earlier.object:
            return None
        watches_itself = (trig.get("valid_card") or {}).get("type") == "SelfRef"
        return {"type": "SelfRef" if watches_itself else "TriggeringSource"}
    if who.recipient == "those":
        return {"type": "TrackedSet", "id": 0} if earlier.any else None
    if who.recipient == "target":
        return _target_filter(who)
    if who.recipient not in ("attached", "group"):
        return None
    return _group_filter(who)


def _group_filter(who: PumpSubject) -> dict:
    """The ``Typed`` filter phase writes for a group of creatures or the one an
    Equipment or Aura is attached to: "equipped creature" (``EquippedBy``),
    "other creatures you control" (``Another``), "attacking creatures", "Ally
    creatures you control" (the subtype), "of the chosen type"
    (``IsChosenCreatureType`` — Coalition Construct)."""
    types: list[object] = ["Creature"]
    if who.subtype is not None:
        types.append({"Subtype": who.subtype})
    named = (
        who.attachment,
        "Another" if who.other else None,
        "Attacking" if who.attacking else None,
        "IsChosenCreatureType" if who.chosen_type else None,
    )
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": "You" if who.yours else None,
        "properties": [{"type": name} for name in named if name is not None],
    }


#: The targets phase writes on a ``Pump`` (one object); any other is a
#: ``PumpAll``'s (a group: a filter, or the set an earlier effect acted on).
_ONE_OBJECT = frozenset({"SelfRef", "TriggeringSource"})


def _x_amount(written: str) -> dict:
    """Phase's quantity for a signed X as written ("+X", "-X"): the bare X it
    leaves unresolved (``Variable`` ``X``, as its ``RollDie`` count types
    "Roll X six-sided dice"), negative as a ``Multiply`` by -1 (Quag
    Sickness's "-1/-1 for each Swamp")."""
    ref = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
    return (
        {"type": "Multiply", "factor": -1, "inner": ref} if written[0] == "-" else ref
    )


def _parked_static_pump(body: dict) -> dict | None:
    """The ``Continuous`` static phase types for "Enchanted creature gets
    -X/-0, where X is …" (Fear of Death's: ``EnchantedBy``, an
    ``AddDynamicPower`` for the X, no modification for a 0), for an
    ``Unimplemented`` ``static_structure`` ability whose line the clause
    grammar reads as a pump of the attached creature by an X it binds and
    nothing more (:func:`~mtg_utils._card_ir.clause_grammar.static_pump_line`:
    "Enchanted creature gets -X/-X, where X is the number of creature cards
    in its controller's graveyard" — Death's Approach). The X stays the bare
    X (:func:`_x_amount`), its binding unread, as the parked pump row leaves
    an X it can't bind; a fixed amount is written as phase writes one. Else
    ``None``."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") != (
        "static_structure"
    ):
        return None
    line = str(effect.get("description") or "")
    pump = static_pump_line(line)
    if pump is None:
        return None
    mods = []
    for stat, written in (("Power", pump.power), ("Toughness", pump.toughness)):
        if written[1:].upper() == "X":
            mods.append({"type": f"AddDynamic{stat}", "value": _x_amount(written)})
        elif int(written):
            mods.append({"type": f"Add{stat}", "value": int(written)})
    affected = {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": None,
        "properties": [{"type": pump.subject.attachment}],
    }
    return static_def(affected, mods, line)


def _player_target_pumps(rec: dict) -> list[tuple[dict, PumpSubject]]:
    """Each ``Pump`` phase writes on a bare ``Player`` target, with the
    targeted creature its sentence names
    (:func:`~mtg_utils._card_ir.clause_grammar.pumped_subject`): "Target
    player creates X 2/2 black Zombie creature tokens, then up to one target
    creature gets -1/-1 until end of turn for each Zombie that player
    controls" (Dark Salvation) is typed as the pump alone, on the player. A
    player has no toughness to lower (CR 302.4: "Power and toughness are
    characteristics only creatures have"); phase types "Target creature
    gets -X/+X until end of turn" on a ``Typed`` creature (Belbe's Armor),
    which the row writes, "up to one" as the body's ``multi_target``
    (:func:`_sub_body`'s). The only
    such pump in phase v0.133.0's card-data (census 2026-12-14)."""
    out: list[tuple[dict, PumpSubject]] = []
    for body, description, _trig, _earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        if (
            effect.get("type") != "Pump"
            or (effect.get("target") or {}).get("type") != "Player"
        ):
            continue
        who = pumped_subject(str(body.get("description") or description or ""))
        if who is not None and who.recipient == "target":
            out.append((body, who))
    return out


def _die_result_counters(rec: dict) -> list[tuple[dict, dict]]:
    """Each ``unparsed_quantity`` residue right after a ``RollDie`` phase
    typed with no results, in a chain that names a creature before it, whose
    clause the shared clause grammar reads as counters put on that creature
    for each even or odd result
    (:func:`~mtg_utils._card_ir.clause_grammar.die_result_counters`: "Choose
    target creature. Roll X six-sided dice. For each even result, put two
    -1/-1 counters on that creature." — Attempted Murder), with the
    ``PutCounter`` written in its place: phase's form for counters on the
    creature an earlier ``TargetOnly`` names (``ParentTarget``), the count
    the dice's own count, as rolled (CR 706.1), its share of results and the
    counters a result puts unread: phase has no quantity for a count of
    results over several dice (no ``RollDie`` in its v0.133.0 card-data has
    results with a count other than one). The only such residue there
    (census 2026-12-14)."""
    out: list[tuple[dict, dict]] = []
    for body, _description, _trig, earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        roll = earlier.last or {}
        if (
            effect.get("type") != "Unimplemented"
            or effect.get("name") != "unparsed_quantity"
            or roll.get("type") != "RollDie"
            or roll.get("results")
            or not earlier.object
        ):
            continue
        kind = die_result_counters(str(effect.get("description") or ""))
        if kind is None:
            continue
        out.append(
            (
                body,
                {
                    "type": "PutCounter",
                    "count": copy.deepcopy(roll.get("count")),
                    "counter_type": kind,
                    "target": {"type": "ParentTarget"},
                },
            )
        )
    return out


#: The ``produced`` phase writes for each typed form of a parked add
#: (``parked_marks.ManaForm``), given its amount.
_PRODUCED: dict[str, str] = {"colorless": "Colorless", "chosen color": "ChosenColor"}
#: The recipient phase writes for each player a parked add's subject names
#: (``parked_marks.ManaAdder``): none for the controller, ``Player`` for a
#: player the card's controller picks.
_RECIPIENTS: dict[str, dict | None] = {"you": None, "chosen": {"type": "Player"}}


def _parked_typed_adds(rec: dict) -> list[tuple[dict, dict]]:
    """Each body whose effect is an ``Unimplemented`` residue the shared
    clause grammar reads whole as an add phase types elsewhere
    (``clause_grammar.parked_mana``: a ``form``, a stated amount, a subject of
    :data:`_RECIPIENTS`), with the ``Mana`` written in its place: "A player of
    your choice adds {C}" (Victory Chimes), "Add one mana of a chosen color"
    (Desert Cenote). The only two legal cards of that shape (census
    2026-12-15)."""
    out: list[tuple[dict, dict]] = []
    for body, _description, _trig, _earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        if effect.get("type") != "Unimplemented":
            continue
        read = parked_mana(str(effect.get("description") or ""))
        if (
            read is None
            or not read.form
            or read.amount is None
            or read.who not in _RECIPIENTS
        ):
            continue
        mana: dict = {
            "type": "Mana",
            "produced": {
                "type": _PRODUCED[read.form],
                "count": {"type": "Fixed", "value": read.amount},
            },
        }
        recipient = _RECIPIENTS[read.who]
        if recipient is not None:
            mana["target"] = {"role": "Recipient", "recipient": recipient}
        out.append((body, mana))
    return out


#: The residues a pump is parked as: the binding of its X, and the "those
#: creatures get" rider after a mass untap. Any other residue holds a clause
#: this row has no business reading (a whole parked trigger among them).
_WHOLE_PUMP_RESIDUE = "plural_rider_after_mass_tap_population"


def _parked_pump(
    body: dict, description: str, trig: dict | None, earlier: _Earlier
) -> tuple[dict, bool] | None:
    """The typed pump for a body whose effect is a residue the clause grammar
    reads as a pump until end of turn and nothing more: a
    ``where_x_binding`` cut from a pump's sentence, or a parked clause that is
    the pump itself ("Those creatures get +1/+1 until end of turn" — Gideon,
    Martial Paragon, after "Untap all creatures you control"); with whether
    it targets "up to one" creature (the body's ``multi_target``, as
    :func:`_sub_body` writes it). Else ``None``."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented":
        return None
    text = str(effect.get("description") or "")
    if effect.get("name") == "where_x_binding":
        # its own text where it holds the instruction (The Kami War's "~ gets
        # +X/+0 until end of turn, where X is …"), else its sentence
        text = binding_sentence(text, description) or text
    elif effect.get("name") != _WHOLE_PUMP_RESIDUE:
        return None
    pump = parked_pump(text)
    # A pump with no duration is a static ability's line ("Enchanted creature
    # gets -X/-X, where X is …" — Death's Approach), which phase types as a
    # static's modifications, never as this one-shot effect.
    if pump is None or not pump.until_end_of_turn:
        return None
    target = _pump_target(pump, trig, earlier)
    if target is None:
        return None
    # a targeted creature is one object, as phase types "Target creature
    # gets -X/+X until end of turn" (Belbe's Armor)
    one = target["type"] in _ONE_OBJECT or pump.subject.recipient == "target"
    return {
        "type": "Pump" if one else "PumpAll",
        "power": _pump_amount(pump.power),
        "toughness": _pump_amount(pump.toughness),
        "target": target,
    }, pump.subject.up_to


#: The residue a pump is parked in as a clause's second instruction ("draw X
#: cards and the chosen creatures get +X/+X …" — Spry and Mighty).
_SECOND_VERB_RESIDUE = "unparsed_verb_arguments"
#: The residue a static pump line is parked as beside the ability it grants
#: ("Equipped creature gets +2/+1 and has \"…\"" — Heartseeker).
_STATIC_LINE_RESIDUE = "granter_reference_unreached"


def _typed_zones(filt: object) -> tuple[bool, list[str]]:
    """Whether ``filt`` is a ``Typed`` filter, and the zones its ``InZone``
    properties name."""
    if not isinstance(filt, dict) or filt.get("type") != "Typed":
        return False, []
    return True, [
        p.get("zone")
        for p in filt.get("properties") or ()
        if isinstance(p, dict) and p.get("type") == "InZone"
    ]


def _creature_face(rec: dict) -> bool:
    return "Creature" in ((rec.get("card_type") or {}).get("core_types") or ())


def _on_the_battlefield_self(rec: dict, trig: dict | None) -> bool:
    """The card itself, a creature, in a trigger that works on the
    battlefield (``perpetual_rules.card_by_zones``)."""
    return (
        _creature_face(rec)
        and trig is not None
        and card_by_zones(trig.get("trigger_zones") or ()) == "self"
    )


def _trigger_object(trig: dict | None) -> str:
    if trig is None:
        return "unknown"
    return trigger_object(
        trig.get("mode") if isinstance(trig.get("mode"), str) else None,
        trig.get("destination"),
        watches_self=(trig.get("valid_card") or {}).get("type") == "SelfRef",
    )


def _perpetual_target(
    who: PumpSubject, pump: SplitPump, rec: dict, trig: dict | None, earlier: _Earlier
) -> dict | None:
    """The ``ApplyPerpetual`` target phase writes for ``who``, when ``who`` is a
    creature on the battlefield; else ``None``. "~" is ``Any`` (Wary Zone
    Guard's "~ perpetually gets"); an "it" names the card the instruction
    before it names (``clause_grammar.lead_object``): "~" left on or returned
    to the battlefield is ``SelfRef`` (Hex, Kellan's Companion's "it
    perpetually gets"), "it" returned there ``ParentTarget`` (Vladimir and
    Godfrey), and a card the lead takes away is no pump; "that creature" is
    the earlier effect's target (``ParentTarget``) or the trigger's object
    (``TriggeringSource`` — Lulu, Forgetful Hollyphant's "it perpetually
    gains"); "those creatures" the population an earlier mass effect acted on
    (``TrackedSet`` — Circadian Struggle's "those cards"); a target a ``Typed``
    filter (Davriel's Withering). A group ("creatures you control") has none:
    phase's perpetual change over a population reaches only cards outside the
    battlefield. Where each lands is ``_card_ir.perpetual_rules``'s answer."""
    last = earlier.last or {}
    if who.recipient == "self":
        return {"type": "Any"} if _on_the_battlefield_self(rec, trig) else None
    if who.recipient == "it":
        # the object the instruction before it names, where it leaves it
        lead = lead_object(pump.lead) if pump.lead else None
        if lead is None or lead.place == "away" or not _creature_face(rec):
            return None
        if lead.place == "unmoved" and not _on_the_battlefield_self(rec, trig):
            return None
        return {"type": "SelfRef" if lead.who == "self" else "ParentTarget"}
    typed, zones = _typed_zones(last.get("target"))
    if who.recipient == "that":
        if earlier.object:
            found = earlier_object(
                last.get("type"),
                destination=last.get("destination"),
                choice_zone=last.get("zone"),
                target_typed=typed,
                target_zones=zones,
            )
            return {"type": "ParentTarget"} if found == "battlefield" else None
        found = _trigger_object(trig)
        return {"type": "TriggeringSource"} if found == "battlefield" else None
    if who.recipient == "those":
        found = tracked_population(
            last.get("type"), target_typed=typed, target_zones=zones
        )
        return {"type": "TrackedSet", "id": 0} if found == "battlefield" else None
    if who.recipient == "target":
        return _target_filter(who)
    return None


def _target_filter(who: PumpSubject) -> dict:
    """The ``Typed`` filter phase writes for a targeted creature: "target
    creature", "target creature an opponent controls" (Davriel's Withering), "up
    to one target Soldier" (the subtype alone)."""
    return {
        "type": "Typed",
        "type_filters": [
            {"Subtype": who.subtype} if who.subtype is not None else "Creature"
        ],
        "controller": "You" if who.yours else "Opponent" if who.opponents else None,
        "properties": [],
    }


def _sub_body(effect: dict, duration: str | None, *, up_to: bool) -> dict:
    """An ability body as phase chains one after another effect, targeting "up
    to one" object when ``up_to`` (Freyalise, Skyshroud Partisan's "Untap up to
    one target Elf")."""
    body = {
        "kind": "Spell",
        "effect": effect,
        "cost": None,
        "sub_ability": None,
        "duration": duration,
        "description": None,
        "target_prompt": None,
        "condition": None,
        "optional_targeting": False,
        "optional": False,
        "forward_result": False,
        "sub_link": "SequentialSibling",
    }
    if up_to:
        body["multi_target"] = {"min": 0, "max": {"type": "Fixed", "value": 1}}
    return body


class _PumpSplit(NamedTuple):
    """The typed pumps a parked clause holds (one per subject, each with
    whether it targets "up to one" object), whether the residue stays beside
    them (it holds more than the pumps: another instruction, a quoted ability,
    a subject naming cards), whether they go before it (their ``ParentTarget``
    names the effect before the residue), and their duration."""

    effects: list[tuple[dict, bool]]
    keep: bool
    before: bool
    duration: str | None


def _fixed(written: str) -> dict | None:
    return (
        None if written[1:].upper() == "X" else {"type": "Fixed", "value": int(written)}
    )


def _perpetual_split(
    body: dict, rec: dict, trig: dict | None, earlier: _Earlier
) -> _PumpSplit | None:
    """The typed ``ApplyPerpetual`` changes of a parked perpetual pump, each on
    a creature on the battlefield (:func:`_perpetual_target`); ``None`` when it
    names none, or an amount phase's perpetual change can't hold here (an X)."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") not in (
        PERPETUAL_RESIDUES
    ):
        return None
    pump = split_pump(str(effect.get("description") or ""))
    if pump is None or not pump.perpetual:
        return None
    power, toughness = _fixed(pump.power), _fixed(pump.toughness)
    if power is None or toughness is None:
        return None
    targets = [
        (_perpetual_target(who, pump, rec, trig, earlier), who.up_to)
        if who is not None
        else (None, False)
        for who in pump.subjects
    ]
    typed = [(t, up_to) for t, up_to in targets if t is not None]
    if not typed:
        return None
    keywords = [PHASE_KEYWORDS.get(k) for k in pump.keywords]
    modification: dict = {
        "kind": "ModifyPowerToughness",
        "power": power,
        "toughness": toughness,
    }
    if keywords and all(keywords):
        modification["keywords"] = keywords
    keep = bool(
        pump.lead or pump.rider or len(typed) < len(targets) or None in keywords
    )
    return _PumpSplit(
        effects=[
            (
                {
                    "type": "ApplyPerpetual",
                    "target": t,
                    "modification": copy.deepcopy(modification),
                },
                up_to,
            )
            for t, up_to in typed
        ],
        keep=keep,
        before=keep
        and not pump.lead
        and any(t["type"] == "ParentTarget" for t, _up_to in typed),
        duration=None,
    )


def _second_verb_split(
    body: dict, trig: dict | None, earlier: _Earlier
) -> _PumpSplit | None:
    """The typed pump until end of turn a clause states as its second
    instruction ("draw X cards and the chosen creatures get +X/+X and gain
    trample" — Spry and Mighty), beside the residue, which keeps the first
    instruction and any grant. "The chosen creatures" are the earlier effect's
    targets (``ParentTarget``)."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") != (
        _SECOND_VERB_RESIDUE
    ):
        return None
    pump = split_pump(str(effect.get("description") or ""))
    duration = (
        "UntilEndOfTurn"
        if (pump is not None and pump.until_end_of_turn)
        else body.get("duration")
    )
    if (
        pump is None
        or pump.perpetual
        or not pump.lead
        or len(pump.subjects) != 1
        or duration != "UntilEndOfTurn"
    ):
        return None
    (who,) = pump.subjects
    if who is None:
        return None
    if who.recipient == "chosen":
        target = {"type": "ParentTarget"} if earlier.object else None
    else:
        target = _pump_target(
            ParkedPump(who, pump.power, pump.toughness, until_end_of_turn=True),
            trig,
            earlier,
        )
    if target is None:
        return None
    one = target["type"] in _ONE_OBJECT or target["type"] == "ParentTarget"
    return _PumpSplit(
        effects=[
            (
                {
                    "type": "Pump" if one else "PumpAll",
                    "power": _pump_amount(pump.power),
                    "toughness": _pump_amount(pump.toughness),
                    "target": target,
                },
                False,
            )
        ],
        keep=True,
        before=False,
        duration="UntilEndOfTurn",
    )


def _owned_filter(cards: CardGroup) -> dict:
    """The ``Typed`` filter phase writes for your permanents of the cards a
    perpetual change names "you own" in every zone: the card types and subtype
    ("artifact creature cards" — Network Marauder; "Spacecraft cards"), the
    mana value bound (``Cmc`` — Naktamun Shines Again's "with mana value 2 or
    less") and the name (``Named`` — Unbreakable Remnant), owned by you
    (``Owned``, CR 108.3)."""
    types: list[object] = list(cards.card_types)
    if cards.subtype is not None:
        types.append({"Subtype": cards.subtype})
    properties: list[dict] = [{"type": "Owned", "controller": "You"}]
    if cards.mana_value_max is not None:
        properties.append(
            {
                "type": "Cmc",
                "comparator": "LE",
                "value": {"type": "Fixed", "value": cards.mana_value_max},
            }
        )
    if cards.named is not None:
        properties.append({"type": "Named", "name": cards.named})
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": None,
        "properties": properties,
    }


def _team_targets(subject: PerpetualSubject) -> dict | None:
    """The population on the battlefield a perpetual change's subject names,
    as phase's filter: a group of your creatures (:func:`_group_filter`), or
    your permanents of the cards you own (:func:`_owned_filter`)."""
    if (
        isinstance(subject, PumpSubject)
        and subject.recipient == "group"
        and subject.yours
    ):
        return _group_filter(subject)
    if isinstance(subject, CardGroup) and subject.owned and subject.filter_read:
        return _owned_filter(subject)
    return None


def _perpetual_team_split(body: dict, description: str) -> _PumpSplit | None:
    """The team pump with no end date (a ``PumpAll`` lasting ``Permanent``) for
    each population on the battlefield a parked perpetual change names: a group
    of your creatures ("creatures you control perpetually get +1/+1" — Legion of
    Clay), and your permanents of the cards it names "you own" in every zone
    ("All creature cards you own with mana value 2 or less …" — Naktamun Shines
    Again). The residue stays beside it for the cards outside the battlefield
    ("… and creature cards in your hand, library, and graveyard" — Arming Gala;
    every card you own). Phase writes no perpetual change over a population on
    the battlefield (its engine enumerates one only in another zone). ``None``
    for a clause naming no such population, another object on the battlefield
    (the perpetual row's), or an amount that isn't fixed."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") != (
        "perpetual_modify_pt"
    ):
        return None
    change = parked_perpetual_change(str(effect.get("description") or ""), description)
    if change is None:
        return None
    teams = [t for s in change.subjects if (t := _team_targets(s)) is not None]
    if not teams or any(
        isinstance(s, PumpSubject) and s.recipient != "group" for s in change.subjects
    ):
        return None
    power, toughness = _fixed(change.power), _fixed(change.toughness)
    if power is None or toughness is None:
        return None
    return _PumpSplit(
        effects=[
            (
                {
                    "type": "PumpAll",
                    "power": copy.deepcopy(power),
                    "toughness": copy.deepcopy(toughness),
                    "target": target,
                },
                False,
            )
            for target in teams
        ],
        keep=len(teams) < len(change.subjects)
        or any(isinstance(s, CardGroup) for s in change.subjects),
        before=False,
        duration="Permanent",
    )


def _verb_list_split(body: dict, description: str) -> _PumpSplit | None:
    """The typed pump until end of turn among a verb list phase parked without
    its subject ("Until end of turn, target creature becomes black, gets
    +1/-1, and gains \"{B}: Regenerate ~.\"" — Defiling Tears, whose residue is
    "become black, gets +1/-1, and gains …"): a ``Pump`` on the target the
    description names (``clause_grammar.verb_list_pump``), as phase types "Target
    creature gets +2/-2 until end of turn" (Lash of Malice), ahead of the
    residue, which keeps the colour change and the granted ability."""
    effect = body.get("effect") or {}
    if (
        effect.get("type") != "Unimplemented"
        or effect.get("name") != _SECOND_VERB_RESIDUE
        or body.get("duration") != "UntilEndOfTurn"
    ):
        return None
    pump = verb_list_pump(str(effect.get("description") or ""), description)
    if pump is None or pump.subject.recipient != "target":
        return None
    who = pump.subject
    target = _target_filter(who)
    return _PumpSplit(
        effects=[
            (
                {
                    "type": "Pump",
                    "power": _pump_amount(pump.power),
                    "toughness": _pump_amount(pump.toughness),
                    "target": target,
                },
                who.up_to,
            )
        ],
        keep=True,
        before=True,
        duration="UntilEndOfTurn",
    )


_GROUP_UNCOUNTERABLE = re.compile(
    r"^Spells\b(?P<qualifier>.*?)(?: cost\b| can't be countered)"
)
_GROUP_MV = re.compile(r"\bwith mana value (\d+) or greater\b")


def _group_uncounterable_lines(rec: dict) -> list[tuple[dict, dict]]:
    """``(static, its group)``: a ``CantBeCountered`` static phase types as the
    card's own (``SelfRef``) for a line about OTHER spells ("Spells you cast with
    mana value 5 or greater cost {1} less to cast and can't be countered": Thryx,
    the Sudden Storm; "Spells with flash you cast ...": Cunning Nightbonder; "Spells
    and abilities can't be countered": Spider-Punk). Only "This spell can't be
    countered" is the card's own line (CR 113.6g); a permanent's other lines
    function only on the battlefield (113.6). The group is the filter phase itself
    writes for a group's line (Destiny Spinner's, Lier's). No structure tells the
    two apart (both are a ``SelfRef`` static of the same mode), so the line's
    subject does."""
    out: list[tuple[dict, dict]] = []
    for static in rec.get("static_abilities") or ():
        if (
            static.get("mode") != "CantBeCountered"
            or (static.get("affected") or {}).get("type") != "SelfRef"
        ):
            continue
        read = _GROUP_UNCOUNTERABLE.match(str(static.get("description") or ""))
        if read is None:
            continue
        who = read["qualifier"]
        props: list[dict] = []
        if " with flash" in who:
            props.append({"type": "WithKeyword", "value": "Flash"})
        if mv := _GROUP_MV.search(who):
            props.append(
                {
                    "comparator": "GE",
                    "type": "Cmc",
                    "value": {"type": "Fixed", "value": int(mv[1])},
                }
            )
        out.append(
            (
                static,
                {
                    "controller": "You"
                    if re.search(r" you (?:cast|control)\b", who)
                    else None,
                    "properties": props,
                    "type": "Typed",
                    "type_filters": ["Card"],
                },
            )
        )
    return out


def _static_pump_line(body: dict) -> dict | None:
    """The ``Continuous`` static phase types for "Equipped creature gets +2/+1"
    (Bonesplitter's), for an ability phase parked whole as a static line that
    also grants a quoted ability ("Equipped creature gets +2/+1 and has
    \"{T}, Unattach ~: Destroy target creature.\"" — Heartseeker). The residue
    stays for the quote; ``None`` for any other line."""
    effect = body.get("effect") or {}
    if effect.get("type") != "Unimplemented" or effect.get("name") != (
        _STATIC_LINE_RESIDUE
    ):
        return None
    line = str(effect.get("description") or "")
    pump = split_pump(line)
    if (
        pump is None
        or pump.perpetual
        or pump.lead
        or pump.until_end_of_turn
        or body.get("duration")
        or len(pump.subjects) != 1
        or pump.subjects[0] is None
        or pump.subjects[0].recipient != "attached"
    ):
        return None
    power, toughness = _fixed(pump.power), _fixed(pump.toughness)
    if power is None or toughness is None:
        return None
    affected = {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": None,
        "properties": [{"type": pump.subjects[0].attachment}],
    }
    mods = [
        {"type": "AddPower", "value": power["value"]},
        {"type": "AddToughness", "value": toughness["value"]},
    ]
    return static_def(affected, mods, line)


#: The pump keywords phase expands into a trigger, in its spelling, with the
#: trigger each one defines: its mode(s), the object it watches, and where the
#: pump lands. Exalted: "Whenever a creature you control attacks alone, that
#: creature gets +1/+1 until end of turn" (CR 702.83a); battle cry: "Whenever
#: this creature attacks, each other attacking creature gets +1/+0 until end of
#: turn" (702.91a); bushido N: "Whenever this creature blocks or becomes
#: blocked, it gets +N/+N until end of turn" (702.45a).
_KEYWORD_PUMPS: dict[str, tuple[frozenset[str], str, str, str]] = {
    "Exalted": (frozenset({"Attacks"}), "Typed", "Pump", "TriggeringSource"),
    "Battlecry": (frozenset({"Attacks"}), "SelfRef", "PumpAll", "Typed"),
    "Bushido": (frozenset({"Blocks", "BecomesBlocked"}), "SelfRef", "Pump", "SelfRef"),
}


def _raw_keyword(kw: object) -> str:
    """A raw keyword's name: a bare spelling, or a parameterized one's key
    (``{"Bushido": 1}``)."""
    if isinstance(kw, dict) and len(kw) == 1:
        kw = next(iter(kw))
    return kw if isinstance(kw, str) else ""


def _keyword_pump_bodies(rec: dict) -> list[dict]:
    """The trigger bodies phase built from a pump keyword the face has
    (:data:`_KEYWORD_PUMPS`) and left with no ``duration``: the keyword's
    trigger shape, its pump alone, nothing timed."""
    shapes = [
        _KEYWORD_PUMPS[name]
        for name in {_raw_keyword(k) for k in rec.get("keywords") or ()}
        if name in _KEYWORD_PUMPS
    ]
    out: list[dict] = []
    for trig in rec.get("triggers") or ():
        body = trig.get("execute") if isinstance(trig, dict) else None
        if not isinstance(body, dict) or body.get("duration") is not None:
            continue
        effect = body.get("effect") or {}
        watched = (trig.get("valid_card") or {}).get("type")
        target = (effect.get("target") or {}).get("type")
        if body.get("sub_ability") is None and any(
            trig.get("mode") in modes
            and watched == watch
            and effect.get("type") == verb
            and target == lands
            for modes, watch, verb, lands in shapes
        ):
            out.append(body)
    return out


#: The effects whose "it" a trigger's anaphora rows retarget: the ones that
#: raise or grant something to a creature.
_ANAPHOR_EFFECTS = frozenset({"Pump", "PutCounter", "GenericEffect"})


def _paid_then_it_bodies(rec: dict) -> list[dict]:
    """The "you may pay X. If you do, it …" bodies of a trigger that watches only
    the card (``valid_card`` ``SelfRef``): every body before it a ``PayCost``,
    so its ``ParentTarget`` names no earlier object — the "it" is the card
    (Riparian Tiger, the Thriving cycle, Voltaic Brawler; 16 cards at v0.131.0,
    every one "it" the card)."""
    out: list[dict] = []
    for trig in rec.get("triggers") or ():
        if not isinstance(trig, dict) or (trig.get("valid_card") or {}).get("type") != (
            "SelfRef"
        ):
            continue
        chain = list(_chain(trig.get("execute")))
        for i, body in enumerate(chain):
            effect = body.get("effect") or {}
            if (
                i
                and effect.get("type") in _ANAPHOR_EFFECTS
                and (effect.get("target") or {}).get("type") == "ParentTarget"
                and all(
                    (b.get("effect") or {}).get("type") == "PayCost" for b in chain[:i]
                )
            ):
                out.append(effect)
    return out


def _targets_the_card(filt: object) -> bool:
    """A cast trigger's ``valid_card`` that is "a spell that targets ~"."""
    return isinstance(filt, dict) and any(
        isinstance(p, dict)
        and p.get("type") == "Targets"
        and (p.get("filter") or {}).get("type") == "SelfRef"
        for p in filt.get("properties") or ()
    )


def _heroic_it_effects(rec: dict) -> list[dict]:
    """The effects of "Whenever you cast a spell that targets ~, put a +1/+1
    counter on it" (Fabled Hero, Lagonna-Band Trailblazer, Bloodcrazed Hoplite,
    Sage of Hours: the 4 at v0.131.0) that phase writes on ``TriggeringSource``,
    the spell: a counter goes on a permanent, and the spell targets the card."""
    out: list[dict] = []
    for trig in rec.get("triggers") or ():
        if not isinstance(trig, dict) or trig.get("mode") != "SpellCast":
            continue
        if not _targets_the_card(trig.get("valid_card")):
            continue
        for body in _chain(trig.get("execute")):
            effect = body.get("effect") or {}
            if (
                effect.get("type") in _ANAPHOR_EFFECTS
                and (effect.get("target") or {}).get("type") == "TriggeringSource"
            ):
                out.append(effect)
    return out


#: The moves that take an object off the battlefield, after which a +1/+1
#: counter on "it" can't be that object's.
_MOVES_AWAY = frozenset({"Hand", "Exile"})


def _moved_away_its(rec: dict) -> list[dict]:
    """A +1/+1 counter on ``ParentTarget`` right after an effect that moved its
    object to a hand or to exile: "return another creature you control to its
    owner's hand, then put … +1/+1 counters … on this creature" (First
    Responder), "exile an instant or sorcery card from your graveyard. Put … +1/+1
    counters on this creature" (Torrent Sculptor). A counter on a card in a hand
    or in exile makes nothing bigger, and the text names the card; phase binds
    the "it" to the moved object. The 2 at v0.131.0 (the other 9 counters put on
    an exiled card are time, hit or discovery counters, and stay)."""
    out: list[dict] = []
    for body in _ability_bodies(rec):
        effect = body.get("effect") or {}
        moved = effect.get("type") == "Bounce" or (
            effect.get("type") == "ChangeZone"
            and effect.get("destination") in _MOVES_AWAY
        )
        sub = body.get("sub_ability")
        counter = (sub.get("effect") or {}) if isinstance(sub, dict) else {}
        if (
            moved
            and counter.get("type") == "PutCounter"
            and counter.get("counter_type") == "P1P1"
            and (counter.get("target") or {}).get("type") == "ParentTarget"
        ):
            out.append(counter)
    return out


#: The boon a "you get a boon with 'When you cast your next creature spell, it
#: perpetually gets +N/+M'" grants: phase's own ``CreateBoon`` shape (Jaheira,
#: Stirring Harper's, keywords dropped), the ``ApplyPerpetual`` filled per card.
_BOON_TEXT = 'boon with "when you cast your next creature spell, it perpetually gets'


def _creature_spell_boon(pump: dict) -> dict:
    """Phase's ``CreateBoon`` for a next-creature-spell perpetual pump of
    ``pump``'s size."""
    return {
        "type": "CreateBoon",
        "recipient": {"type": "Controller"},
        "trigger": {
            "mode": "SpellCast",
            "execute": {
                "kind": "Spell",
                "effect": {
                    "type": "ApplyPerpetual",
                    "target": {"type": "ParentTarget"},
                    "modification": {
                        "kind": "ModifyPowerToughness",
                        "power": copy.deepcopy(pump.get("power")),
                        "toughness": copy.deepcopy(pump.get("toughness")),
                    },
                },
                "cost": None,
                "sub_ability": None,
                "duration": None,
                "description": None,
                "target_prompt": None,
                "condition": None,
                "optional_targeting": False,
                "optional": False,
                "forward_result": False,
            },
            "valid_card": {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": None,
                "properties": [],
            },
            "origin": None,
            "destination": None,
            "trigger_zones": ["Battlefield"],
            "phase": None,
            "optional": False,
            "damage_kind": "Any",
            "secondary": False,
            "valid_target": {"type": "Controller"},
            "valid_source": None,
            "description": None,
            "constraint": None,
            "condition": None,
            "batched": False,
        },
    }


def _flattened_boons(rec: dict) -> list[dict]:
    """The bodies whose ``effect`` is a next-creature-spell boon phase flattened
    into a plain ``Pump``: one on the controller (Flaming Fist Duskguard), or on
    the "it" of a leaves-the-battlefield delayed trigger (Valiant Farewell). A
    pump on a player, or on a creature that just left the battlefield, changes
    nothing, so either structure is a flattened grant; the boon text tells them
    from Dark Salvation's player-targeted ``Pump`` (the one other ``Pump`` on a
    player at v0.131.0). Phase types every other boon as ``CreateBoon``."""
    out: list[dict] = []
    for body, description, _trig, _earlier in _described_bodies(rec):
        if _BOON_TEXT not in description.lower():
            continue
        effect = body.get("effect") or {}
        if (
            effect.get("type") == "Pump"
            and (effect.get("target") or {}).get("type") == "Controller"
        ):
            out.append(body)
        elif effect.get("type") == "CreateDelayedTrigger" and str(
            (effect.get("condition") or {}).get("type") or ""
        ).startswith("WhenLeavesPlay"):
            inner = effect.get("effect")
            if not isinstance(inner, dict):
                continue
            pump = inner.get("effect") or {}
            if (
                pump.get("type") == "Pump"
                and (pump.get("target") or {}).get("type") == "ParentTarget"
            ):
                out.append(inner)
    return out


_ENCHANTED_CREATURE = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": None,
    "properties": [{"type": "EnchantedBy"}],
}


def _noncreature_aura(rec: dict) -> bool:
    """Whether the face is an Aura that is no creature: a bestow card is a
    creature when not attached and is not one."""
    card_type = rec.get("card_type") or {}
    if not isinstance(card_type, dict):
        return False
    if "Aura" not in (card_type.get("subtypes") or ()) or "Creature" in (
        card_type.get("core_types") or ()
    ):
        return False
    return not any(_raw_keyword(k) == "Bestow" for k in rec.get("keywords") or ())


def _aura_self_pumps(rec: dict) -> list[dict]:
    """The pumps a noncreature Aura's trigger writes on ``SelfRef``: a
    noncreature permanent has no power or toughness (CR 208.3), so "it gets
    +3/+3" is the enchanted creature (Paroxysm, the one at v0.131.0). A bestow
    card is a creature when not attached and stays out."""
    if not _noncreature_aura(rec):
        return []
    return [
        effect
        for trig in rec.get("triggers") or ()
        if isinstance(trig, dict)
        for body in _ability_bodies(trig.get("execute"))
        if (effect := body.get("effect") or {}).get("type") == "Pump"
        and (effect.get("target") or {}).get("type") == "SelfRef"
    ]


#: The instructions that act on a permanent alone (CR 701.8a: "To destroy a
#: permanent, move it from the battlefield to its owner's graveyard"; 701.21a:
#: "A player can't sacrifice something that isn't a permanent").
_PERMANENT_ONLY_VERBS = frozenset({"Destroy", "Sacrifice"})


def _aura_revealed_removals(rec: dict) -> list[dict]:
    """Each body holding a destroy or sacrifice of ``ParentTarget`` a
    noncreature Aura's trigger writes right after a reveal, with no earlier
    body naming an object: the revealed card is in a library, no permanent
    (CR 110.1), so "that creature" is the enchanted one (Paroxysm, the one at
    v0.133.0)."""
    if not _noncreature_aura(rec):
        return []
    return [
        body
        for trig in rec.get("triggers") or ()
        if isinstance(trig, dict)
        for body, earlier in _with_earlier(_chain(trig.get("execute")))
        if not earlier.object
        and str((earlier.last or {}).get("type") or "").startswith("Reveal")
        and (effect := body.get("effect") or {}).get("type") in _PERMANENT_ONLY_VERBS
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    ]


def _revealed_card_check(condition: object) -> dict | None:
    """A ``TargetMatchesFilter`` of card types alone, written as phase's check
    of the revealed card ("If it's a land card, untap ~" — Harsh Deceiver's
    ``RevealedHasCardType``); ``condition`` itself for any other."""
    filt = condition.get("filter") if isinstance(condition, dict) else None
    if not (
        isinstance(condition, dict)
        and condition.get("type") == "TargetMatchesFilter"
        and isinstance(filt, dict)
        and filt.get("type") == "Typed"
        and not filt.get("properties")
        and filt.get("type_filters")
        and all(isinstance(t, str) for t in filt["type_filters"])
    ):
        return condition if isinstance(condition, dict) else None
    return {"type": "RevealedHasCardType", "card_types": list(filt["type_filters"])}


def _names_a_spell(filt: object) -> bool:
    """Whether a source filter can be a spell: a ``Typed`` arm typed ``Card``
    (phase's spell, Tephraderm's "Whenever a spell deals damage to ~"), the
    filter itself or an arm of its ``Or``."""
    if not isinstance(filt, dict):
        return False
    if filt.get("type") == "Or":
        return any(_names_a_spell(arm) for arm in filt.get("filters") or ())
    return filt.get("type") == "Typed" and "Card" in (filt.get("type_filters") or ())


def _spell_sources_damaged(rec: dict) -> list[dict]:
    """Each ``DealDamage`` of ``TriggeringSource`` in a damage trigger whose
    source can be a spell: a spell is dealt no damage (CR 120.1: only a
    battle, creature, planeswalker or player is), so the recipient is the
    source's controller ("Whenever a red creature or spell deals damage, ~
    deals that much damage to that creature's or spell's controller" —
    Justice, the one at v0.133.0)."""
    return [
        effect
        for trig in rec.get("triggers") or ()
        if isinstance(trig, dict)
        and trig.get("mode") == "DamageDone"
        and _names_a_spell(trig.get("valid_source"))
        for body in _chain(trig.get("execute"))
        if (effect := body.get("effect") or {}).get("type") == "DealDamage"
        and (effect.get("target") or {}).get("type") == "TriggeringSource"
    ]


def _attached_controllers_damaged(rec: dict) -> list[dict]:
    """Each ``DealDamage`` of ``ParentTarget`` in a trigger at a step of the
    turn of the controller of what the card is attached to (phase's
    ``valid_target`` ``ParentTargetController``): "that player" is the
    trigger's player, as phase writes for every other such trigger's damage
    ("At the beginning of the upkeep of enchanted land's controller, ~ deals 1
    damage to that player" — Cursed Land: ``TriggeringPlayer``), not the
    attached object its ``ParentTarget`` names for every other verb there
    ("you tap that creature" — Mind Whip, the one at v0.133.0)."""
    return [
        effect
        for trig in rec.get("triggers") or ()
        if isinstance(trig, dict)
        and trig.get("mode") == "Phase"
        and (trig.get("valid_target") or {}).get("type") == "ParentTargetController"
        for body in _chain(trig.get("execute"))
        if (effect := body.get("effect") or {}).get("type") == "DealDamage"
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    ]


def _typed_controllers(node: object) -> Iterator[str]:
    """The ``controller`` of each ``Typed`` filter in ``node``, its own
    ``sub_ability`` and ``else_ability`` left out."""
    if isinstance(node, dict):
        if node.get("type") == "Typed" and isinstance(node.get("controller"), str):
            yield node["controller"]
        for key, value in node.items():
            if key not in ("sub_ability", "else_ability"):
                yield from _typed_controllers(value)
    elif isinstance(node, list):
        for value in node:
            yield from _typed_controllers(value)


def _target_arms(effect: dict) -> list[dict]:
    """An effect's ``target`` as its ``Typed`` arms (one, or an ``Or``'s)."""
    target = _as_dict(effect.get("target"))
    arms = target.get("filters") if target.get("type") == "Or" else [target]
    return [arm for arm in arms or () if isinstance(arm, dict)]


def _target_players_boards_as_yours(rec: dict) -> list[dict]:
    """The ``Typed`` arms phase writes ``controller: You`` in an effect after
    one whose filter names the target player's permanents (``controller:
    TargetPlayer``), where the ability's text names permanents "that player
    controls" and none "you control" (the shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.names_that_players_not_yours`):
    "Creatures target player controls can't block this turn. ~ deals 1 damage
    to each white and/or blue creature that player controls." (Ember Gale; the
    one at v0.133.0)."""
    out: list[dict] = []
    for head, description in _described_heads(rec):
        if not names_that_players_not_yours(description):
            continue
        named = False
        for body in _chain(head):
            effect = _as_dict(body.get("effect"))
            if named:
                out.extend(
                    arm
                    for arm in _target_arms(effect)
                    if arm.get("type") == "Typed" and arm.get("controller") == "You"
                )
            named = named or "TargetPlayer" in _typed_controllers(effect)
    return out


def _paid_tap_controllers(rec: dict) -> dict[str, str]:
    """The controller of the creatures each of the card's own activated
    abilities taps as its cost (phase's ``TapCreatures``), by the filter's
    subtypes: "Tap an untapped Merfolk you control:" (Vodalian War Machine)."""
    out: dict[str, str] = {}
    for body in rec.get("abilities") or ():
        cost = _as_dict(_as_dict(body).get("cost"))
        filt = _as_dict(cost.get("filter"))
        if (
            cost.get("type") == "TapCreatures"
            and filt.get("type") == "Typed"
            and isinstance(filt.get("controller"), str)
        ):
            out[json.dumps(filt.get("type_filters"), sort_keys=True)] = filt[
                "controller"
            ]
    return out


def _paid_taps_destroyed(rec: dict) -> list[tuple[dict, str]]:
    """Each ``DestroyAll`` of a ``Typed`` filter with no controller in a
    trigger whose text destroys the permanents tapped to pay for the card's
    own abilities (the shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.tapped_to_pay_for_its_abilities`),
    with the controller of the cost of the card's own activated ability that
    taps permanents of the filter's types: "When ~ dies, destroy all Merfolk
    tapped this turn to pay for its abilities." with "Tap an untapped Merfolk
    you control:" (Vodalian War Machine; the one at v0.133.0). Phase drops the
    "tapped … to pay" and writes every Merfolk."""
    paid = _paid_tap_controllers(rec)
    out: list[tuple[dict, str]] = []
    for trig in rec.get("triggers") or ():
        if not isinstance(trig, dict) or not tapped_to_pay_for_its_abilities(
            str(trig.get("description") or "")
        ):
            continue
        for body in _chain(trig.get("execute")):
            effect = _as_dict(body.get("effect"))
            target = _as_dict(effect.get("target"))
            whose = paid.get(json.dumps(target.get("type_filters"), sort_keys=True))
            if (
                effect.get("type") == "DestroyAll"
                and target.get("type") == "Typed"
                and target.get("controller") is None
                and whose is not None
            ):
                out.append((target, whose))
    return out


def _rest_destroyed(rec: dict) -> list[tuple[dict, str]]:
    """Each ``Destroy`` of a ``TrackedSet`` in an ability whose description is
    a choice and "destroy the rest" (the shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.rest_destroyed`), with the
    chosen card type: phase writes the set of the chosen permanents, where the
    text destroys every other permanent of that type ("Each player chooses a
    creature they control. Destroy the rest." — Divine Reckoning; Last One
    Standing; the two at v0.133.0)."""
    return [
        (effect, kind)
        for head, description in _described_heads(rec)
        if (kind := rest_destroyed(description)) is not None
        for body in _chain(head)
        if (effect := body.get("effect") or {}).get("type") == "Destroy"
        and (effect.get("target") or {}).get("type") == "TrackedSet"
    ]


def _has_enchant(rec: dict) -> bool:
    """Whether the face carries phase's ``Enchant`` keyword."""
    return any(
        isinstance(kw, dict) and "Enchant" in kw for kw in rec.get("keywords") or ()
    )


def _untyped_enchanted_triggers(rec: dict) -> list[tuple[dict, str]]:
    """Each trigger of an Aura face phase gave no ``Enchant`` keyword that
    watches ``AttachedTo`` and opens on "When[ever] enchanted <type>" (the
    shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.enchanted_trigger_type`), with
    that type: phase dropped the enchant restriction ("Enchant nonbasic land"
    — Uncontrolled Infestation; "Enchant black creature" — Decomposition; the
    two at v0.133.0), which is all that types the permanent the Aura is on
    (CR 303.4a), so the trigger's own words name it."""
    card_type = rec.get("card_type") or {}
    if not isinstance(card_type, dict) or "Aura" not in (
        card_type.get("subtypes") or ()
    ):
        return []
    if _has_enchant(rec):
        return []
    return [
        (trig, kind)
        for trig in rec.get("triggers") or ()
        if isinstance(trig, dict)
        and (trig.get("valid_card") or {}).get("type") == "AttachedTo"
        and (kind := enchanted_trigger_type(str(trig.get("description") or "")))
        is not None
    ]


def _parked_basic_type_choices(rec: dict) -> list[tuple[dict, str]]:
    """Each parked "choose a land of each basic land type" (the shared clause
    grammar, :func:`~mtg_utils._card_ir.clause_grammar.basic_type_choice`)
    whose next instruction destroys the chosen set (phase's ``TrackedSet``),
    with the chosen card type: the choice is typed as phase types "Choose a
    Giant creature you control" (Crush Underfoot's ``TargetOnly``), chosen as
    it resolves, not targeted (CR 115.10a: ``target_choice_timing:
    Resolution``), so "destroy those lands" names lands (Sundering Titan's two
    triggers, the one card at v0.133.0)."""
    out: list[tuple[dict, str]] = []
    for body in _ability_bodies(rec):
        effect = body.get("effect") or {}
        nxt = (body.get("sub_ability") or {}).get("effect") or {}
        if not (
            effect.get("type") == "Unimplemented"
            and nxt.get("type") == "Destroy"
            and (nxt.get("target") or {}).get("type") == "TrackedSet"
        ):
            continue
        kind = basic_type_choice(str(effect.get("description") or ""))
        if kind is not None:
            out.append((body, kind))
    return out


def _fallback_players_damaged(rec: dict) -> list[dict]:
    """Each ``DealDamage`` of ``Any`` on a face whose ``TargetFallback`` parse
    warning (phase: "parse_target could not classify") names a player (the
    shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.names_a_player`): phase writes
    "any target" for the phrase it could not read, where the text deals the
    damage to a player ("~ deals 4 damage to the controller of the last red
    instant or sorcery spell that dealt damage to you this turn" —
    Suffocation, the one legal card at v0.133.0)."""
    if not any(
        isinstance(w, dict)
        and w.get("type") == "TargetFallback"
        and names_a_player(str(w.get("text") or ""))
        for w in rec.get("parse_warnings") or ()
    ):
        return []
    return [
        effect
        for body in _ability_bodies(rec)
        if (effect := body.get("effect") or {}).get("type") == "DealDamage"
        and (effect.get("target") or {}).get("type") == "Any"
    ]


def _chained(bodies: list[dict], tail: object) -> object:
    """``bodies`` chained one after another, then ``tail``; its head."""
    nexts = [*bodies[1:], tail]
    for i, body in enumerate(bodies):
        body["sub_ability"] = nexts[i]
    return bodies[0] if bodies else tail


def _place_split(target: dict, split: _PumpSplit) -> None:
    """Write ``split``'s pumps into the residue's body ``target`` (in place):
    chained after the residue, or the first pump in the residue's place and
    the rest after it, then the residue when it stays."""
    pumps = [_sub_body(e, split.duration, up_to=u) for e, u in split.effects]
    tail = target.get("sub_ability")
    if split.keep and not split.before:
        target["sub_ability"] = _chained(pumps, tail)
        return
    first, *rest = pumps
    if split.keep:
        rest.append(dict(target))  # the residue's body as it was
    target["effect"] = first["effect"]
    if split.duration is not None:
        target["duration"] = split.duration
    target["sub_ability"] = _chained(rest, tail)
    if "multi_target" in first:
        target["multi_target"] = first["multi_target"]


#: A power-sized amount read off "its" — the pronoun's own subject (``Anaphoric``).
_ITS_POWER = {"type": "Ref", "qty": {"type": "Power", "scope": {"type": "Anaphoric"}}}


def _power_damage_filter(read: PowerDamageTarget) -> dict:
    """The filter phase writes for the target a bite names: a ``Typed`` creature
    (or subtype) with its controller, one arm per combat state ("target
    attacking or blocking creature an opponent controls": an ``Or`` of an
    attacking and a blocking one — Catti-brie of Mithral Hall)."""

    def arm(states: tuple[str, ...]) -> dict:
        return {
            "type": "Typed",
            "type_filters": [
                {"Subtype": read.subtype} if read.subtype is not None else "Creature"
            ],
            "controller": read.controller,
            "properties": [{"type": s} for s in states],
        }

    if len(read.states) > 1:
        return {"type": "Or", "filters": [arm((s,)) for s in read.states]}
    return arm(read.states)


def _bite_recipients(rec: dict) -> list[tuple[dict, PowerDamageTarget]]:
    """Each body whose damage equal to "its" power phase wrote on
    ``ParentTarget`` — the creature of yours the earlier effect named, the dealer
    itself — where the description names a target creature as the recipient
    (:func:`~mtg_utils._card_ir.clause_grammar.power_damage_target`): Spirit
    Flare, Crush Underfoot, Thorin, Mountain-king (3 cards at v0.133.0). It is
    written as phase writes its own bites ("Then that creature deals damage
    equal to its power to target creature you don't control" — Sylvan Smite):
    the recipient's filter, and ``damage_source: Target``, the earlier effect's
    creature dealing the damage (without it the spell, or Thorin himself, would
    deal it). The structure alone over-matches: of the 8 legal faces with this
    ``DealDamage`` after an earlier effect, Garruk Relentless's "to him" and
    Alpha Brawl's "to that creature" are no target creature (the grammar's
    read), Delirium's ability has no description to read (its sub-ability's),
    and Beastie Beatdown's dealer heads its own ability."""
    out: list[tuple[dict, PowerDamageTarget]] = []
    for body, description, _trig, earlier in _described_bodies(rec):
        effect = body.get("effect")
        if not (
            isinstance(effect, dict)
            and effect.get("type") == "DealDamage"
            and (effect.get("target") or {}).get("type") == "ParentTarget"
            and effect.get("amount") == _ITS_POWER
            and not effect.get("damage_source")
            and earlier.last is not None
        ):
            continue
        dealer = earlier.last.get("target") or {}
        if dealer.get("type") != "Typed" or dealer.get("controller") != "You":
            continue
        read = power_damage_target(description)
        if read is not None:
            out.append((body, read))
    return out


#: The zones a card is in that is no permanent (CR 110.1, 400.1).
_CARD_ZONES = frozenset({"Graveyard", "Hand", "Library", "Exile"})


def _in_a_card_zone(filt: object) -> bool:
    """Whether a filter names a card in a zone other than the battlefield (an
    ``InZone`` property of :data:`_CARD_ZONES`)."""
    return isinstance(filt, dict) and any(
        isinstance(prop, dict)
        and prop.get("type") == "InZone"
        and prop.get("zone") in _CARD_ZONES
        for prop in filt.get("properties") or ()
    )


def _card_zone_recipients(rec: dict) -> list[tuple[dict, PowerDamageTarget]]:
    """Each ``DealDamage`` phase wrote on ``ParentTarget`` where the object
    the chain named before it is a card in a graveyard, hand, library or exile
    (no permanent, CR 110.1: damage is dealt to a battle, creature,
    planeswalker or player, CR 120.1) and the description names a target
    creature as the recipient (the shared clause grammar,
    :func:`~mtg_utils._card_ir.clause_grammar.power_damage_target`): "You may
    put target creature card from your graveyard on top of your library. If
    you do, ~ deals damage equal to that card's power to target creature"
    (Dead Reckoning, the one at v0.133.0): phase dropped the second target
    and wrote the damage on the moved card. It is written as phase writes "~
    deals 4 damage to target creature" (Flame Slash: a ``Typed`` creature)."""
    out: list[tuple[dict, PowerDamageTarget]] = []
    for body, description, _trig, earlier in _described_bodies(rec):
        effect = body.get("effect")
        if not (
            isinstance(effect, dict)
            and effect.get("type") == "DealDamage"
            and (effect.get("target") or {}).get("type") == "ParentTarget"
            and earlier.last is not None
            and _in_a_card_zone(earlier.last.get("target"))
        ):
            continue
        read = power_damage_target(description)
        if read is not None:
            out.append((effect, read))
    return out


def _least_or_most(chosen: ChosenCreature) -> list[dict]:
    """The ``PtComparison`` phase writes for "a creature with the least toughness
    among creatures your opponents control" (Olórin's Searing Light's "the
    greatest power among creatures that player controls")."""
    if chosen.extreme is None:
        return []
    function, stat = chosen.extreme
    return [
        {
            "type": "PtComparison",
            "stat": stat,
            "scope": "Current",
            "comparator": "EQ",
            "value": {
                "type": "Ref",
                "qty": {
                    "type": "PropertyAggregate",
                    "function": function,
                    "property": stat,
                    "source": {
                        "type": "Objects",
                        "filter": {
                            "type": "Typed",
                            "type_filters": ["Creature"],
                            "controller": chosen.controller,
                            "properties": [],
                        },
                    },
                },
            },
        }
    ]


def _parked_choices(rec: dict) -> list[tuple[dict, dict]]:
    """``(body, effect)`` for each parked "choose a creature …" an
    ``ApplyPerpetual`` of its ``ParentTarget`` follows (Penregon Besieged's
    "choose a creature with the least toughness among creatures your opponents
    control. It perpetually gets -1/-1"; 1 card at v0.133.0): the choice is
    typed as phase types "Choose a Giant creature you control" (Crush
    Underfoot's ``TargetOnly``), chosen as it resolves, not targeted (CR
    115.10a: ``target_choice_timing: Resolution``, phase's mark on Daily
    Regimen), so the change lands on the chosen creature."""
    out: list[tuple[dict, dict]] = []
    for body in _ability_bodies(rec):
        effect = body.get("effect") or {}
        nxt = (body.get("sub_ability") or {}).get("effect") or {}
        if not (
            effect.get("type") == "Unimplemented"
            and effect.get("name") == "unparsed_verb_arguments"
            and nxt.get("type") == "ApplyPerpetual"
            and (nxt.get("target") or {}).get("type") == "ParentTarget"
        ):
            continue
        chosen = chosen_creature(str(effect.get("description") or ""))
        if chosen is None:
            continue
        out.append(
            (
                body,
                {
                    "type": "TargetOnly",
                    "target": {
                        "type": "Typed",
                        "type_filters": ["Creature"],
                        "controller": chosen.controller,
                        "properties": _least_or_most(chosen),
                    },
                },
            )
        )
    return out


def _untargeted_choices(rec: dict) -> list[dict]:
    """The bodies phase types as a ``TargetOnly`` for a choice that names no
    target. Two shapes: a heading "choose a …" whose clause names no target
    (:func:`~mtg_utils._card_ir.clause_grammar.opens_with_choice`: "Choose a
    Giant creature you control. It deals damage equal to its power to target
    creature" — Crush Underfoot; its ruling: "You choose that Giant as Crush
    Underfoot resolves"; Guard Dogs), and every ``TargetOnly`` of an ability
    whose text states a choice and names no target anywhere
    (:func:`~mtg_utils._card_ir.clause_grammar.chooses_without_target`: "Choose
    five permanents you control" — Clarion Ultimatum; "Choose up to X …" —
    Temporal Firestorm; "Proliferate, then choose any number of permanents you
    control" — Ripples of Potential; "each defending player chooses …" —
    Camouflage; 32 faces, 33 bodies, at v0.133.0). An object a spell or ability
    affects is a target only when the word "target" names it (CR 115.10a), so
    the choice is
    marked as made on resolution (``target_choice_timing: Resolution``, phase's
    mark on Daily Regimen), read by ``crosswalk.effect_chosen_on_resolution``."""
    out: list[dict] = []
    heads = [
        *((a, a.get("description")) for a in rec.get("abilities") or ()),
        *((t.get("execute"), t.get("description")) for t in rec.get("triggers") or ()),
    ]
    for head, description in heads:
        text = str(description or "")
        whole = chooses_without_target(text)
        for at, body in enumerate(_chain(head)):
            if (
                (body.get("effect") or {}).get("type") == "TargetOnly"
                and not body.get("target_choice_timing")
                and (whole or (at == 0 and opens_with_choice(text)))
            ):
                out.append(body)
    return out


def _described_heads(rec: dict) -> Iterator[tuple[object, str]]:
    """``(head body, its text)`` for each ability and trigger; a modal spell's
    mode, which phase writes as one ability with no description of its own,
    takes the card's mode description in the same position (Sunder the
    Gateway's "Incubate 2, then transform an Incubator token you control")."""
    abilities = list(rec.get("abilities") or ())
    modes = (rec.get("modal") or {}).get("mode_descriptions") or ()
    by_mode = len(modes) == len(abilities)
    for i, a in enumerate(abilities):
        text = a.get("description") if isinstance(a, dict) else None
        if not text and by_mode:
            text = modes[i]
        yield a, str(text or "")
    for t in rec.get("triggers") or ():
        yield t.get("execute"), str(t.get("description") or "")


def _untargeted_objects(rec: dict) -> list[dict]:
    """The bodies whose single object phase types as a target where the text
    names it without "target" (:func:`~mtg_utils._card_ir.
    clause_grammar.untargeted_object_effects`): "Create a token that's a copy
    of a permanent you control" (Awaken the Maelstrom), "transform an Incubator
    token you control" (Sunder the Gateway), "You may turn a creature you
    control face up" (Bustle), and another player's "may choose a creature they
    control" (Flaming Gambit, Crashing Boars: the creature is that player's,
    though phase writes its filter ``controller: You`` too). Phase types the
    same object chosen as the effect resolves with ``target_choice_timing:
    Resolution`` (Followed Footsteps' copy of the enchanted creature, Agitator
    Ant's counters), so that mark is written: an object a spell or ability
    affects is a target only when "target" names it (CR 115.10a). Keyed on
    structure (one such effect of that tag in the ability, its target ``Typed``
    with ``controller: You``, no timing yet) and read through the clause
    grammar; the census at v0.133.0 is in the canary's docstring."""
    out: list[dict] = []
    for head, description in _described_heads(rec):
        tags = untargeted_object_effects(description)
        if not tags:
            continue
        # the ability's own instructions and its modes', never a cost's
        chain = [b for b, _earlier in _chains_with_modes(head)]
        for tag in tags:
            hits = [
                b
                for b in chain
                if (b.get("effect") or {}).get("type") == tag
                and ((b["effect"].get("target") or {}).get("type") == "Typed")
            ]
            if len(hits) != 1:
                continue
            (body,) = hits
            if body["effect"]["target"].get("controller") == "You" and not body.get(
                "target_choice_timing"
            ):
                out.append(body)
    return out


#: Phase's count for one target per opponent ("for each opponent, tap up to one
#: target creature that player controls" — Juvenile Mist Dragon).
_UP_TO_ONE_PER_OPPONENT = {
    "min": 0,
    "max": {
        "type": "Ref",
        "qty": {"type": "PlayerCount", "filter": {"type": "Opponent"}},
    },
}


def _as_dict(value: object) -> dict:
    """``value`` where it is a mapping of the raw records, else an empty one
    (phase writes some fields a bare string: an ``actor`` of ``"Controller"``)."""
    return value if isinstance(value, dict) else {}


def _each_opponents_choice_as_yours(rec: dict) -> list[dict]:
    """The ``TargetOnly`` filters (each ``Typed`` arm) of an ability body
    repeated for each opponent (``repeat_for`` a ``PlayerCount`` of
    ``Opponent``) that phase writes ``controller: You``, where the next
    clause is done by the chosen object's controller (an ``actor`` of
    ``ParentTargetController``): "For each opponent, choose up to one target
    artifact or enchantment that player controls. For each permanent chosen
    this way, its controller may exile it." (Disorienting Choice; the only
    such body at v0.133.0)."""
    out: list[dict] = []
    for raw in rec.get("abilities") or ():
        body = _as_dict(raw)
        effect = _as_dict(body.get("effect"))
        count = _as_dict(_as_dict(body.get("repeat_for")).get("qty"))
        if (
            effect.get("type") != "TargetOnly"
            or count.get("type") != "PlayerCount"
            or _as_dict(count.get("filter")).get("type") != "Opponent"
        ):
            continue
        sub = _as_dict(_as_dict(body.get("sub_ability")).get("effect"))
        actor = _as_dict(_as_dict(sub.get("actor")).get("Player"))
        target = _as_dict(effect.get("target"))
        arms = target.get("filters") if target.get("type") == "Or" else [target]
        if (
            _as_dict(actor.get("player")).get("type") == "ParentTargetController"
            and isinstance(arms, list)
            and arms
            and all(
                isinstance(arm, dict)
                and arm.get("type") == "Typed"
                and arm.get("controller") == "You"
                for arm in arms
            )
        ):
            out.extend(arms)
    return out


def _parked_per_opponent_heads(rec: dict) -> list[dict]:
    """The heading bodies phase parks as an ``unrecognized_clause_head`` "For any
    number of opponents" (:func:`~mtg_utils._card_ir.clause_grammar.
    per_opponent_head`) ahead of a targeted effect it types ``controller: You``:
    "For any number of opponents, destroy target nonland permanent that player
    controls" (Windgrace's Judgment; the only such head at v0.133.0). Choosing
    any number of opponents and one target each is up to one target per
    opponent, which phase types as Juvenile Mist Dragon's "for each opponent,
    tap up to one target creature that player controls": the effect on a
    ``TargetPlayer`` filter with ``multi_target`` up to the opponent count."""
    out: list[dict] = []
    for body in rec.get("abilities") or ():
        effect = (body or {}).get("effect") or {}
        sub = (body or {}).get("sub_ability") or {}
        target = (sub.get("effect") or {}).get("target") or {}
        if (
            effect.get("type") == "Unimplemented"
            and effect.get("name") == "unrecognized_clause_head"
            and per_opponent_head(str(effect.get("description") or ""))
            and target.get("type") == "Typed"
            and target.get("controller") == "You"
        ):
            out.append(body)
    return out


def _is_behold(cost: object) -> bool:
    """A face's ``additional_cost`` that beholds (CR 701.4a), optional or not."""
    if not isinstance(cost, dict):
        return False
    if cost.get("type") == "Optional":
        cost = (cost.get("data") or {}).get("cost")
    return isinstance(cost, dict) and cost.get("type") == "Behold"


def _beheld_its(rec: dict) -> list[dict]:
    """The ``ApplyPerpetual`` effects phase wrote on ``ParentTarget`` under an
    "if a [quality] was beheld" condition (``AdditionalCostPaid``) on a face
    whose additional cost beholds: "Destroy target nonland permanent. If a
    Dragon creature was beheld, it perpetually gets +2/+2" (Territorial Strike;
    1 card at v0.133.0) puts the change on the destroyed permanent, where the
    "it" is the beheld Dragon — a card revealed from your hand or a permanent
    you control (CR 701.4a, 701.4b). Written on phase's ``CostPaidObject``, the
    object a cost named."""
    if not _is_behold(rec.get("additional_cost")):
        return []
    return [
        effect
        for body in _ability_bodies(rec)
        if (body.get("condition") or {}).get("type") == "AdditionalCostPaid"
        and (effect := body.get("effect") or {}).get("type") == "ApplyPerpetual"
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    ]


def _hand_or_battlefield_choices(rec: dict) -> list[dict]:
    """The ``ChooseFromZone`` effects that choose from a hand among an ``Or``
    holding a creature you control: "choose a creature card in your hand or a
    creature you control" (Scour the Scene; 1 card at v0.133.0). A card in a
    hand has no controller (CR 108.4), so the arm is the battlefield's; it is
    written as phase's multi-zone choice (``additional_zones`` — Mapping the
    Maze's hand or graveyard)."""
    out: list[dict] = []
    for body in _ability_bodies(rec):
        effect = body.get("effect") or {}
        filt = effect.get("filter") or {}
        if (
            effect.get("type") == "ChooseFromZone"
            and effect.get("zone") == "Hand"
            and not effect.get("additional_zones")
            and filt.get("type") == "Or"
            and any(
                isinstance(arm, dict) and arm.get("controller") == "You"
                for arm in filt.get("filters") or ()
            )
        ):
            out.append(effect)
    return out


def _parked_draw_triggers(rec: dict) -> list[tuple[dict, str]]:
    """``(trigger, subtype)`` for each draw trigger phase leaves an ``Unknown``
    mode that the clause grammar reads as watching you draw a card of one
    subtype (:func:`~mtg_utils._card_ir.clause_grammar.drawn_card_subtype`):
    "Whenever you draw a Dragon card, it perpetually gets +1/+1" (Darigaaz's
    Whelp; 1 card at v0.133.0). Written as phase's ``Drawn`` mode on you
    (Aether Syphon's "Whenever you draw a card") with the drawn card's subtype
    on ``valid_card``."""
    out: list[tuple[dict, str]] = []
    for trig in rec.get("triggers") or ():
        mode = trig.get("mode") if isinstance(trig, dict) else None
        if isinstance(mode, dict) and isinstance(mode.get("Unknown"), str):
            subtype = drawn_card_subtype(mode["Unknown"])
            if subtype is not None:
                out.append((trig, subtype))
    return out


def _starting_player_taps(rec: dict) -> list[dict]:
    """Each replacement typed as a plain "~ enters tapped" (a ``Moved``
    replacement whose instruction is a ``SetTapState`` ``Tap`` of ``SelfRef``,
    with no condition of its own or on its instruction) whose description the
    clause grammar reads as tapped only for the starting player
    (:func:`~mtg_utils._card_ir.clause_grammar.starting_player_tapped`): 4 cards
    at v0.133.0."""
    out: list[dict] = []
    for repl in rec.get("replacements") or ():
        if not isinstance(repl, dict) or repl.get("event") != "Moved":
            continue
        execute = repl.get("execute") or {}
        effect = execute.get("effect") or {}
        if (
            repl.get("condition") is None
            and execute.get("condition") is None
            and effect.get("type") == "SetTapState"
            and (effect.get("state") or {}).get("type") == "Tap"
            and (effect.get("target") or {}).get("type") == "SelfRef"
            and starting_player_tapped(str(repl.get("description") or ""))
        ):
            out.append(repl)
    return out


_PARITY_SOURCE = re.compile(
    r"^If a source you control with an (odd|even) mana value would deal damage "
)
_PARITY_BLOCKERS = re.compile(
    r"^Your opponents can't block with creatures with (odd|even) mana values\."
)
_DAMAGE_TO_SELF = re.compile(r"\bwould deal damage to ~, ")


def _parity_filter(types: list[str], controller: str, parity: str) -> dict:
    """Phase's ``Typed`` filter of the odd or even mana values ``controller`` holds."""
    value = {"type": "Fixed", "value": parity.capitalize()}
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": [{"type": "ManaValueParity", "parity": value}],
    }


def _sourceless_parity_damage(rec: dict) -> list[tuple[dict, str]]:
    """Each damage replacement with no ``damage_source_filter`` whose line names "a
    source you control with an odd mana value": Obosh, the Preypiercer at v0.133.0."""
    return [
        (repl, match[1])
        for repl in rec.get("replacements") or ()
        if isinstance(repl, dict)
        and repl.get("event") == "DamageDone"
        and repl.get("damage_source_filter") is None
        and (match := _PARITY_SOURCE.match(str(repl.get("description") or "")))
    ]


def _unaimed_self_damage(rec: dict) -> list[dict]:
    """Each damage replacement about damage "to ~" that names no recipient (phase's
    own form is ``valid_card`` ``SelfRef``): Goldnight Castigator at v0.133.0."""
    return [
        repl
        for repl in rec.get("replacements") or ()
        if isinstance(repl, dict)
        and repl.get("event") == "DamageDone"
        and repl.get("valid_card") is None
        and repl.get("damage_target_filter") is None
        and _DAMAGE_TO_SELF.search(str(repl.get("description") or ""))
    ]


def _self_typed_opponent_blocks(rec: dict) -> list[tuple[dict, str]]:
    """Each ``CantBlock`` static on ``SelfRef`` whose line binds the opponents'
    creatures of one parity of mana value: Void Winnower at v0.133.0."""
    return [
        (static, match[1])
        for static in rec.get("static_abilities") or ()
        if isinstance(static, dict)
        and static.get("mode") == "CantBlock"
        and static.get("affected") == {"type": "SelfRef"}
        and (match := _PARITY_BLOCKERS.match(str(static.get("description") or "")))
    ]


#: "Conjure a duplicate of this card into your hand" as phase types it
#: (Endless Corridor): a ``Conjure`` of one duplicate of ``ParentTarget``, the
#: card itself at the head of its ability.
_CONJURE_OWN_DUPLICATE = {
    "type": "Conjure",
    "cards": [
        {
            "duplicate_of": {"type": "ParentTarget"},
            "count": {"type": "Fixed", "value": 1},
        }
    ],
    "destination": "Hand",
    "tapped": False,
}


#: "Draft a card from ~'s spellbook" into your hand as phase types it (Arms
#: Scavenger's draft; Tome of the Infinite's is ``selection: Random``): one card
#: the player selects from three (``selection`` ``Draft``; DD6.1).
_DRAFT_INTO_HAND = {
    "type": "DraftFromSpellbook",
    "destination": "Hand",
    "tapped": False,
    "selection": "Draft",
}
#: The residue a whole parked conjure or draft into your hand is left as.
_CONJURE_RESIDUE = "unrecognized_clause_head"


#: The turn restrictions phase carries on a trigger's ``constraint``.
_TURN_CONSTRAINTS = frozenset({"OnlyDuringYourTurn", "OnlyDuringOpponentsTurn"})


def _gate_dropped(description: str, residue: str, head: dict) -> bool:
    """Whether the ability's words before the residue name a gate ("during an
    opponent's turn", "if ...") that ``head`` (its trigger, or the body) carries
    no field for: no ``condition``, and no turn ``constraint``. Thoughtsteal
    Sprites' "Whenever you cast a spell during an opponent's turn, draft ...":
    phase carries ``condition: null`` and ``constraint: OncePerTurn``, so the
    typed draft would read as a draft on any cast of yours. The residue is left
    parked, as a figure for another kind of card is not kept (decision 13)."""
    at = description.lower().find(residue.lower())
    lead = description[:at] if at >= 0 else description
    if not names_a_gate(lead):
        return False
    constraint = head.get("constraint")
    carried = bool(head.get("condition")) or (
        isinstance(constraint, dict) and constraint.get("type") in _TURN_CONSTRAINTS
    )
    return not carried


def _parked_conjures(rec: dict) -> list[tuple[dict, dict, int]]:
    """``(body, typed, discards)`` for each body whose effect is an
    ``Unimplemented`` residue the shared clause grammar reads whole as a conjure
    or a draft into your hand (:func:`~mtg_utils._card_ir.clause_grammar.
    parked_conjure`): phase's own ``DraftFromSpellbook`` (:data:`_DRAFT_INTO_HAND`)
    or ``Conjure`` of one duplicate of the object the ability names before it
    (:data:`_CONJURE_OWN_DUPLICATE`'s form), with the cards a ", then discard a
    card" after it takes, written as phase chains "draw a card, then discard a
    card" (Merfolk Looter): Key to the Archive, Vodalian Tide Mage. Not after a
    parked instruction of the same chain. Conjure and draft are digital-only
    keyword actions (DD2.1, DD5.1)."""
    out: list[tuple[dict, dict, int]] = []
    for body, description, trig, earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        if effect.get("type") != "Unimplemented" or effect.get("name") != (
            _CONJURE_RESIDUE
        ):
            continue
        # after a parked instruction ("When they do, you may discard a card. If
        # you do, conjure ..." — Soul Servitude) the gain's price is unread
        if (earlier.last or {}).get("type") == "Unimplemented":
            continue
        residue = str(effect.get("description") or "")
        read = parked_conjure(residue)
        if read is None or _gate_dropped(description, residue, trig or body):
            continue
        typed = _CONJURE_OWN_DUPLICATE if read.verb == "conjure" else _DRAFT_INTO_HAND
        out.append((body, copy.deepcopy(typed), read.discards))
    return out


def _then_discards(count: int, rest: object) -> dict:
    """The body phase chains for ", then discard N cards" after a gain (Merfolk
    Looter's "draw a card, then discard a card"), ``rest`` after it."""
    body = _sub_body(
        {
            "type": "Discard",
            "count": {"type": "Fixed", "value": count},
            "target": {"type": "Controller"},
        },
        None,
        up_to=False,
    )
    del body["sub_link"]
    body["sub_ability"] = rest
    return body


def _double_team_bodies(rec: dict) -> list[dict]:
    """The attack triggers phase builds from the ``DoubleTeam`` keyword as a
    tapped and attacking token copy of the card (``CopyTokenOf`` of
    ``SelfRef``, ``enters_attacking``, heading the trigger alone). Double team
    conjures a duplicate of the card into its controller's hand (DD10.1 of the
    rules file's digital supplement; the CR has no such rule): no token enters
    the battlefield. 19 cards at v0.133.0."""
    if "DoubleTeam" not in {_raw_keyword(k) for k in rec.get("keywords") or ()}:
        return []
    out: list[dict] = []
    for trig in rec.get("triggers") or ():
        body = trig.get("execute") if isinstance(trig, dict) else None
        if not isinstance(body, dict) or body.get("sub_ability") is not None:
            continue
        effect = body.get("effect") or {}
        if (
            trig.get("mode") == "Attacks"
            and (trig.get("valid_card") or {}).get("type") == "SelfRef"
            and effect.get("type") == "CopyTokenOf"
            and (effect.get("target") or {}).get("type") == "SelfRef"
            and effect.get("enters_attacking") is True
        ):
            out.append(trig)
    return out


#: The instructions that move the card a ``RevealUntil`` kept, and the zone
#: each moves it to (a ``PutAtLibraryPosition`` puts it in a library).
_KEPT_MOVES = frozenset({"ChangeZone", "PutAtLibraryPosition"})


def _moved_reveals(rec: dict) -> list[tuple[dict, str]]:
    """``(RevealUntil effect, zone)`` for each reveal-until kept in a hand whose
    kept card a later body of the same chain moves elsewhere (its
    ``ParentTarget``)."""
    out: list[tuple[dict, str]] = []
    heads = [
        *(a for a in rec.get("abilities") or () if isinstance(a, dict)),
        *(
            t.get("execute")
            for t in rec.get("triggers") or ()
            if isinstance(t, dict) and isinstance(t.get("execute"), dict)
        ),
    ]
    for head in heads:
        chain = [body for body, _earlier in _chains_with_modes(head)]
        for i, body in enumerate(chain):
            effect = body.get("effect") or {}
            if (
                effect.get("type") != "RevealUntil"
                or effect.get("kept_destination") != "Hand"
            ):
                continue
            for later in chain[i + 1 :]:
                move = later.get("effect") or {}
                if move.get("type") == "RevealUntil":
                    break
                if (
                    move.get("type") in _KEPT_MOVES
                    and (move.get("target") or {}).get("type") == "ParentTarget"
                ):
                    zone = (
                        "Library"
                        if move.get("type") == "PutAtLibraryPosition"
                        else move.get("destination")
                    )
                    if isinstance(zone, str) and zone != "Hand":
                        out.append((effect, zone))
                    break
    return out


def _targeted_searchers(rec: dict) -> list[tuple[dict, int]]:
    """``(SearchLibrary effect, group)`` for each search with no
    ``target_player`` after a heading ``TargetOnly`` of players that declares a
    chosen group."""
    out: list[tuple[dict, int]] = []
    for head in rec.get("abilities") or ():
        if not isinstance(head, dict):
            continue
        first = head.get("effect") or {}
        group = head.get("declares_chosen_group")
        if (
            first.get("type") != "TargetOnly"
            or (first.get("target") or {}).get("type") != "Player"
            or not isinstance(group, int)
        ):
            continue
        for body in _chain(head.get("sub_ability")):
            effect = body.get("effect") or {}
            if effect.get("type") == "SearchLibrary" and "target_player" not in effect:
                out.append((effect, group))
    return out


def _opponent_option_tokens(rec: dict) -> list[dict]:
    """Each ``Token`` phase writes as the controller's (``owner:
    Controller``) on an optional body whose ``player_scope`` is ``Opponent``,
    in an ability or trigger whose description the clause grammar reads as an
    opponent's option to have you create it
    (:func:`~mtg_utils._card_ir.clause_grammar.opponent_has_you_create`): 1
    card at v0.133.0. The structure alone over-matches: 11 bodies on 10 cards
    (Tribute to Horobi has two chapters) carry a ``Token`` owned by
    ``Controller`` under ``player_scope: Opponent`` ("each
    opponent creates" — Akroan Horse; "each opponent may create" — Tempting
    Contract, Tempt with Vengeance), all the opponents' tokens but this one
    (``impact/mana-who-receives/out/scan-shapes-074c60d5.txt``)."""
    out: list[dict] = []
    for body, description, _trig, _earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        if (
            effect.get("type") == "Token"
            and (effect.get("owner") or {}).get("type") == "Controller"
            and (body.get("player_scope") or {}).get("type") == "Opponent"
            and body.get("optional") is True
            and opponent_has_you_create(description)
        ):
            out.append(effect)
    return out


def _instead_subs(rec: dict) -> Iterator[tuple[dict, dict, dict]]:
    """``(body, sub, its effect)`` for each ability body whose ``sub_ability``
    is an "instead" (``reads.INSTEAD_CONDITIONS``)."""
    for body in _ability_bodies(rec):
        sub = body.get("sub_ability")
        if (
            isinstance(sub, dict)
            and (sub.get("condition") or {}).get("type") in INSTEAD_CONDITIONS
        ):
            yield body, sub, sub.get("effect") or {}


def _restated_bites(rec: dict) -> list[tuple[dict, dict]]:
    """``(bite, instead)`` for each bite (``DealDamage`` with
    ``damage_source: Target``) whose ``sub_ability`` is an "instead"
    (``reads.INSTEAD_CONDITIONS``) ``DealDamage`` on ``ParentTarget`` with no
    ``damage_source``: 1 card at v0.133.0 (Chocobo Kick), the one such
    "instead" of every bite of the bulk
    (``impact/outcomes-s2-s3/item3/census-raw.json``, shape A)."""
    out: list[tuple[dict, dict]] = []
    for body, sub, replaced in _instead_subs(rec):
        effect = body["effect"]
        if (
            effect.get("type") == "DealDamage"
            and effect.get("damage_source") == "Target"
            and replaced.get("type") == "DealDamage"
            and (replaced.get("target") or {}).get("type") == "ParentTarget"
            and not replaced.get("damage_source")
        ):
            out.append((body, sub))
    return out


def _mass_insteads(rec: dict) -> list[tuple[dict, dict]]:
    """``(replaced, instead)`` for each "instead" (``reads.INSTEAD_CONDITIONS``)
    typed as the one-object form ``X`` on ``ParentTarget`` of the mass verb
    ``XAll`` its ability body's own effect is: 4 cards at v0.133.0 (Marsh
    Casualties, Dauntless Unity, Guul Draz Overseer, Pride of Conquerors)."""
    out: list[tuple[dict, dict]] = []
    for body, _sub, instead in _instead_subs(rec):
        effect = body["effect"]
        if (
            effect.get("type") == f"{instead.get('type')}All"
            and (instead.get("target") or {}).get("type") == "ParentTarget"
        ):
            out.append((effect, instead))
    return out


def _cost_composites(node: object) -> Iterator[dict]:
    """Every ``Composite`` cost under ``node``."""
    if isinstance(node, list):
        for item in node:
            yield from _cost_composites(item)
        return
    if not isinstance(node, dict):
        return
    if node.get("type") == "Composite" and isinstance(node.get("costs"), list):
        yield node
    for value in node.values():
        yield from _cost_composites(value)


def _name_split_discards(rec: dict) -> list[tuple[dict, int]]:
    """``(composite, index)`` for each ``Discard`` cost leaf at ``index`` whose
    ``Named`` name and the next leaf (``Unimplemented``) make the face's own
    name, cut at its comma: 6 cards at v0.133.0 (the grandeur cards)."""
    own = str(rec.get("name") or "").lower()
    out: list[tuple[dict, int]] = []
    for composite in _cost_composites(rec):
        leaves = composite["costs"]
        for i, (leaf, rest) in enumerate(itertools.pairwise(leaves)):
            if not (
                isinstance(leaf, dict)
                and isinstance(rest, dict)
                and leaf.get("type") == "Discard"
                and rest.get("type") == "Unimplemented"
            ):
                continue
            named = [
                prop.get("name")
                for prop in (leaf.get("filter") or {}).get("properties") or ()
                if isinstance(prop, dict) and prop.get("type") == "Named"
            ]
            if named and f"{named[0]}, {rest.get('description')}".lower() == own:
                out.append((composite, i))
    return out


def _flips_after_targets(rec: dict) -> Iterator[tuple[dict, int]]:
    """Each ``FlipCoins`` of an ability's chain, with how many ``TargetOnly``
    come before it in that chain."""
    for head in _head_bodies(rec):
        declared = 0
        for body in _chain(head):
            effect = body.get("effect") or {}
            if effect.get("type") == "TargetOnly":
                declared += 1
            elif effect.get("type") == "FlipCoins":
                yield effect, declared


def _flip_self_damages(rec: dict) -> list[dict]:
    """Each ``DealDamage`` in a coin flip's outcome in phase's targeted form of
    "deals damage to itself" (:func:`_deals_damage_to_itself`), the flip's
    ability chain targeting nothing before it: the card dealing damage to
    itself."""
    return [
        inner["effect"]
        for flip, declared in _flips_after_targets(rec)
        if declared == 0
        for arm in FLIP_OUTCOME_FIELDS
        for inner in _ability_bodies(flip.get(arm))
        if _deals_damage_to_itself(inner["effect"])
    ]


def _flip_target_pairs(rec: dict) -> list[dict]:
    """Each ``FlipCoins`` whose win and lose outcomes (won and lost as CR
    705.2 defines them; read win first, the row's own order) are the same
    instruction on ``ParentTarget``, after exactly two ``TargetOnly`` of its
    chain: one outcome a declared target."""
    out: list[dict] = []
    for flip, declared in _flips_after_targets(rec):
        win, lose = ((flip.get(arm) or {}).get("effect") for arm in FLIP_OUTCOME_FIELDS)
        if (
            declared == 2
            and isinstance(win, dict)
            and win == lose
            and (win.get("target") or {}).get("type") == "ParentTarget"
        ):
            out.append(flip)
    return out


def _keyword_ifs(rec: dict) -> list[dict]:
    """Each sub-ability under phase's ``TargetHasKeywordInstead`` whose
    effect is of another type than the instruction it hangs on, or names
    another object than that instruction's (its ``target`` not
    ``ParentTarget``): an added instruction, no "instead". One hung on a
    ``TargetOnly`` is phase's one-instruction "instead" and is left."""
    out: list[dict] = []
    for body in _ability_bodies(rec):
        sub = body.get("sub_ability")
        if not isinstance(sub, dict):
            continue
        if (sub.get("condition") or {}).get("type") != "TargetHasKeywordInstead":
            continue
        added = sub.get("effect") or {}
        hung_on = _effect_type(body)
        if hung_on == "TargetOnly":
            # phase's one-instruction "instead" (Cut Propulsion: the gated
            # damage is the only instruction, beside the target it names)
            continue
        if added.get("type") != hung_on or (
            (added.get("target") or {}).get("type") != "ParentTarget"
        ):
            out.append(sub)
    return out


#: The body phase writes for an instruction with no cost, condition or option
#: (Woe Strider's escape replacement's ``execute``).
_PLAIN_BODY = {
    "kind": "Spell",
    "cost": None,
    "sub_ability": None,
    "duration": None,
    "description": None,
    "target_prompt": None,
    "condition": None,
    "optional_targeting": False,
    "optional": False,
    "forward_result": False,
}


def _token_trigger_unlesses(rec: dict) -> list[dict]:
    """Each trigger whose ``unless_pay`` is paid by the triggering spell's
    controller (``TriggeringSpellController``) and whose ``execute`` chain
    counters nothing (no ``Counter`` instruction): a made token's own
    "unless" phase writes on the trigger (Mage's Attendant), 1 trigger at
    v0.133.0."""
    out: list[dict] = []
    for trig in rec.get("triggers") or ():
        if not isinstance(trig, dict):
            continue
        tax = trig.get("unless_pay")
        if not isinstance(tax, dict):
            continue
        if (tax.get("payer") or {}).get("type") != "TriggeringSpellController":
            continue
        if any(_effect_type(body) == "Counter" for body in _chain(trig.get("execute"))):
            continue
        out.append(trig)
    return out


def _described_modes(rec: dict) -> Iterator[tuple[dict, str]]:
    """``(mode, its text)`` for each mode of a modal body whose modes phase
    describes one for one (``modal.mode_descriptions`` beside
    ``mode_abilities``): a mode's own ability has no description of its own."""
    for body in _ability_bodies(rec):
        modes = body.get("mode_abilities")
        texts = (body.get("modal") or {}).get("mode_descriptions")
        if (
            isinstance(modes, list)
            and isinstance(texts, list)
            and len(modes) == len(texts)
        ):
            yield from zip(modes, map(str, texts), strict=True)


def _self_exiles_returned_to_an_opponent(rec: dict) -> list[dict]:
    """The return of each mode that exiles the card itself (a ``ChangeZone`` of
    ``SelfRef`` to ``Exile``) and then returns what it took to the battlefield
    (the next body a ``ChangeZone`` to ``Battlefield`` of a reference
    :func:`~mtg_utils._card_ir.crosswalk.reads.returns_what_it_took` reads as
    that card) with no ``enters_under``, where the mode's text the clause
    grammar reads as a return under an opponent's control
    (:func:`~mtg_utils._card_ir.clause_grammar.returns_to_an_opponent`): 2
    cards at v0.133.0 (Sol'Kanar the Tainted; Zuko, Conflicted)."""
    out: list[dict] = []
    for mode, text in _described_modes(rec):
        effect = mode.get("effect") or {}
        back = (mode.get("sub_ability") or {}).get("effect") or {}
        if (
            effect.get("type") == "ChangeZone"
            and effect.get("destination") == "Exile"
            and (effect.get("target") or {}).get("type") == "SelfRef"
            and back.get("type") == "ChangeZone"
            and back.get("destination") == "Battlefield"
            and returns_what_it_took(
                "SelfRef", (back.get("target") or {}).get("type"), back.get("origin")
            )
            and back.get("enters_under") is None
            and returns_to_an_opponent(text)
        ):
            out.append(back)
    return out


def _swallowed_self_transforms(rec: dict) -> list[tuple[dict, SelfTransform]]:
    """``(body, read)`` for each body exiling ``ParentTarget`` (a ``ChangeZone``
    to ``Exile``) after an earlier body that names an object, with no
    condition and no body after it, whose ability's description the clause
    grammar reads as the card exiling itself and returning transformed
    (:func:`~mtg_utils._card_ir.clause_grammar.self_exile_transformed`): 1
    card at v0.133.0 (Chandra, Fire of Kaladesh)."""
    out: list[tuple[dict, SelfTransform]] = []
    for body, description, _trig, earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        if (
            earlier.object
            and _exiles_parent(effect)
            and body.get("sub_ability") is None
            and body.get("condition") is None
            and (read := self_exile_transformed(description)) is not None
        ):
            out.append((body, read))
    return out


class _ParkedCopies(NamedTuple):
    """A parked token copy of each chosen creature, the grants between it and
    the delayed exile that names the tokens, and that delayed exile."""

    copies: dict
    grants: tuple[dict, ...]
    exile: dict


def _exiles_parent_later(body: dict) -> bool:
    """A delayed trigger (``CreateDelayedTrigger``) whose body exiles its
    ``ParentTarget`` (:func:`_exiles_parent`)."""
    effect = body.get("effect") or {}
    return effect.get("type") == "CreateDelayedTrigger" and _exiles_parent(
        (effect.get("effect") or {}).get("effect") or {}
    )


def _affects_parent(static: dict) -> bool:
    """A static whose ``affected`` is ``ParentTarget``."""
    return (static.get("affected") or {}).get("type") == "ParentTarget"


def _parked_copies_exiled(rec: dict) -> list[_ParkedCopies]:
    """Each chain headed by a ``TargetOnly`` holding an ``Unimplemented`` whose
    clause the clause grammar reads as one token copy of each chosen creature
    (:func:`~mtg_utils._card_ir.clause_grammar.copies_each_chosen`) and, after
    it, a delayed exile of ``ParentTarget``, with the ``GenericEffect`` grants
    between the two that name ``ParentTarget``: 1 card at v0.133.0 (Hate
    Mirage)."""
    out: list[_ParkedCopies] = []
    for head in _head_bodies(rec):
        if (head.get("effect") or {}).get("type") != "TargetOnly":
            continue
        chain = list(_chain(head))
        for at, body in enumerate(chain):
            effect = body.get("effect") or {}
            if effect.get("type") != "Unimplemented":
                continue
            later = chain[at + 1 :]
            found = next(
                ((i, b) for i, b in enumerate(later) if _exiles_parent_later(b)), None
            )
            if found is None or not copies_each_chosen(
                str(effect.get("description") or "")
            ):
                continue
            grants = tuple(
                b
                for b in later[: found[0]]
                if (b.get("effect") or {}).get("type") == "GenericEffect"
                and any(map(_affects_parent, b["effect"].get("static_abilities") or ()))
            )
            out.append(_ParkedCopies(body, grants, found[1]))
    return out


#: "create a token that's a copy of that creature" for each chosen creature, as
#: phase types it after a ``TargetOnly`` (Twinflame).
_COPY_TOKEN_OF_EACH_TARGET = {
    "type": "CopyTokenOf",
    "target": {"type": "ParentTarget"},
    "owner": {"type": "Controller"},
    "enters_attacking": False,
    "tapped": False,
    "count": {"type": "Fixed", "value": 1},
    "extra_keywords": [],
}


def _write_parked_copies(copies: dict, grants: Iterable[dict], exile: dict) -> None:
    """Write the copies, the grants on them and their delayed exile in phase's
    forms (Twinflame's copy; Saheeli, the Gifted's grant and exile), in place
    on the record's copy."""
    copies["effect"] = copy.deepcopy(_COPY_TOKEN_OF_EACH_TARGET)
    for grant in grants:
        effect = grant["effect"]
        for static in effect.get("static_abilities") or ():
            if _affects_parent(static):
                static["affected"] = {"type": "LastCreated"}
        effect["target"] = {"type": "LastCreated"}
        effect["duration"] = "Permanent"
    delayed = exile["effect"]
    moved = delayed["effect"]["effect"]
    moved["origin"] = "Battlefield"
    moved["target"] = {"type": "TrackedSet", "id": 0}
    delayed["uses_tracked_set"] = True


#: The token instructions: a token a card makes is its controller's where phase
#: writes no other ``owner`` and no player scope (CR 111.2).
_TOKEN_MAKERS = frozenset({"Token", "CopyTokenOf"})


def _makes_only_its_controllers_tokens(rec: dict) -> bool:
    """Whether the face holds a token instruction and each one is its
    controller's own: owned by the ``Controller`` (or no owner written) and
    under no player scope."""
    makers = [
        body
        for body in _ability_bodies(rec)
        if body["effect"].get("type") in _TOKEN_MAKERS
    ]
    return bool(makers) and all(
        (body["effect"].get("owner") or {}).get("type") in (None, "Controller")
        and body.get("player_scope") is None
        for body in makers
    )


def _typeless_tokens(effect: dict) -> bool:
    """An effect whose target is a typeless ``Typed`` filter of tokens with no
    controller: ``Token``, with ``Another`` at most."""
    target = effect.get("target") or {}
    properties = {p.get("type") for p in target.get("properties") or ()}
    return (
        target.get("type") == "Typed"
        and not target.get("type_filters")
        and target.get("controller") is None
        and "Token" in properties
        and properties <= {"Token", "Another"}
    )


def _tokens_made_with_it(rec: dict) -> list[dict]:
    """Each effect on a typeless token filter (:func:`_typeless_tokens`) on a
    face whose token instructions are all its controller's own
    (:func:`_makes_only_its_controllers_tokens`), whose ability's description
    the clause grammar reads as naming the tokens created with the card
    (:func:`~mtg_utils._card_ir.clause_grammar.tokens_created_with_the_card`):
    2 cards at v0.133.0 (Tetravus, Faerie Artisans)."""
    found = [
        (body["effect"], description)
        for body, description, _trig, _earlier in _described_bodies(rec)
        if _typeless_tokens(body.get("effect") or {})
    ]
    if not found or not _makes_only_its_controllers_tokens(rec):
        return []
    return [
        effect
        for effect, description in found
        if tokens_created_with_the_card(description)
    ]


def _dug_card_exiles(rec: dict) -> list[dict]:
    """The effect of each ``ChangeZone`` to ``Exile`` of ``ParentTarget`` right
    after a ``Dig``, where a body before it names an object (a target, a
    filter) its ``ParentTarget`` can be read as: 1 card at v0.133.0 (Nahiri's
    Warcrafting)."""
    return [
        effect
        for body, _description, _trig, earlier in _described_bodies(rec)
        if earlier.object
        and (earlier.last or {}).get("type") == "Dig"
        and (effect := body.get("effect") or {}).get("type") == "ChangeZone"
        and effect.get("destination") == "Exile"
        and (effect.get("target") or {}).get("type") == "ParentTarget"
    ]


#: Phase's window of a resolving permission to cast one spell from among cards
#: set aside ("You may cast an Aura spell from among them without paying its mana
#: cost" — Herald of Amity).
_ONE_CAST = {"ResolutionWindow": {"bounds": {"max_casts": 1}}}


def _unlimited_single_casts(rec: dict) -> list[dict]:
    """The ``CastFromZone`` right after an ``ExileTop`` that has no ``driver``
    and no ``duration`` where the ability's description lets you cast one spell
    from among the cards exiled with the card
    (:func:`~mtg_utils._card_ir.clause_grammar.casts_one_from_among`): 1 card at
    v0.133.0 (Scarlet Witch, Chaotic Avenger)."""
    return [
        effect
        for body, description, _trig, earlier in _described_bodies(rec)
        if (earlier.last or {}).get("type") == "ExileTop"
        and (effect := body.get("effect") or {}).get("type") == "CastFromZone"
        and not (effect.get("driver") or effect.get("duration") or body.get("duration"))
        and casts_one_from_among(description)
    ]


#: Phase's ``Owned`` property of ``You`` ("target nontoken creature you own" —
#: Time Machine; "target creature you own" — Northampton Farm).
_OWNED_BY_YOU = {"type": "Owned", "controller": "You"}


def _dropped_owned_targets(rec: dict) -> list[dict]:
    """The ``Typed`` target of each one-object instruction (no mass verb) that
    names no controller, no zone and no owner, whose string types the clause
    grammar reads inside one object phrase the ability's description names as
    one "you own" (:func:`~mtg_utils._card_ir.clause_grammar.targets_you_own`):
    phase dropped the "you own" (Become Anonymous, the one at v0.133.0)."""
    out = []
    for body, description, _trig, _earlier in _described_bodies(rec):
        effect = body.get("effect") or {}
        target = effect.get("target") or {}
        if str(effect.get("type") or "").endswith("All") or not (
            target.get("type") == "Typed" and target.get("controller") is None
        ):
            continue
        props = {
            p.get("type") for p in target.get("properties") or () if isinstance(p, dict)
        }
        words = [
            t.lower() for t in target.get("type_filters") or () if isinstance(t, str)
        ]
        if not words or props & {"Owned", "InZone"}:
            continue
        if any(
            all(w in phrase or f"{w}s" in phrase for w in words)
            for phrase in targets_you_own(description)
        ):
            out.append(target)
    return out


def _zoneless_filter(filt: object) -> bool:
    """A ``Typed`` filter, or an ``Or`` of them, that names no controller and
    no zone: phase's battlefield default for a card it means elsewhere."""
    if not isinstance(filt, dict):
        return False
    if filt.get("type") == "Or":
        arms = filt.get("filters") or ()
        return bool(arms) and all(_zoneless_filter(arm) for arm in arms)
    return (
        filt.get("type") == "Typed"
        and filt.get("controller") is None
        and not any(
            isinstance(p, dict) and p.get("type") == "InZone"
            for p in filt.get("properties") or ()
        )
    )


def _milled_card_puts(rec: dict) -> list[dict]:
    """The effect of each ``PutAtLibraryPosition`` right after a ``Mill`` of
    its controller's own library whose filter names no zone and no
    controller: the card it puts is one the mill put into that player's
    graveyard (CR 701.17a), no permanent (Lluwen, Imperfect Naturalist, the
    one at v0.133.0)."""
    return [
        effect
        for body, _description, _trig, earlier in _described_bodies(rec)
        if (earlier.last or {}).get("type") == "Mill"
        and ((earlier.last or {}).get("target") or {}).get("type") == "Controller"
        and (effect := body.get("effect") or {}).get("type") == "PutAtLibraryPosition"
        and _zoneless_filter(effect.get("target"))
    ]


def _among_the_milled(filt: dict) -> dict:
    """ "a creature or land card from among the milled cards" as phase types
    it after a mill (Dredger's Insight's "an artifact, creature, or land card
    from among the milled cards"): a ``TrackedSetFiltered`` of the mill's set,
    its filter the put's own."""
    return {"type": "TrackedSetFiltered", "id": 0, "filter": filt}


def _dealt_this_turn(dealt: int) -> dict:
    """ "~ has dealt N or more damage this turn" as phase types it with the
    card as the damage's source (Whirling Dervish's ``DamageDealtThisTurn``),
    to anything (``Any``: Dragon Cultist's target)."""
    return {
        "type": "QuantityComparison",
        "lhs": {
            "type": "Ref",
            "qty": {
                "type": "DamageDealtThisTurn",
                "source": {"type": "SelfRef"},
                "target": {"type": "Any"},
            },
        },
        "comparator": "GE",
        "rhs": {"type": "Fixed", "value": dealt},
    }


def _transformed_return(condition: dict | None) -> dict:
    """ "then return him to the battlefield transformed under his owner's
    control" as phase types it after an exile of the card itself (Jace, Vryn's
    Prodigy): a ``ChangeZone`` of the exile's ``ParentTarget`` to the
    ``Battlefield`` with ``enter_transformed``, under the exile's condition."""
    return {
        **_PLAIN_BODY,
        "effect": {
            "type": "ChangeZone",
            "origin": None,
            "destination": "Battlefield",
            "target": {"type": "ParentTarget"},
            "owner_library": False,
            "enter_transformed": True,
            "enter_tapped": False,
            "enters_attacking": False,
        },
        "condition": copy.deepcopy(condition),
    }


def _parked_escape_triggers(rec: dict) -> list[tuple[dict, EscapeTrigger]]:
    """``(body, read)`` for each ability phase parks whole as an
    ``enters_with_clause`` (a ``Spell`` body whose effect is that
    ``Unimplemented``, nothing else on it) on a face with escape, whose clause
    the clause grammar reads as the +1/+1 counters the card escapes with and
    the trigger linked to them
    (:func:`~mtg_utils._card_ir.clause_grammar.escape_trigger`): 1 card at
    v0.133.0 (Pharika's Spawn). Of the 13 "escapes with" faces, phase types 11
    as a ``Moved`` replacement under ``CastViaEscape`` and parks Skyway
    Robber's quoted ability as ``effect_structure``; this is the only one with
    a "When it enters this way" trigger
    (``impact/small-fixes-1/probe/census-escape.txt``)."""
    if "Escape" not in {_raw_keyword(k) for k in rec.get("keywords") or ()}:
        return []
    out: list[tuple[dict, EscapeTrigger]] = []
    for body in rec.get("abilities") or ():
        if not isinstance(body, dict) or body.get("kind") != "Spell":
            continue
        effect = body.get("effect") or {}
        if (
            effect.get("type") == "Unimplemented"
            and effect.get("name") == "enters_with_clause"
            and body.get("sub_ability") is None
            and body.get("condition") is None
            and body.get("cost") is None
            and (read := escape_trigger(str(effect.get("description") or "")))
        ):
            out.append((body, read))
    return out


def _escape_replacement(read: EscapeTrigger) -> dict:
    """ "~ escapes with N +1/+1 counters on it" as phase types it on the other
    escape faces (Woe Strider): a ``Moved`` replacement of the card onto the
    battlefield under ``CastViaEscape`` that puts the counters on it."""
    return {
        "event": "Moved",
        "execute": {
            **_PLAIN_BODY,
            "effect": {
                "type": "PutCounter",
                "counter_type": "P1P1",
                "count": {"type": "Fixed", "value": read.counters},
                "target": {"type": "SelfRef"},
            },
        },
        "mode": {"type": "Mandatory"},
        "valid_card": {"type": "SelfRef"},
        "description": read.escapes_with,
        "condition": {"type": "CastViaEscape"},
        "destination_zone": "Battlefield",
    }


def _escape_trigger(read: EscapeTrigger) -> dict:
    """ "When it enters this way, …" (CR 702.138c) as phase types an enters
    trigger of the card itself (Woe Strider's), under the condition phase
    writes on a trigger that asks whether the card escaped (Kroxa, Titan of
    Death's Hunger's ``CastVariantPaid`` ``Escape``); its instruction stays
    the clause phase parked, now the trigger's own, for the recovery stage to
    read as it read it before."""
    return {
        "mode": "ChangesZone",
        "execute": {
            **_PLAIN_BODY,
            "effect": {
                "type": "Unimplemented",
                "name": "enters_with_clause",
                "description": read.instruction,
            },
        },
        "valid_card": {"type": "SelfRef"},
        "origin": None,
        "destination": "Battlefield",
        "trigger_zones": ["Battlefield"],
        "phase": None,
        "optional": False,
        "damage_kind": "Any",
        "secondary": False,
        "valid_target": None,
        "valid_source": None,
        "description": read.trigger,
        "constraint": None,
        "condition": {"type": "CastVariantPaid", "variant": "Escape"},
        "batched": False,
    }


def _energy_paid_damage(rec: dict) -> list[tuple[dict, int]]:
    """Each ``DealDamage`` of "that much damage" at the end of "choose target X. You
    get ``n`` energy, then you may pay any amount" (a ``TargetOnly``, a fixed
    ``GainEnergy``, an optional ``PayCost`` of ``PayEnergy``), with ``n``: phase reads
    the amount as the trigger's event and the victim as its source, on a spell that
    has neither. 2 cards at v0.133.0 (Galvanic Discharge, Harnessed Lightning)."""
    found = []
    for body in _ability_bodies(rec):
        chain = [body]
        while len(chain) < 4 and isinstance(chain[-1].get("sub_ability"), dict):
            chain.append(chain[-1]["sub_ability"])
        effects = [step.get("effect") or {} for step in chain]
        if [e.get("type") for e in effects] != [
            "TargetOnly",
            "GainEnergy",
            "PayCost",
            "DealDamage",
        ]:
            continue
        _aim, gain, pay, damage = effects
        amount = gain.get("amount") or {}
        if (
            amount.get("type") == "Fixed"
            and chain[2].get("optional")
            and (pay.get("cost") or {}).get("type") == "PayEnergy"
            and (damage.get("amount") or {}).get("qty", {}).get("type")
            == "EventContextAmount"
            and (damage.get("target") or {}).get("type") == "TriggeringSource"
        ):
            found.append((damage, amount["value"]))
    return found


#: The parts of an ability phase writes empty where it holds none.
_BARE_BODY: dict = {
    "kind": "Spell",
    "cost": None,
    "sub_ability": None,
    "duration": None,
    "description": None,
    "target_prompt": None,
    "condition": None,
    "optional_targeting": False,
    "optional": False,
    "forward_result": False,
}


def _with_awaken(rec: dict) -> dict:
    """``rec`` with the spell ability awaken stands for (CR 702.113a: "If this spell's
    awaken cost was paid, put N +1/+1 counters on target land you control. That land
    becomes a 0/0 Elemental creature with haste. It's still a land."), which phase
    leaves in the keyword: in the form phase gives earthbend's same two instructions,
    under its own condition of a cost that was paid. ``rec`` itself for a face without
    awaken, or once phase types an ability under that condition there."""
    count = next(
        (
            held["Awaken"].get("count")
            for held in rec.get("keywords") or ()
            if isinstance(held, dict) and isinstance(held.get("Awaken"), dict)
        ),
        None,
    )
    if not count or "AdditionalCostPaid" in json.dumps(rec.get("abilities") or ()):
        return rec
    zero = {"type": "Fixed", "value": 0}
    land = {
        "type": "Typed",
        "type_filters": ["Land"],
        "controller": "You",
        "properties": [],
    }
    counters = {
        "type": "PutCounter",
        "counter_type": "P1P1",
        "count": {"type": "Fixed", "value": count},
        "target": {"type": "ParentTarget"},
    }
    body = {
        **_BARE_BODY,
        "effect": {
            "type": "Animate",
            "power": zero,
            "toughness": dict(zero),
            "types": ["Creature"],
            "target": land,
            "keywords": ["Haste"],
        },
        "sub_ability": {**_BARE_BODY, "effect": counters},
        "duration": "Permanent",
        "condition": {"type": "AdditionalCostPaid"},
    }
    return {**rec, "abilities": [*(rec.get("abilities") or ()), body]}


def correct_misparsed_shapes(rec: dict) -> dict:
    """``rec`` with each misparsed shape rewritten (a copy when any)."""
    rec = _with_awaken(rec)
    sweeps = [
        body for body in _head_bodies(rec) if _is_self_damage_sweep(body.get("effect"))
    ]
    bodies = list(_ability_bodies(rec))
    split_flips = [body for body in bodies if _is_split_flip(body)]
    chosen_types = [
        (body, types)
        for body in bodies
        if (types := _chosen_card_type_sweep(body)) is not None
    ]
    manifests = [
        body
        for body, said in [
            *((body, body.get("description")) for body in bodies),
            *(
                (trig["execute"], trig.get("description"))
                for trig in rec.get("triggers") or ()
                if isinstance(trig.get("execute"), dict)
            ),
        ]
        if _bare_target_manifest(body, said)
    ]
    attacks = [
        (trig, kind)
        for trig in rec.get("triggers") or ()
        if (kind := _attached_attack_kind(trig)) is not None
    ]
    grants = [
        (body, static)
        for body in rec.get("abilities") or ()
        if isinstance(body, dict)
        and (static := _parked_subtype_grant(body) or _parked_static_pump(body))
    ]
    power_returns = [
        filt
        for trig in rec.get("triggers") or ()
        if (filt := _relative_power_return(trig)) is not None
    ]
    countered_exiles = [
        sub for body in bodies if (sub := _countered_graveyard_exile(body)) is not None
    ] + [
        effect
        for trig in rec.get("triggers") or ()
        if (effect := _cast_trigger_graveyard_exile(trig)) is not None
    ]
    pumps = [
        (body, *pump)
        for body, description, trig, earlier in _described_bodies(rec)
        if (pump := _parked_pump(body, description, trig, earlier)) is not None
    ]
    splits = [
        (body, split)
        for body, description, trig, earlier in _described_bodies(rec)
        if (
            split := _perpetual_split(body, rec, trig, earlier)
            or _second_verb_split(body, trig, earlier)
            or _perpetual_team_split(body, description)
            or _verb_list_split(body, description)
        )
        is not None
    ]
    static_lines = [
        (body, static)
        for body in rec.get("abilities") or ()
        if isinstance(body, dict) and (static := _static_pump_line(body))
    ]
    keyword_pumps = _keyword_pump_bodies(rec)
    paid_its = _paid_then_it_bodies(rec)
    heroic_its = _heroic_it_effects(rec)
    aura_pumps = _aura_self_pumps(rec)
    aura_removals = _aura_revealed_removals(rec)
    moved_its = _moved_away_its(rec)
    boons = _flattened_boons(rec)
    bites = _bite_recipients(rec)
    choices = _parked_choices(rec)
    beheld = _beheld_its(rec)
    two_zone_choices = _hand_or_battlefield_choices(rec)
    draw_triggers = _parked_draw_triggers(rec)
    untargeted = _untargeted_choices(rec) + _untargeted_objects(rec)
    player_pumps = _player_target_pumps(rec)
    die_counters = _die_result_counters(rec)
    typed_adds = _parked_typed_adds(rec)
    per_opponent = _parked_per_opponent_heads(rec)
    each_opponents = _each_opponents_choice_as_yours(rec)
    starting_taps = _starting_player_taps(rec)
    double_teams = _double_team_bodies(rec)
    conjures = _parked_conjures(rec)
    moved_reveals = _moved_reveals(rec)
    searchers = _targeted_searchers(rec)
    opponent_options = _opponent_option_tokens(rec)
    reissues = _kicked_reissues(rec)
    sacrificed = _sacrificed_guards(rec)
    restated_bites = _restated_bites(rec)
    mass_insteads = _mass_insteads(rec)
    name_splits = _name_split_discards(rec)
    flip_self_damages = _flip_self_damages(rec)
    flip_targets = _flip_target_pairs(rec)
    keyword_ifs = _keyword_ifs(rec)
    escapes = _parked_escape_triggers(rec)
    token_unlesses = _token_trigger_unlesses(rec)
    to_an_opponent = _self_exiles_returned_to_an_opponent(rec)
    self_transforms = _swallowed_self_transforms(rec)
    parked_copies = _parked_copies_exiled(rec)
    made_with_it = _tokens_made_with_it(rec)
    dug_exiles = _dug_card_exiles(rec)
    energy_damage = _energy_paid_damage(rec)
    milled_puts = _milled_card_puts(rec)
    dropped_owned = _dropped_owned_targets(rec)
    single_casts = _unlimited_single_casts(rec)
    spell_sources = _spell_sources_damaged(rec)
    fallback_players = _fallback_players_damaged(rec)
    rests = _rest_destroyed(rec)
    zone_recipients = _card_zone_recipients(rec)
    basic_type_choices = _parked_basic_type_choices(rec)
    enchanted_watches = _untyped_enchanted_triggers(rec)
    attached_controllers = _attached_controllers_damaged(rec)
    target_players = _target_players_boards_as_yours(rec)
    paid_taps = _paid_taps_destroyed(rec)
    group_lines = _group_uncounterable_lines(rec)
    parity_sources = _sourceless_parity_damage(rec)
    self_damaged = _unaimed_self_damage(rec)
    opponent_blocks = _self_typed_opponent_blocks(rec)
    found = (
        parity_sources,
        self_damaged,
        opponent_blocks,
        group_lines,
        target_players,
        paid_taps,
        zone_recipients,
        basic_type_choices,
        enchanted_watches,
        rests,
        spell_sources,
        fallback_players,
        attached_controllers,
        single_casts,
        dropped_owned,
        milled_puts,
        dug_exiles,
        energy_damage,
        made_with_it,
        parked_copies,
        self_transforms,
        to_an_opponent,
        token_unlesses,
        escapes,
        keyword_ifs,
        flip_targets,
        flip_self_damages,
        restated_bites,
        mass_insteads,
        name_splits,
        reissues,
        sacrificed,
        moved_reveals,
        searchers,
        sweeps,
        split_flips,
        chosen_types,
        manifests,
        attacks,
        grants,
        power_returns,
        countered_exiles,
        pumps,
        splits,
        static_lines,
        keyword_pumps,
        paid_its,
        heroic_its,
        aura_pumps,
        aura_removals,
        moved_its,
        boons,
        bites,
        choices,
        beheld,
        two_zone_choices,
        draw_triggers,
        untargeted,
        per_opponent,
        each_opponents,
        starting_taps,
        double_teams,
        conjures,
        opponent_options,
        player_pumps,
        die_counters,
        typed_adds,
    )
    if not any(found):
        return rec
    memo: dict[int, object] = {}
    out = copy.deepcopy(rec, memo)
    for damage, dealt in energy_damage:
        target = memo[id(damage)]
        assert isinstance(target, dict)
        target["amount"] = {"type": "Fixed", "value": dealt}
        target["target"] = {"type": "ParentTarget"}
    for repl, parity in parity_sources:
        target = memo[id(repl)]
        assert isinstance(target, dict)
        target["damage_source_filter"] = _parity_filter([], "You", parity)
    for repl in self_damaged:
        target = memo[id(repl)]
        assert isinstance(target, dict)
        target["valid_card"] = {"type": "SelfRef"}
    for static, parity in opponent_blocks:
        target = memo[id(static)]
        assert isinstance(target, dict)
        target["affected"] = _parity_filter(["Creature"], "Opponent", parity)
    for static, group in group_lines:
        target = memo[id(static)]
        assert isinstance(target, dict)
        target["affected"] = group
    for arm in target_players:
        target = memo[id(arm)]
        assert isinstance(target, dict)
        target["controller"] = "TargetPlayer"
    for filt, whose in paid_taps:
        target = memo[id(filt)]
        assert isinstance(target, dict)
        target["controller"] = whose
    for effect, read in zone_recipients:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = _power_damage_filter(read)
    for body, kind in basic_type_choices:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = {
            "type": "TargetOnly",
            "target": {
                "type": "Typed",
                "type_filters": [kind],
                "controller": None,
                "properties": [],
            },
        }
        target["target_choice_timing"] = "Resolution"
    for trig, kind in enchanted_watches:
        target = memo[id(trig)]
        assert isinstance(target, dict)
        target["valid_card"] = {
            "type": "Typed",
            "type_filters": [kind],
            "controller": None,
            "properties": [{"type": "EnchantedBy"}],
        }
    for effect, kind in rests:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        tracked = target["target"]
        target["type"] = "DestroyAll"
        target["target"] = {
            "type": "Typed",
            "type_filters": [kind],
            "controller": None,
            "properties": [
                {"type": "Not", "prop": {"type": "InTrackedSet", "id": tracked["id"]}}
            ],
        }
    for effect in spell_sources:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "ParentTargetController"}
    for effect in fallback_players:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "ParentTargetController"}
    for effect in attached_controllers:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "TriggeringPlayer"}
    for trig in token_unlesses:
        target = memo[id(trig)]
        assert isinstance(target, dict)
        del target["unless_pay"]
    for back in to_an_opponent:
        target = memo[id(back)]
        assert isinstance(target, dict)
        target["enters_under"] = "Opponent"
    for body, read in self_transforms:
        target = memo[id(body)]
        assert isinstance(target, dict)
        condition = None if read.dealt is None else _dealt_this_turn(read.dealt)
        target["effect"]["target"] = {"type": "SelfRef"}
        target["condition"] = condition
        target["sub_ability"] = _transformed_return(condition)
    for effect in dug_exiles:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "TrackedSet", "id": 0}
    for effect in single_casts:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["driver"] = copy.deepcopy(_ONE_CAST)
    for filt in dropped_owned:
        target = memo[id(filt)]
        assert isinstance(target, dict)
        target["properties"] = [
            *(target.get("properties") or ()),
            copy.deepcopy(_OWNED_BY_YOU),
        ]
    for effect in milled_puts:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = _among_the_milled(target["target"])
    for effect in made_with_it:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"]["controller"] = "You"
    for read in parked_copies:
        copies, exile, *on_copies = (
            memo[id(b)] for b in (read.copies, read.exile, *read.grants)
        )
        assert isinstance(copies, dict)
        assert isinstance(exile, dict)
        _write_parked_copies(copies, cast("list[dict]", on_copies), exile)
    for sub in keyword_ifs:
        target = memo[id(sub)]
        assert isinstance(target, dict)
        keyword = target["condition"]["keyword"]
        target["condition"] = {
            "type": "TargetMatchesFilter",
            "filter": {
                "type": "Typed",
                "type_filters": [],
                "controller": None,
                "properties": [{"type": "WithKeyword", "value": keyword}],
            },
            "use_lki": False,
        }
    for flip in flip_targets:
        target = memo[id(flip)]
        assert isinstance(target, dict)
        for index, arm in enumerate(FLIP_OUTCOME_FIELDS):
            target[arm]["effect"]["target"] = {
                "type": "ParentTargetSlot",
                "index": index,
            }
    for composite, index in name_splits:
        target = memo[id(composite)]
        assert isinstance(target, dict)
        rest = target["costs"].pop(index + 1)
        for prop in target["costs"][index]["filter"]["properties"]:
            if prop.get("type") == "Named":
                prop["name"] = f"{prop['name']}, {rest['description']}".lower()
                break
    for replaced, instead in mass_insteads:
        target = memo[id(instead)]
        assert isinstance(target, dict)
        target["type"] = replaced["type"]
        target["target"] = copy.deepcopy(replaced["target"])
    for damage in flip_self_damages:
        target = memo[id(damage)]
        assert isinstance(target, dict)
        target["target"] = {"type": "SelfRef"}
        del target["damage_source"]
    for body, sub in restated_bites:
        instead = memo[id(sub)]
        assert isinstance(instead, dict)
        instead["effect"]["target"] = copy.deepcopy(body["effect"]["target"])
        instead["effect"]["damage_source"] = "Target"
    for body in sweeps:
        target = memo[id(body)]
        assert isinstance(target, dict)
        effect = target["effect"]
        target["effect"] = {
            "type": "DamageAll",
            "amount": effect["amount"],
            "target": copy.deepcopy(_EACH_CREATURE),
            "damage_source": effect["damage_source"],
        }
    for body in split_flips:
        target = memo[id(body)]
        assert isinstance(target, dict)
        second = target["sub_ability"]
        target["effect"]["lose_effect"] = second["effect"]["lose_effect"]
        target["sub_ability"] = second.get("sub_ability")
    for body, types in chosen_types:
        target = memo[id(body)]
        assert isinstance(target, dict)
        swept = target["sub_ability"]["effect"]
        swept["target"] = {
            "type": "Or",
            "filters": [
                {
                    "type": "Typed",
                    "type_filters": [t],
                    "controller": None,
                    "properties": [],
                }
                for t in types
            ],
        }
    for body in manifests:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["sub_ability"]["player_scope"] = {"type": "ParentObjectTargetController"}
    for trig, kind in attacks:
        target = memo[id(trig)]
        assert isinstance(target, dict)
        target["mode"] = "YouAttack"
        target["valid_card"] = {
            "type": "Typed",
            "type_filters": ["Creature"],
            "controller": None,
            "properties": [{"type": "HasAttachment", "kind": kind}],
        }
    for filt in power_returns:
        target = memo[id(filt)]
        assert isinstance(target, dict)
        target["properties"] = [
            *target.get("properties", []),
            copy.deepcopy(_LESS_POWER_THAN_SOURCE),
        ]
    for sub in countered_exiles:
        target = memo[id(sub)]
        assert isinstance(target, dict)
        target["origin"] = None
    for body, typed in (*die_counters, *typed_adds):
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = typed
    for body, who in player_pumps:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"]["target"] = _target_filter(who)
        if who.up_to:
            target["multi_target"] = {"min": 0, "max": {"type": "Fixed", "value": 1}}
    for body, typed, up_to in pumps:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = typed
        target["duration"] = "UntilEndOfTurn"
        if up_to:
            target["multi_target"] = {"min": 0, "max": {"type": "Fixed", "value": 1}}
    for body in keyword_pumps:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["duration"] = "UntilEndOfTurn"
    for effect in (*paid_its, *heroic_its, *moved_its):
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "SelfRef"}
    for body in aura_removals:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"]["target"] = copy.deepcopy(_ENCHANTED_CREATURE)
        target["condition"] = _revealed_card_check(target.get("condition"))
    for effect in aura_pumps:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = copy.deepcopy(_ENCHANTED_CREATURE)
    for body, split in splits:
        target = memo[id(body)]
        assert isinstance(target, dict)
        _place_split(target, split)
    for body in boons:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = _creature_spell_boon(target["effect"])
    for body, read in bites:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"]["target"] = _power_damage_filter(read)
        target["effect"]["damage_source"] = "Target"
        if read.up_to and not target.get("multi_target"):
            target["multi_target"] = {"min": 0, "max": {"type": "Fixed", "value": 1}}
    for body, typed in choices:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = typed
        target["target_choice_timing"] = "Resolution"
    for body in untargeted:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["target_choice_timing"] = "Resolution"
    for body in per_opponent:
        target = memo[id(body)]
        assert isinstance(target, dict)
        sub = target["sub_ability"]
        target["effect"] = sub["effect"]
        target["effect"]["target"]["controller"] = "TargetPlayer"
        target["sub_ability"] = sub.get("sub_ability")
        target["multi_target"] = copy.deepcopy(_UP_TO_ONE_PER_OPPONENT)
    for arm in each_opponents:
        target = memo[id(arm)]
        assert isinstance(target, dict)
        target["controller"] = "Opponent"
    for effect in beheld:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target"] = {"type": "CostPaidObject"}
    for effect in two_zone_choices:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["additional_zones"] = ["Battlefield"]
    for trig, subtype in draw_triggers:
        target = memo[id(trig)]
        assert isinstance(target, dict)
        target["mode"] = "Drawn"
        target["valid_target"] = {"type": "Controller"}
        target["valid_card"] = {
            "type": "Typed",
            "type_filters": [{"Subtype": subtype}],
            "controller": None,
            "properties": [],
        }
    for repl in starting_taps:
        target = memo[id(repl)]
        assert isinstance(target, dict)
        target["condition"] = {"type": "WasStartingPlayer", "controller": "You"}
    for trig in double_teams:
        target = memo[id(trig)]
        assert isinstance(target, dict)
        target["execute"]["effect"] = copy.deepcopy(_CONJURE_OWN_DUPLICATE)
        target["constraint"] = {"type": "OncePerGame"}
    for body, typed, discards in conjures:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["effect"] = typed
        if discards:
            target["sub_ability"] = _then_discards(discards, target.get("sub_ability"))
    for effect, zone in moved_reveals:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["kept_destination"] = zone
    for effect, group in searchers:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["target_player"] = {"type": "DeclaredPlayer", "group": group}
    for effect in opponent_options:
        target = memo[id(effect)]
        assert isinstance(target, dict)
        target["owner"] = {"type": "OriginalController"}
    for body, condition in sacrificed:
        target = memo[id(body)]
        assert isinstance(target, dict)
        target["condition"] = condition
    for bodies_ in reissues:
        head, before, reissue = (memo[id(b)] for b in bodies_)
        assert isinstance(head, dict)
        assert isinstance(before, dict)
        assert isinstance(reissue, dict)
        _as_instead(head, before, reissue)
    if static_lines:
        out["static_abilities"] = [
            *(out.get("static_abilities") or ()),
            *(static for _body, static in static_lines),
        ]
    if escapes:
        parked = {id(memo[id(body)]) for body, _read in escapes}
        out["abilities"] = [
            b for b in out.get("abilities") or () if id(b) not in parked
        ]
        out["replacements"] = [
            *(out.get("replacements") or ()),
            *(_escape_replacement(read) for _body, read in escapes),
        ]
        out["triggers"] = [
            *(out.get("triggers") or ()),
            *(_escape_trigger(read) for _body, read in escapes),
        ]
    if grants:
        parked = {id(memo[id(body)]) for body, _static in grants}
        out["abilities"] = [
            b for b in out.get("abilities") or () if id(b) not in parked
        ]
        out["static_abilities"] = [
            *(out.get("static_abilities") or ()),
            *(static for _body, static in grants),
        ]
    return out
