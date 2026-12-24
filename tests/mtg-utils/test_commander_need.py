"""The commander-need read (``_analysis.commander_need``): what a commander's
own text asks the deck for, and whether a card supplies it. Real cards via the
testkit (ADR-0056); the needs are read off the commander's concept trees."""

from functools import partial

from mtg_utils._analysis.commander_need import (
    REANIMATION_MV,
    Need,
    card_type_count,
    commander_needs,
    need_predicate,
    needs_met,
    satisfies,
)
from mtg_utils.testkit import test_card, test_card_ir  # noqa: F401  (snapshot usage)


def _needs(name: str) -> tuple[Need, ...]:
    return commander_needs([test_card(name)])


def _labels(needs) -> set[str]:
    return {n.label for n in needs}


def test_winter_reads_the_delirium_condition():
    # "four or more card types among them" is a QuantityComparison over the
    # graveyard's DistinctCardTypes: the need is a two-type card or a self-mill.
    needs = _needs("Winter, Cynical Opportunist")
    labels = _labels(needs)
    assert "card types in your graveyard" in labels
    cond = next(n for n in needs if n.label == "card types in your graveyard")
    assert cond.kind == "condition"
    # A battle whose back face is a creature adds two types; an instant one.
    assert card_type_count(test_card("Invasion of Ixalan // Belligerent Regisaur")) == 2
    assert satisfies(test_card("Invasion of Ixalan // Belligerent Regisaur"), cond)
    assert satisfies(test_card("Millikin"), cond)  # an artifact creature that mills
    assert not satisfies(test_card("Beast Within"), cond)
    # Winter mills on attack: more mill is redundancy of her own effect.
    assert "mill like the commander" in labels


def test_mirko_wants_surveil_outlets():
    needs = _needs("Mirko, Obsessive Theorist")
    surveil = next(n for n in needs if n.label == "surveil outlets")
    assert surveil.kind == "event"
    assert satisfies(test_card("Curate"), surveil)
    assert not satisfies(test_card("Buried Alive"), surveil)


def test_killian_wants_auras_and_enchantments():
    needs = _needs("Killian, Decisive Mentor")
    labels = _labels(needs)
    assert "attachments" in labels  # creatures enchanted by an Aura you control attack
    fits = need_predicate(needs)
    assert fits(test_card("Ethereal Armor"))
    assert not fits(test_card("Adeline, Resplendent Cathar"))


def test_zurgo_wants_token_makers_and_their_consumers():
    needs = _needs("Zurgo Stormrender")
    labels = _labels(needs)
    assert "creatures that leaves" in labels  # a creature token you control leaves
    assert "token maker Warrior like the commander" in labels
    met = needs_met(test_card("Raise the Alarm"), needs)
    assert any(n.kind == "event" for n in met)
    assert not needs_met(test_card("Counterspell"), needs)


def test_every_token_kind_the_commander_makes_feeds_the_consumers_need():
    # Clavileño makes Vampire tokens and Demon tokens: the one "token maker
    # consumers" need carries both kinds' payoffs (it used to keep whichever
    # kind the process's hash order put first, so the plan line moved between
    # runs).
    needs = _needs("Clavileño, First of the Blessed")
    consumers = next(n for n in needs if n.label == "token maker consumers")
    assert consumers.idents == {"type_matters|you|Vampire", "type_matters|you|Demon"}
    labels = [n.label for n in needs]
    assert labels.index("token maker Demon like the commander") < labels.index(
        "token maker Vampire like the commander"
    )


def test_rootha_wants_big_instants_and_sorceries():
    # Rootha's token is an X/X where X is the greatest mana value among the
    # instant and sorcery spells cast this turn: the need is a big spell. An X
    # spell counts (CR 202.3e: X is the number chosen on the stack).
    needs = _needs("Rootha, Mastering the Moment")
    big = next(n for n in needs if n.label == "instant or sorcery spells at 5+ mana")
    assert satisfies(test_card("Blasphemous Act"), big)
    assert satisfies(test_card("Crackle with Power"), big)
    assert not satisfies(test_card("Opt"), big)
    assert not satisfies(test_card("Ulamog, the Ceaseless Hunger"), big)
    # One instant or sorcery a turn is enough for the trigger: no cheap-spells need.
    assert "cheap spells" not in _labels(needs)


def test_zhulodok_wants_colorless_spells_at_seven_or_more():
    # A static ability's affected filter: colorless (ColorCount 0, CR 105.2c)
    # spells with mana value 7 or greater.
    needs = _needs("Zhulodok, Void Gorger")
    big = next(n for n in needs if n.label == "colorless spells at 7+ mana")
    assert satisfies(test_card("Ulamog, the Ceaseless Hunger"), big)
    assert not satisfies(test_card("Sol Ring"), big)  # mana value 1
    assert not satisfies(test_card("Blasphemous Act"), big)  # red


def test_a_commander_granting_every_creature_type_wants_typal_payoffs():
    """Omo, Queen of Vesuva's statics make permanents every creature type
    (``AddAllCreatureTypes``): the deck wants the payoffs those types unlock
    — a choose-a-type card (Roaming Throne, Coat of Arms), a tribal reference
    (Galerider Sliver's Slivers) — not plain ramp. Under such a commander every
    tribe is one the deck fields (``grants_all_creature_types``, which
    Maskwood Nexus's static also is); Bello grants no types."""
    from mtg_utils._analysis.commander_need import grants_all_creature_types

    label = "payoffs for the creature types the commander grants"
    need = _need("Omo, Queen of Vesuva", label)
    for name in ("Roaming Throne", "Galerider Sliver", "Coat of Arms"):
        assert satisfies(test_card(name), need), name
    assert not satisfies(test_card("Cultivate"), need)
    assert label not in _labels(_needs("Bello, Bard of the Brambles"))
    assert grants_all_creature_types(test_card("Omo, Queen of Vesuva"))
    assert grants_all_creature_types(test_card("Maskwood Nexus"))
    assert not grants_all_creature_types(test_card("Cultivate"))


def test_a_token_making_commander_wants_sacrifice_outlets_on_their_own():
    """Clavileño makes Demons and Vampires; beside the bundled consumers need
    (broad in most pools) the deck wants sacrifice outlets as a need of their
    own, so Village Rites is kept over Esper Sentinel (Blood Rites,
    2026-11-02)."""
    need = _need(
        "Clavileño, First of the Blessed",
        "sacrifice outlets for the commander's tokens",
    )
    assert satisfies(test_card("Village Rites"), need)
    assert satisfies(test_card("Viscera Seer"), need)
    assert not satisfies(test_card("Esper Sentinel"), need)
    # Ghave's own text sacrifices; Anikthea's and Teval's tokens are the
    # plan, so neither wants an outlet for them.
    outlets = "sacrifice outlets for the commander's tokens"
    assert outlets in _labels(_needs("Ghave, Guru of Spores"))
    assert outlets not in _labels(_needs("Anikthea, Hand of Erebos"))
    assert outlets not in _labels(_needs("Teval, the Balanced Scale"))


def test_a_tribal_commander_wants_its_tribes_payoffs():
    """Hakbal names his Merfolk: the deck wants Merfolk payoffs — a lord
    (Merfolk Mistbinder), a choose-a-type card (Vanquisher's Banner) — which
    a tribe slot's upgrade then keeps over a plain member (Triton Shorestalker,
    Explorers of the Deep 2026-11-02). ``typal_payoff_for`` is the one read:
    Icon of Ancestry pays off Slivers, Cultivate nothing."""
    from mtg_utils._analysis.commander_need import typal_payoff_for

    need = _need(
        "Hakbal of the Surging Soul", "payoffs for the commander's Merfolk tribe"
    )
    for name in ("Merfolk Mistbinder", "Vanquisher's Banner"):
        assert satisfies(test_card(name), need), name
    assert not satisfies(test_card("Triton Shorestalker"), need)
    assert typal_payoff_for(test_card("Icon of Ancestry"), {"sliver"})
    assert not typal_payoff_for(test_card("Cultivate"), {"sliver"})
    assert not typal_payoff_for(test_card("Icon of Ancestry"), set())
    # A reference beside no payoff key is a rider: Drover of the Mighty's
    # Dinosaur bonus on a mana dork pays no Dinosaur off (Veloci-Ramp-Tor).
    assert not typal_payoff_for(test_card("Drover of the Mighty"), {"dinosaur"})
    assert typal_payoff_for(test_card("Galerider Sliver"), {"sliver"})


def test_bello_wants_big_non_equipment_artifacts_and_non_aura_enchantments():
    # A static ability's affected filter with a mana-value floor and negated
    # subtypes: "each non-Equipment artifact and non-Aura enchantment you
    # control with mana value 4 or greater is a 4/4 Elemental creature".
    needs = _needs("Bello, Bard of the Brambles")
    big = next(
        n for n in needs if n.label == "artifact or enchantment spells at 4+ mana"
    )
    assert satisfies(test_card("The Great Henge"), big)
    assert not satisfies(test_card("Batterskull"), big)  # an Equipment
    assert not satisfies(test_card("Sol Ring"), big)  # mana value 1
    # The ``animate_makers`` ident's read of the same text drops the negations
    # (its subject is ``Artifact>=4``): it is skipped, so an Equipment at four
    # mana supplies nothing of Bello's.
    assert "noncreature artifact at 4+ mana" not in _labels(needs)
    assert not any(
        "4+ mana" in need.label
        for need in needs_met(test_card("Hammer of Nazahn"), needs)
    )
    # The static makes those permanents 4/4 creatures with haste and a combat
    # damage trigger: the deck wants support for the attackers — anthems, team
    # protection, evasion grants — which Panharmonicon and Mystic Forge are
    # not. Zhulodok's cascade grant animates nothing, no such need.
    support = _need(
        "Bello, Bard of the Brambles", "support for the attackers the commander makes"
    )
    assert support.kind == "event"
    for name in ("Asceticism", "Glorious Sunrise", "Sight of the Scalelords"):
        assert satisfies(test_card(name), support), name
    for name in ("Panharmonicon", "Mystic Forge", "Hammer of Nazahn"):
        assert not satisfies(test_card(name), support), name  # gear helps one
    assert "support for the attackers the commander makes" not in _labels(
        _needs("Zhulodok, Void Gorger")
    )


def test_a_keyword_lord_wants_bodies_with_the_keyword():
    # Felothar lets defenders attack: the need is a creature WITH defender,
    # read off the card's keyword list (no ``keyword_bodies`` lane serves
    # defender), not a big butt that happens to be popular (Abzan Armor's
    # guides add Stalwart Shield-Bearers and Wall of Souls; the tuner added
    # Gray Merchant of Asphodel, 2026-11-01).
    need = _need("Felothar the Steadfast", "defender bodies")
    assert satisfies(test_card("Stalwart Shield-Bearers"), need)
    assert satisfies(test_card("Wall of Souls"), need)
    assert not satisfies(test_card("Gray Merchant of Asphodel"), need)


def test_a_toughness_reading_commander_wants_high_toughness_not_a_butt():
    # Felothar assigns combat damage by toughness and Pantlaza discovers for
    # it: the need is a toughness of HIGH_TOUGHNESS or more. Wall of Souls (0/4)
    # and Ghalta, Primal Hunger (12/12) supply it; Snubhorn Sentry (0/3), a butt,
    # does not — "toughness over power" ranked it over Ghalta on the Dinosaur
    # page (2026-11-01).
    for commander in ("Felothar the Steadfast", "Pantlaza, Sun-Favored"):
        need = _need(commander, "high toughness")
        assert satisfies(test_card("Wall of Souls"), need)
        assert satisfies(test_card("Ghalta, Primal Hunger"), need)
        assert not satisfies(test_card("Snubhorn Sentry"), need)
        assert not satisfies(test_card("Lightning Bolt"), need)


def test_an_aura_commanders_voltron_need_is_auras_not_equipment():
    # Ellivere's Virtuous Roles are Auras and she draws per enchantment: her
    # voltron payoff asks for Auras (Rancor), never an Equipment (Basilisk
    # Collar) — Virtue and Valor's pages led with Hammer of Nazahn and Thran
    # Power Suit where the guides add Auras (2026-11-01).
    need = _need("Ellivere of the Wild Court", "voltron matters")
    assert satisfies(test_card("Rancor"), need)
    assert not satisfies(test_card("Basilisk Collar"), need)


def test_an_opponents_turn_drain_trigger_wants_makers_that_fire_on_their_turns():
    # Valgavoth: "whenever an opponent loses life for the first time during
    # each of their turns" (phase's OncePerOpponentPerTurn gate). The makers
    # are the ones watching what opponents do — Roiling Vortex (each upkeep),
    # Rug of Smothering (their spells), Razorkin Needlehead (their draws) — not
    # your own spells' riders (Guttersnipe) or your artifacts' (Reckless
    # Fireweaver), which Endless Punishment's tune added (2026-11-01).
    need = _need("Valgavoth, Harrower of Souls", "life loss on opponents' turns")
    for name in ("Roiling Vortex", "Rug of Smothering", "Razorkin Needlehead"):
        assert satisfies(test_card(name), need), name
    for name in ("Guttersnipe", "Reckless Fireweaver", "Lightning Bolt"):
        assert not satisfies(test_card(name), need), name
    assert "lifeloss makers" not in _labels(_needs("Valgavoth, Harrower of Souls"))
    # Watchers no lane key names, read off the trigger's own watched player:
    # Blood Seeker (a creature enters under an opponent's control), Harsh
    # Mentor (an opponent activates an ability), Stormfist Crusader (each
    # upkeep). Vito drains on your own life gain: not theirs.
    for name in ("Blood Seeker", "Harsh Mentor", "Stormfist Crusader"):
        assert satisfies(test_card(name), need), name
    # Not the card's own attack or cast, nor a sweeper's "any": the first
    # widening admitted them.
    for name in (
        "Vito, Thorn of the Dusk Rose",
        "Myr Battlesphere",
        "Crypt Ghast",
        "Toxic Deluge",
        "Sword of Fire and Ice",  # its own combat damage, your turn's work
    ):
        assert not satisfies(test_card(name), need), name


def test_an_energy_doubler_is_an_energy_maker_through_the_ledger():
    # Izzet Generatorium's "you get that many plus one {E} instead" is a phase
    # replacement_structure residue; the ledger row
    # ``energy_gain_replacement_parked`` (ADR-0048) serves energy_makers for it,
    # so Saheeli's energy-makers need counts it beside Aether Refinery.
    need = _need("Saheeli, Radiant Creator", "energy makers")
    assert satisfies(test_card("Izzet Generatorium"), need)
    assert satisfies(test_card("Aether Refinery"), need)


def test_an_artifact_token_payoff_wants_the_token_makers_not_every_artifact():
    # Gimbal counts "artifact tokens you control with different names": the
    # need is the artifact-token makers (Big Score's Treasure), and a mana
    # rock, an artifact but no token, supplies only the broad artifacts need.
    needs = _needs("Gimbal, Gremlin Prodigy")
    tokens = next(n for n in needs if n.label == "artifact token makers")
    assert satisfies(test_card("Big Score"), tokens)
    assert not satisfies(test_card("Fellwar Stone"), tokens)
    assert satisfies(
        test_card("Fellwar Stone"), _need("Gimbal, Gremlin Prodigy", "artifacts matter")
    )


def test_bumbleflower_wants_opponents_drawing_payoffs_and_makers():
    # "Target opponent draws a card" on every spell: the payoffs that watch
    # opponents draw, more cards that make them draw, and — "if this is the
    # second time this ability has resolved this turn" — cheap spells.
    needs = _needs("Ms. Bumbleflower")
    labels = _labels(needs)
    assert {
        "opponents drawing payoffs",
        "opponents draw like the commander",
        "cheap spells",
    } <= labels
    payoff = next(n for n in needs if n.label == "opponents drawing payoffs")
    assert satisfies(test_card("Smothering Tithe"), payoff)
    assert not satisfies(test_card("Counterspell"), payoff)
    makers = next(n for n in needs if n.label == "opponents draw like the commander")
    assert satisfies(test_card("Prosperity"), makers)


def test_an_activation_count_of_spells_is_one_cheap_spells_need():
    # Stella Lee: "whenever you cast your second spell each turn" and "activate
    # only if you've cast three or more spells this turn" are one need.
    needs = _needs("Stella Lee, Wild Card")
    assert [n.label for n in needs].count("cheap spells") == 1
    cheap = next(n for n in needs if n.label == "cheap spells")
    assert satisfies(test_card("Opt"), cheap)
    assert not satisfies(test_card("Blasphemous Act"), cheap)


def test_hazel_wants_token_makers_and_her_life_payment_is_no_resource():
    # "Tap X untapped tokens you control" and "copy target token you control":
    # tokens of any kind feed her. "Pay 2 life" is a cost she pays, not life
    # loss for drain payoffs to consume or to make more of.
    needs = _needs("Hazel of the Rootbloom")
    labels = _labels(needs)
    assert "token makers" in labels
    assert "lifeloss consumers" not in labels
    assert "lifeloss like the commander" not in labels
    tokens = next(n for n in needs if n.label == "token makers")
    assert satisfies(test_card("Raise the Alarm"), tokens)
    assert not satisfies(test_card("Counterspell"), tokens)


def test_a_commander_that_counts_its_own_counters_wants_them_grown():
    # Zimone's X spells cost less "for each +1/+1 counter on ~" (a CountersOn
    # operand scoped to the source) and she grows only herself: the deck wants
    # her counters grown and kept — proliferate, doublers, movers, the payoffs
    # that read a creature's counters — never a plain counter maker.
    needs = _needs("Zimone, Infinite Analyst")
    need = next(n for n in needs if n.label == "counters on the commander")
    assert need.kind == "resource"
    for name in ("Branching Evolution", "Evolution Sage", "The Ozolith"):
        assert satisfies(test_card(name), need), name
    assert not satisfies(test_card("Rampant Growth"), need)
    assert not satisfies(test_card("Beast Within"), need)


def test_a_commander_that_only_grows_itself_opens_no_counter_need():
    # Valgavoth's counter is a stat on himself and nothing of his counts it;
    # Mirko likewise: no counter payoff is asked for.
    for name in ("Valgavoth, Harrower of Souls", "Mirko, Obsessive Theorist"):
        labels = _labels(_needs(name))
        assert "counters on the commander" not in labels, name
        assert "plus one consumers" not in labels, name


def test_a_commander_that_grows_others_too_keeps_the_consumers_need():
    # Captain America puts a counter on "that Hero" AND on himself: the Heroes'
    # counters feed the deck's counter payoffs, so the self-grow skip never
    # applies to him.
    needs = _needs("Captain America, Team Leader")
    consumers = next(n for n in needs if n.label == "plus one consumers")
    assert satisfies(test_card("The Ozolith"), consumers) or satisfies(
        test_card("Herald of Secret Streams"), consumers
    )


def test_a_commander_with_abilities_wants_its_multipliers():
    """A trigger doubler or an ability copier of an ability the commander has (a
    copy of an ability is an ability, CR 707.10) and a clone of it supply the
    "multipliers of the commander" need, read against this commander; a copier
    of a kind it lacks, a ramp spell and the ``keep`` family (Sundial under
    Saheeli: the ``commander_keeps`` issue's own page) do not."""
    needs = _needs("Adeline, Resplendent Cathar")  # an attack trigger, no activation
    mult = next(n for n in needs if n.label == "multipliers of the commander")
    assert mult.kind == "payoff"
    assert satisfies(test_card("Strionic Resonator"), mult)
    assert satisfies(test_card("Spark Double"), mult)
    assert not satisfies(test_card("Rings of Brighthearth"), mult)  # activated only
    assert not satisfies(test_card("Rampant Growth"), mult)
    saheeli = _needs("Saheeli, Radiant Creator")
    keep = next(n for n in saheeli if n.label == "multipliers of the commander")
    assert not satisfies(test_card("Sundial of the Infinite"), keep)


def test_a_commanders_own_type_is_not_a_need():
    # Mirko is a Vampire Detective; his text names neither, so no tribe need.
    assert not any("Vampire" in n.label for n in _needs("Mirko, Obsessive Theorist"))


def test_graveyard_arrival_from_anywhere_is_a_fill_need_not_a_death():
    # "Whenever one or more land cards are put into your graveyard from anywhere"
    # (The Gitrog Monster): an arrival into the graveyard "from anywhere" is never
    # a leaves-the-battlefield ability (CR 603.6c), so the deck is asked for ways
    # to put land cards there — land sacrifice above all — not for creatures dying.
    needs = _needs("The Gitrog Monster")
    labels = _labels(needs)
    assert "Land cards reaching your graveyard" in labels
    assert "creatures that dies" not in labels
    fill = next(n for n in needs if n.label == "Land cards reaching your graveyard")
    assert {"land_sacrifice_makers", "mill_makers", "discard_makers"} <= fill.keys
    # A land subtype is a land too (Yuma's Deserts).
    yuma = _needs("Yuma, Proud Protector")
    desert = next(n for n in yuma if n.label == "Desert cards reaching your graveyard")
    assert "land_sacrifice_makers" in desert.keys
    assert "creatures that dies" not in _labels(yuma)
    # Creature cards reach the graveyard by dying too (Sefris).
    sefris = _needs("Sefris of the Hidden Ways")
    creatures = next(
        n for n in sefris if n.label == "Creature cards reaching your graveyard"
    )
    assert {"sacrifice_outlets", "mill_makers"} <= creatures.keys
    # An edict is read off its links, not the ``edict_makers`` key (below).
    assert "edict_makers" not in creatures.keys
    # A token is not a card (CR 108.2): token makers feed no card-arrival need.
    assert "token_maker" not in creatures.keys
    # The umbrella graveyard_makers key never tests a need (it made the need
    # 12% of the pool, never specific).
    assert "graveyard_makers" not in fill.keys


def test_a_creature_card_fill_need_reads_the_edicts_that_can_take_yours():
    """Sefris's "Creature cards reaching your graveyard" is fed by an edict only
    where its links can put a creature of YOURS into your graveyard: a
    sacrificed permanent goes to its owner's graveyard (CR 701.21a), so an
    edict only other players make fills theirs ("Target opponent sacrifices"
    — Cruel Edict; "each other player" — Grave Pact). An edict whose player
    may be you stays (Diabolic Edict, aimable at yourself: the owner's "keep
    own-target uses"), as does an each-player one (Fleshbag Marauder). An
    edict of lands alone (Feast of Worms, Argothian Wurm) or of an artifact or
    an enchantment alone (Molder Slug, Abzan Advantage) names no creature
    (the death family's own test, ``deaths.feeds``; G117)."""
    from mtg_utils._analysis.need_reads import edicts_your_cards

    fill = _need("Sefris of the Hidden Ways", "Creature cards reaching your graveyard")
    assert isinstance(fill.predicate, partial)
    assert fill.predicate.func is edicts_your_cards
    assert fill.predicate.keywords == {"types": ("Creature",)}
    for name in ("Diabolic Edict", "Fleshbag Marauder"):
        card = test_card(name)
        assert fill.predicate(card), name
        assert satisfies(card, fill), name
    for name in (
        "Cruel Edict",
        "Grave Pact",
        "Feast of Worms",
        "Argothian Wurm",
        "Molder Slug",
        "Abzan Advantage",
    ):
        assert not satisfies(test_card(name), fill), name


def test_a_fill_need_for_artifact_cards_reads_the_artifact_edicts_that_can_take_yours():
    """Gerrard, Weatherlight Hero returns "all artifact and creature cards in
    your graveyard that were put there from the battlefield this turn": his
    fill need names artifact cards too, and a sacrificed artifact goes to its
    owner's graveyard (CR 701.21a, 404.1). An edict of artifacts that can take
    yours ("At the beginning of each player's upkeep, that player sacrifices an
    artifact" — Molder Slug) supplies it, as a creature edict aimable at
    yourself does (Diabolic Edict); an edict of an enchantment (Abzan
    Advantage) or of lands (Feast of Worms), named by no type of the need, and
    an opponents-only one (Cruel Edict) do not. The artifact edict still
    supplies no need for creature cards alone (Sefris of the Hidden Ways:
    G117)."""
    from mtg_utils._analysis.need_reads import edicts_your_cards

    fill = _need(
        "Gerrard, Weatherlight Hero", "Artifact Creature cards reaching your graveyard"
    )
    assert isinstance(fill.predicate, partial)
    assert fill.predicate.func is edicts_your_cards
    assert fill.predicate.keywords == {"types": ("Artifact", "Creature")}
    for name in ("Molder Slug", "Diabolic Edict"):
        assert satisfies(test_card(name), fill), name
    for name in ("Abzan Advantage", "Feast of Worms", "Cruel Edict"):
        assert not satisfies(test_card(name), fill), name
    creatures = _need(
        "Sefris of the Hidden Ways", "Creature cards reaching your graveyard"
    )
    assert not satisfies(test_card("Molder Slug"), creatures)


def test_a_fill_need_asking_a_creature_in_every_arm_reads_no_artifact_edict():
    """Desdemona, Freedom's Edge names "target creature card in your graveyard
    that's an artifact or that has mana value 3 or less": both arms of the
    filter ask a creature card (an artifact creature in the first), so the
    edict arm reads the creature test alone (G117) and an artifact edict
    (Molder Slug) supplies nothing, where a creature edict aimable at yourself
    (Diabolic Edict) does. The arms are read by structure
    (``deaths._noncreature_arms``), not the filter's types flattened."""
    from mtg_utils._analysis.need_reads import edicts_your_cards

    fill = _need(
        "Desdemona, Freedom's Edge",
        "Artifact Creature Creature cards reaching your graveyard",
    )
    assert isinstance(fill.predicate, partial)
    assert fill.predicate.func is edicts_your_cards
    assert fill.predicate.keywords == {"types": ("Creature",)}
    assert satisfies(test_card("Diabolic Edict"), fill)
    assert not satisfies(test_card("Molder Slug"), fill)


def test_disa_reads_her_lhurgoyf_graveyard_need():
    # Phase leaves Disa's "Whenever a Lhurgoyf permanent card is put into your
    # graveyard from anywhere other than the battlefield" as an Unknown trigger
    # mode; ``misparsed_shapes`` rewrites it to the graveyard-arrival form.
    needs = _needs("Disa the Restless")
    assert "Lhurgoyf cards reaching your graveyard" in _labels(needs)
    need = next(n for n in needs if n.label == "Lhurgoyf cards reaching your graveyard")
    assert "mill_makers" in need.keys


def _need(name: str, label: str) -> Need:
    return next(n for n in _needs(name) if n.label == label)


def test_counter_payoffs_and_movers_consume_the_commanders_plus_one_counters():
    # Captain America puts +1/+1 counters on your Heroes and itself: a keyword
    # for each creature with a counter (Chocobo Knights; CR 122.1) and a mover
    # that keeps the counters a creature had as it left (The Ozolith; CR 122.8)
    # consume them, as a +1/+1 counter payoff does.
    consumers = _need("Captain America, Team Leader", "plus one consumers")
    assert satisfies(test_card("Chocobo Knights"), consumers)
    assert satisfies(test_card("The Ozolith"), consumers)
    assert satisfies(test_card("Bramblewood Paragon"), consumers)
    assert not satisfies(test_card("Raise the Alarm"), consumers)


def test_a_minus_counter_trigger_wants_minus_counters_not_plus_ones():
    # Auntie Ool's "Whenever one or more -1/-1 counters are put on a creature"
    # watches one counter kind (phase's ``counter_filter``): a +1/+1 counter
    # maker feeds it nothing; a -1/-1 counter card, a proliferate and a mover do
    # (CR 122.5: moving a counter puts it onto the second object — The Ozolith).
    needs = _needs("Auntie Ool, Cursewretch")
    assert "counter_added makers" not in _labels(needs)
    need = _need("Auntie Ool, Cursewretch", "-1/-1 counters put on creatures")
    assert satisfies(test_card("The Ozolith"), need)
    assert satisfies(test_card("Evolution Sage"), need)
    assert satisfies(test_card("Black Sun's Zenith"), need)
    assert not satisfies(test_card("Bramblewood Paragon"), need)
    assert not satisfies(test_card("Disfigure"), need)  # -2/-2, no counter


def test_a_token_copy_commander_feeds_the_token_payoffs():
    # Satya's attacking copy is a token (CR 111.1): a token payoff consumes it
    # (Junk Winder's "Whenever a token you control enters"; Anointed Procession).
    consumers = _need("Satya, Aetherflux Genius", "token copy consumers")
    assert satisfies(test_card("Junk Winder"), consumers)
    assert satisfies(test_card("Anointed Procession"), consumers)
    assert not satisfies(test_card("Counterspell"), consumers)


def test_a_parked_token_replacement_still_consumes_the_commanders_tokens():
    # Mirrormind Crown's "the first time you would create one or more tokens
    # each turn, you may instead create … copies of equipped creature" parks as
    # a residue; the ledger row ``token_creation_replacement_parked`` serves its
    # ``tokens_matter``, so Rootha's Elemental tokens feed it.
    consumers = _need("Rootha, Mastering the Moment", "token maker consumers")
    assert satisfies(test_card("Mirrormind Crown"), consumers)


def test_proliferate_makes_energy_for_an_energy_commander():
    # Energy is a counter on a player (CR 107.14) and a proliferate gives a
    # player that has a counter one more of it (CR 701.34a).
    makers = _need("Satya, Aetherflux Genius", "energy makers")
    assert satisfies(test_card("Metastatic Evangel"), makers)
    assert satisfies(test_card("Evolution Sage"), makers)
    assert not satisfies(test_card("Grizzly Bears"), makers)


def test_a_planeswalker_commander_wants_proliferate_for_its_loyalty():
    # A planeswalker's loyalty is its loyalty counters (CR 306.5c).
    loyalty = _need("Quintorius, History Chaser", "loyalty on the commander")
    assert loyalty.kind == "resource"
    assert satisfies(test_card("Patrolling Peacemaker"), loyalty)
    labels = _labels(_needs("Captain America, Team Leader"))
    assert "loyalty on the commander" not in labels


def test_an_enchantment_entering_commander_wants_more_of_its_trigger():
    # Killian's "Whenever an enchantment you control enters": the cards with the
    # same trigger do what it does (constellation, eerie); an Aura without one
    # supplies the enchantment, not the trigger.
    need = _need(
        "Killian, Decisive Mentor", "entering enchantment payoffs like the commander"
    )
    assert need.kind == "redundancy"
    for name in (
        "Grim Guardian",
        "Ondu Spiritdancer",
        "Slumbering Keepguard",
        "Victor, Valgavoth's Seneschal",
    ):
        assert satisfies(test_card(name), need), name
    assert not satisfies(test_card("Ethereal Armor"), need)
    # A cast trigger is another event (Sythis's "Whenever you cast an
    # enchantment spell").
    assert not satisfies(test_card("Sythis, Harvest's Hand"), need)


def test_a_check_of_the_cast_spells_power_wants_big_creatures():
    # Eshki's "If that spell's power is 4 or greater, draw a card. If that
    # spell's power is 6 or greater, ~ deals damage …" (phase reads "that
    # spell" as the cast trigger's CostPaidObject).
    labels = _labels(_needs("Eshki, Temur's Roar"))
    assert {"creature spells with power 4+", "creature spells with power 6+"} <= labels
    six = _need("Eshki, Temur's Roar", "creature spells with power 6+")
    assert satisfies(test_card("Maelstrom Wanderer"), six)
    assert not satisfies(test_card("Grizzly Bears"), six)


def test_a_land_sacrifice_commander_wants_land_recursion_not_creature_fodder():
    # Hearthhull sacrifices lands: a sacrificed land goes to your graveyard (CR
    # 701.21a), whence Life from the Loam and Crucible of Worlds return it. Its
    # "Whenever you sacrifice a land" asks for no creature fodder.
    needs = _needs("Hearthhull, the Worldseed")
    consumers = _need("Hearthhull, the Worldseed", "land sacrifice consumers")
    assert satisfies(test_card("Life from the Loam"), consumers)
    assert satisfies(test_card("Crucible of Worlds"), consumers)
    # And the extra land drops that replay them, turn after turn: Oracle of
    # Mul Daya and Azusa, not Explore's one turn.
    assert satisfies(test_card("Oracle of Mul Daya"), consumers)
    assert satisfies(test_card("Azusa, Lost but Seeking"), consumers)
    assert not satisfies(test_card("Explore"), consumers)
    assert "creatures that sacrificed" not in _labels(needs)
    # Dina sacrifices creatures: her need keeps the token fodder.
    dina = _need("Dina, Essence Brewer", "creatures that sacrificed")
    assert "token_maker" in dina.keys


def test_a_nontoken_sacrifice_trigger_is_not_fed_by_token_makers():
    # Ashling's "Whenever you sacrifice a nontoken Elemental": a token is no
    # nontoken creature, so the outlets feed it and the token makers do not.
    need = _need("Ashling, the Limitless", "creatures that sacrificed")
    assert not need.keys & {"token_maker", "mass_token_makers"}
    assert satisfies(test_card("Viscera Seer"), need)
    assert not satisfies(test_card("Raise the Alarm"), need)


def test_a_commanders_own_combat_damage_trigger_wants_grants_to_it():
    # "Whenever Sidar Jabari deals combat damage to a player": the grants that
    # reach the commander feed it — a commander grant (Sword Coast Sailor's
    # can't be blocked, Flaming Fist's double strike: CR 702.4b, it deals combat
    # damage in both steps), a target grant (Duelist's Heritage). Another
    # creature's own flying does not.
    labels = _labels(_needs("Sidar Jabari of Zhalfir"))
    assert "evasion for your attackers" not in labels
    need = _need(
        "Sidar Jabari of Zhalfir", "evasion and double strike for the commander"
    )
    for name in ("Sword Coast Sailor", "Flaming Fist", "Duelist's Heritage"):
        assert satisfies(test_card(name), need), name
    assert not satisfies(test_card("Serra Angel"), need)
    # A trigger on any of your creatures keeps the attackers' evasion need.
    assert "evasion for your attackers" in _labels(_needs("Olivia, Opulent Outlaw"))


def test_an_effect_scaled_by_the_sacrificed_creatures_power_wants_cheap_big_bodies():
    # Dina's "{2}, {T}, Sacrifice another creature: You gain X life and put X
    # +1/+1 counters on target creature you control, where X is the sacrificed
    # creature's power" (phase: ``Power`` of ``CostPaidObject`` under a
    # creature-sacrifice cost). Kalakscion, Hunger Tyrant is a vanilla 7/2 for
    # three; Jumbo Cactuar's printed power is 1.
    need = _need(
        "Dina, Essence Brewer",
        "sacrifice fodder with power 5+ at mana value 4 or less",
    )
    assert satisfies(test_card("Kalakscion, Hunger Tyrant"), need)
    assert not satisfies(test_card("Jumbo Cactuar"), need)
    assert not satisfies(test_card("Grizzly Bears"), need)
    # A cast trigger's check of the spell's power is not a sacrifice (Eshki).
    labels = _labels(_needs("Eshki, Temur's Roar"))
    assert not any("sacrifice fodder" in label for label in labels)


def test_a_graveyard_to_battlefield_effect_wants_big_permanents_to_return():
    """Winter's end step puts a permanent card from her graveyard onto the
    battlefield: the payload is a permanent at ``REANIMATION_MV`` or more, what
    the deck mills and returns for — Hornet Queen and Hoarding Broodlord, not
    Buried Alive (a sorcery) nor Ishkanah, Grafwidow (five mana, cast)."""
    payload = _need(
        "Winter, Cynical Opportunist",
        f"permanent cards worth returning at {REANIMATION_MV}+ mana",
    )
    assert payload.kind == "payoff"
    assert satisfies(test_card("Hornet Queen"), payload)
    assert satisfies(test_card("Hoarding Broodlord"), payload)
    assert not satisfies(test_card("Buried Alive"), payload)
    assert not satisfies(test_card("Ishkanah, Grafwidow"), payload)
    # Teval returns a land card; Meren sizes the card by her experience; Sidar
    # Jabari returns a Knight, the tribe's page.
    for name in (
        "Teval, the Balanced Scale",
        "Meren of Clan Nel Toth",
        "Sidar Jabari of Zhalfir",
    ):
        assert not any("worth returning" in label for label in _labels(_needs(name)))


def test_a_token_effect_that_favours_one_kind_wants_makers_of_that_kind():
    """ "If that token is a Squirrel, instead create two": Hazel asks for
    Squirrel token makers beside the token makers of any kind her copy asks
    for — Squirrel Nest and Deep Forest Hermit, not Raise the Alarm nor Fanatic
    of Rhonas, whose eternalize copies itself."""
    squirrels = _need("Hazel of the Rootbloom", "Squirrel token makers")
    assert satisfies(test_card("Squirrel Nest"), squirrels)
    assert satisfies(test_card("Deep Forest Hermit"), squirrels)
    assert not satisfies(test_card("Raise the Alarm"), squirrels)
    assert not satisfies(test_card("Fanatic of Rhonas"), squirrels)


def test_a_commander_that_takes_a_typed_card_from_its_graveyard_wants_it_put_there():
    """Anikthea exiles a non-Aura enchantment card from her graveyard: the deck
    wants enchantments reaching it — self-mill and discard (Stitcher's
    Supplier, Geier Reach Sanitarium), not a counterspell. Winter takes "any
    number of cards": untyped, nothing beyond her delirium condition."""
    fill = _need(
        "Anikthea, Hand of Erebos", "Enchantment cards reaching your graveyard"
    )
    assert fill.kind == "event"
    assert satisfies(test_card("Stitcher's Supplier"), fill)
    assert satisfies(test_card("Geier Reach Sanitarium"), fill)
    assert not satisfies(test_card("Counterspell"), fill)
    assert not any(
        "reaching your graveyard" in label
        for label in _labels(_needs("Winter, Cynical Opportunist"))
    )


def test_a_mana_value_floor_need_is_never_broad():
    """Bello's artifacts and enchantments at 4+ mana are a tenth of a Gruul pool
    — over the broad line, yet the plan's own top end: read off his filter, the
    need is specific by construction. An umbrella need over the line is broad."""
    from mtg_utils._analysis.commander_need import is_broad

    big = _need(
        "Bello, Bard of the Brambles", "artifact or enchantment spells at 4+ mana"
    )
    assert big.mana_floor == 4
    assert not is_broad(big, 0.105)
    every = Need(
        "payoff",
        "enchantments matter",
        "x",
        types=frozenset({frozenset({"enchantment"})}),
    )
    assert is_broad(every, 0.125)
    assert not is_broad(every, 0.05)


def test_mirko_states_its_own_size_line():
    # "with power less than Mirko's" bounds the card, so no payload need; Winter's
    # unbounded reanimation still reads one.
    assert not any(
        "worth returning" in n.label for n in _needs("Mirko, Obsessive Theorist")
    )
    assert any(
        "worth returning" in n.label for n in _needs("Winter, Cynical Opportunist")
    )


def test_a_payoff_with_no_maker_lane_is_its_own_redundancy():
    """Teval's "whenever one or more cards leave your graveyard" has no maker
    lane behind it: the cards that do what he does carry the same key
    (``graveyard_leave_matters``) — Desecrated Tomb, Tormod, the Desecrator —
    not a reanimation spell, which makes cards leave but is the event's maker
    (the "cards leaving your graveyard" need's own)."""
    redundancy = _need(
        "Teval, the Balanced Scale", "graveyard leave payoffs like the commander"
    )
    assert redundancy.kind == "redundancy"
    assert satisfies(test_card("Desecrated Tomb"), redundancy)
    assert satisfies(test_card("Tormod, the Desecrator"), redundancy)
    assert not satisfies(test_card("Reanimate"), redundancy)


def test_a_counter_commanders_consumers_include_the_doublers_and_proliferators():
    """Bright-Palm places +1/+1 counters: Doubling Season doubles them,
    Evolution Sage proliferates them, Hardened Scales adds one more — the adds
    every counters guide makes, all consumers of what he places."""
    consumers = _need("Bright-Palm, Soul Awakener", "plus one consumers")
    for name in ("Doubling Season", "Evolution Sage", "Hardened Scales", "The Ozolith"):
        assert satisfies(test_card(name), consumers), name
    assert not satisfies(test_card("Counterspell"), consumers)


def test_a_commander_placing_charge_counters_wants_their_spenders():
    """Inspirit, Flagship Vessel puts "two charge counters on up to one other
    target artifact" each combat (CR 122.1): Titan Forge and Golem Foundry
    remove charge counters to pay their abilities; a mana rock spends none
    (Counter Intelligence, 2026-11-02)."""
    need = _need("Inspirit, Flagship Vessel", "cards that spend charge counters")
    assert satisfies(test_card("Titan Forge"), need)
    assert satisfies(test_card("Golem Foundry"), need)
    assert not satisfies(test_card("Talisman of Creativity"), need)
    # "remove a counter", any kind: Inspirit's charge counters pay it too.
    assert satisfies(test_card("Gavel of the Righteous"), need)
    # And the cards that put more charge counters out, as Inspirit does.
    places = _need(
        "Inspirit, Flagship Vessel",
        "cards that put charge counters on other permanents",
    )
    assert satisfies(test_card("Coretapper"), places)
    assert not satisfies(test_card("Golem Foundry"), places)
    assert not satisfies(test_card("Talisman of Creativity"), places)


def test_a_commanders_own_lifelink_asks_for_no_lifegain_payoffs():
    """Olivia, Opulent Outlaw's only lifegain is her lifelink (CR 702.15b):
    one body's gain per hit is no lifegain plan, and her guides cut the
    lifegain payoffs (Most Wanted, 2026-11-02). Her Treasure needs stay."""
    labels = _labels(_needs("Olivia, Opulent Outlaw"))
    assert not any("lifegain" in label for label in labels)
    assert any("treasure" in label for label in labels)


def test_a_humans_entering_condition_wants_humans_and_their_makers():
    """Éowyn, Shieldmaiden makes her Knights "if another Human entered the
    battlefield under your control this turn": the Humans and the makers of
    Human tokens supply it (Riders of Rohan, 2026-11-02)."""
    need = _need("Éowyn, Shieldmaiden", "Human entering this turn")
    assert satisfies(test_card("Increasing Devotion"), need)
    assert satisfies(test_card("Champion of the Parish"), need)
    assert not satisfies(test_card("Burnished Hart"), need)


def test_wither_and_infect_put_the_minus_counters_auntie_ool_watches():
    """Auntie Ool, Cursewretch draws "whenever one or more -1/-1 counters are
    put on a creature": wither's damage to a creature is -1/-1 counters
    (CR 702.80a), so Kulrath Knight supplies it (Blight Curse, 2026-11-02)."""
    need = _need("Auntie Ool, Cursewretch", "-1/-1 counters put on creatures")
    assert satisfies(test_card("Kulrath Knight"), need)
    assert not satisfies(test_card("Ashnod's Altar"), need)


def test_a_split_card_reaches_a_mana_value_floor_by_its_biggest_half():
    """A split or aftermath card is cast one half at a time (CR 709.3b):
    Commit // Memory casts at 4 or 6, never its combined 10 (CR 709.4)."""
    from mtg_utils._analysis.commander_need import _mana_value_reaches

    assert _mana_value_reaches(test_card("Commit // Memory"), 5)
    assert not _mana_value_reaches(test_card("Commit // Memory"), 7)
    assert not _mana_value_reaches(test_card("Fire // Ice"), 4)


def test_gimbal_counts_every_artifact_token_maker():
    """Gimbal counts "artifact tokens you control with different names": a
    Thopter maker and a token copy "except it's an artifact" (Feldon of the
    Third Path) supply it; a mana rock does not (Tinker Time, 2026-11-02)."""
    need = _need("Gimbal, Gremlin Prodigy", "artifact token makers")
    assert satisfies(test_card("Feldon of the Third Path"), need)
    assert satisfies(test_card("Whirler Rogue"), need)
    assert not satisfies(test_card("Mind Stone"), need)


def test_an_evasion_need_takes_only_evasive_keyword_grants():
    """Ellivere of the Wild Court draws when "an enchanted creature you
    control deals combat damage to a player": Zack Fair's granted
    indestructible lets nothing connect (Virtue and Valor, 2026-11-02)."""
    need = _need("Ellivere of the Wild Court", "evasion for your attackers")
    assert not satisfies(test_card("Zack Fair"), need)
    assert satisfies(test_card("Rogue's Passage"), need)


def test_a_count_of_permanents_with_time_counters_wants_their_makers():
    """Rose Tyler counts "each other permanent you control with a time counter
    on it": The Moment puts one on itself each upkeep (Timey Wimey,
    2026-11-02); vanishing enters with them (CR 702.63a)."""
    need = _need("Rose Tyler", "permanents with time counters")
    assert satisfies(test_card("The Moment"), need)
    assert satisfies(test_card("Aven Riftwatcher"), need)
    assert not satisfies(test_card("Martial Coup"), need)


def test_a_suspended_card_has_time_counters():
    """Rose Tyler counts "each suspended card you own" too. Suspend exiles the card
    "with N time counters on it" (CR 702.62a), X of them as well as a printed number,
    and time travel works on it there (CR 701.56a)."""
    need = _need("Rose Tyler", "permanents with time counters")
    assert satisfies(test_card("Aeon Chronicler"), need)
    assert satisfies(test_card("Detritivore"), need)


def test_an_artifact_sacrifice_spends_food():
    """A Food token is an artifact (CR 111.10b): Trading Post's "Sacrifice an
    artifact: Draw a card" spends Sam, Loyal Attendant's Foods; Village Rites
    sacrifices a creature (Food and Fellowship, 2026-11-02)."""
    need = _need("Sam, Loyal Attendant", "food consumers")
    assert satisfies(test_card("Trading Post"), need)
    assert not satisfies(test_card("Village Rites"), need)


def test_a_discount_on_your_own_spells_is_no_tax_on_opponents():
    """Artist's Talent's "Noncreature spells you cast cost {1} less" read as
    a tax and so as a drain on opponents' turns under Valgavoth, Harrower of
    Souls; Rampaging Ferocidon's ping on their creatures entering is one
    (Endless Punishment, 2026-11-02)."""
    need = _need("Valgavoth, Harrower of Souls", "life loss on opponents' turns")
    assert not satisfies(test_card("Artist's Talent"), need)
    assert satisfies(test_card("Rampaging Ferocidon"), need)


def test_a_graveyard_exile_feeds_cards_leaving_your_graveyard():
    """Quintorius, History Chaser makes a Spirit "whenever one or more cards
    leave your graveyard": Quintorius, Loremaster exiles one from your
    graveyard each end step (Lorehold Spirit, 2026-11-02)."""
    need = _need("Quintorius, History Chaser", "cards leaving your graveyard")
    assert satisfies(test_card("Quintorius, Loremaster"), need)
    assert not satisfies(test_card("Séance Board"), need)


def test_a_first_x_spell_trigger_wants_x_spells():
    """Zimone, Infinite Analyst grows on "your first spell with {X} in its
    mana cost each turn" (CR 107.3): Stonecoil Serpent is one, Badgermole
    Cub is not (Quandrix Unlimited, 2026-11-02)."""
    need = _need("Zimone, Infinite Analyst", "spells with {X}")
    assert satisfies(test_card("Stonecoil Serpent"), need)
    assert not satisfies(test_card("Badgermole Cub"), need)


def test_a_sacrifice_of_any_permanent_can_sacrifice_a_land():
    """Hearthhull, the Worldseed drains "whenever you sacrifice a land":
    God-Eternal Bontu's "sacrifice any number of other permanents" can pay
    with lands; Village Rites sacrifices a creature (World Shaper,
    2026-11-02)."""
    need = _need("Hearthhull, the Worldseed", "land_sacrifice makers")
    assert satisfies(test_card("God-Eternal Bontu"), need)
    assert not satisfies(test_card("Village Rites"), need)


def test_a_permanent_floor_reads_x_as_zero():
    """Bello, Bard of the Brambles animates artifacts "with mana value 4 or
    greater" on the battlefield, where X is 0 (CR 202.3e): Walking Ballista
    is none; Outpost Siege is (Animated Army, 2026-11-02)."""
    need = _need(
        "Bello, Bard of the Brambles", "artifact or enchantment spells at 4+ mana"
    )
    assert not satisfies(test_card("Walking Ballista"), need)
    assert satisfies(test_card("Outpost Siege"), need)


def test_blight_puts_the_minus_counters_auntie_ool_watches():
    """To blight N is to put N -1/-1 counters on a creature you control (CR
    701.68a): High Perfect Morcant's "each opponent blights 1" feeds Auntie
    Ool's trigger on any creature (Blight Curse, 2026-11-02)."""
    need = _need("Auntie Ool, Cursewretch", "-1/-1 counters put on creatures")
    assert satisfies(test_card("High Perfect Morcant"), need)


def test_a_land_sacrifice_trigger_is_an_event_need():
    """Hearthhull, the Worldseed drains "whenever you sacrifice a land": the
    land sacrificers feed it, a sacrifice of "another nonland permanent"
    does not (World Shaper, 2026-11-02)."""
    need = _need("Hearthhull, the Worldseed", "lands you sacrifice")
    assert satisfies(test_card("Sprouting Goblin"), need)
    assert not satisfies(test_card("Shadow, Mysterious Assassin"), need)


def test_own_combat_damage_drains_on_your_turn_only():
    """Valgavoth wants life lost "during each of their turns": Rankle's
    life loss rides its own combat damage to a player, which only the active
    player's attackers deal (CR 510.1b, 506.2) — it went in for Spiteful
    Visions, whose draw-step damage hits each player on their own turn
    (Endless Punishment, 2026-11-02)."""
    need = _need("Valgavoth, Harrower of Souls", "life loss on opponents' turns")
    assert not satisfies(test_card("Rankle, Master of Pranks"), need)
    assert satisfies(test_card("Spiteful Visions"), need)


def test_life_its_controller_gains_is_not_yours():
    """Nature's Claim's "Its controller gains 4 life" goes to whoever holds
    the destroyed permanent: no lifegain like Dina, Essence Brewer's
    (Witherbloom Pestilence, 2026-11-02)."""
    need = _need("Dina, Essence Brewer", "lifegain like the commander")
    assert not satisfies(test_card("Nature's Claim"), need)


def test_an_outlaw_combat_trigger_wants_outlaws_to_connect():
    """Olivia, Opulent Outlaw makes Treasure "whenever one or more outlaws
    you control deal combat damage to a player" (outlaws, CR 700.12):
    Hangarback Walker's flying Thopters aren't outlaws (Most Wanted,
    2026-11-02); Dauthi Voidwalker, a shadow Rogue, is, and a changeling is
    every creature type (CR 702.73a)."""
    need = _need("Olivia, Opulent Outlaw", "evasion for your attackers")
    assert not satisfies(test_card("Hangarback Walker"), need)
    assert satisfies(test_card("Dauthi Voidwalker"), need)
    assert satisfies(test_card("Changeling Outcast"), need)


# --- Death needs are fed by derived links (``_analysis.links.deaths``) -----------------


def _supply(need, name: str) -> str:
    card = test_card(name)
    if satisfies(card, need):
        return "supplies"
    return "weak" if need.weak is not None and need.weak(card) else "nothing"


def test_a_death_watcher_is_fed_by_repeatable_links_and_bodies():
    # Meren: "Whenever another creature you control dies". A sacrifice cost
    # you can pay again and again supplies it (CR 701.21a: the creature is put
    # into its owner's graveyard; CR 700.4: that is dying), and so does a body
    # to kill. A one-shot destroy is a weak supplier: it is on the page, after
    # the suppliers, and counts toward nothing.
    need = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert need.keys == {"token_maker", "mass_token_makers"}
    assert _supply(need, "Viscera Seer") == "supplies"
    assert _supply(need, "Ashnod's Altar") == "supplies"
    assert _supply(need, "Raise the Alarm") == "supplies"
    assert _supply(need, "Murder") == "weak"
    assert _supply(need, "Wrath of God") == "weak"
    # A repeatable link that kills only when a number is big enough (CR
    # 704.5g) supplies it too: damage, fights and toughness reduction are how
    # creatures are often made to die (Dan's ruling, 2026-11-28). So does a
    # destroy you would have to aim at your own creature: Visara the Dreadful's
    # "{T}: Destroy target creature."
    assert _supply(need, "Prodigal Sorcerer") == "supplies"
    assert _supply(need, "Visara the Dreadful") == "supplies"
    assert _supply(need, "Serra Angel") == "nothing"
    # A copy that meets the legend rule (CR 704.5j) is on the page and counts
    # toward nothing: it kills only a legendary creature you chose to copy.
    assert _supply(need, "Clone") == "weak"


def test_a_wait_that_asks_more_of_the_creature_takes_no_body():
    # The Swarmlord: "Whenever a creature you control with a counter on it
    # dies, draw a card." A link that kills a creature of yours can kill one
    # with a counter; a token maker's token and a card that sacrifices itself
    # are not known to have one, so neither is a body for it.
    need = _need("The Swarmlord", "creatures that dies")
    assert not need.keys
    assert _supply(need, "Viscera Seer") == "supplies"
    assert _supply(need, "Raise the Alarm") == "nothing"
    assert _supply(need, "Sakura-Tribe Elder") == "weak"


def test_a_death_needs_breadth_is_judged_on_its_sure_suppliers():
    # The broad line asks how much of the pool is the plan. A death need's page
    # also holds every body and pinger; its plan is the links that always kill,
    # again and again, without being aimed at your own creature.
    need = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert need.breadth is not None
    assert need.breadth(test_card("Viscera Seer"))
    assert need.breadth(test_card("Ashnod's Altar"))
    assert not need.breadth(test_card("Raise the Alarm"))  # a body
    assert not need.breadth(test_card("Sakura-Tribe Elder"))  # the card itself
    assert not need.breadth(test_card("Prodigal Sorcerer"))  # one damage
    assert not need.breadth(test_card("Visara the Dreadful"))  # aimed
    assert not need.breadth(test_card("Murder"))  # once


def test_a_creature_that_sacrifices_itself_is_a_body_that_needs_no_outlet():
    # Sakura-Tribe Elder's "Sacrifice this creature: ..." is one death of a
    # creature you control: it feeds Meren like a token maker's token does. It
    # is not Kokusho, so it feeds "When Kokusho dies" nothing.
    meren = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert _supply(meren, "Sakura-Tribe Elder") == "supplies"
    kokusho = _need("Kokusho, the Evening Star", "the commander dying")
    assert _supply(kokusho, "Sakura-Tribe Elder") == "nothing"
    # Nor is it an Elemental: Ashling's "Whenever you sacrifice a nontoken
    # Elemental" is fed by an Elemental that sacrifices itself (Mulldrifter's
    # evoke, CR 702.74a: "its controller sacrifices it"), not by the Elder.
    ashling = _need("Ashling, the Limitless", "creatures that sacrificed")
    assert _supply(ashling, "Sakura-Tribe Elder") == "nothing"
    assert _supply(ashling, "Mulldrifter") == "supplies"


def test_a_death_needs_page_order_is_read_off_the_links_facts():
    # Repeatable before one-shot, a sure kill before one that needs a big
    # enough number, no aiming before aimed at your own, every creature before
    # one, cheaper before dearer (Dan's decisions, 2026-11-28).
    need = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert need.strength is not None
    order = sorted(
        [
            "Murder",
            "Wrath of God",
            "Prodigal Sorcerer",
            "Visara the Dreadful",
            "Ashnod's Altar",
            "Viscera Seer",
        ],
        key=lambda name: need.strength(test_card(name)),
    )
    assert order == [
        "Viscera Seer",
        "Ashnod's Altar",
        "Visara the Dreadful",
        "Prodigal Sorcerer",
        "Wrath of God",
        "Murder",
    ]
    # A body to kill sits with the cheap repeatable links, whatever weaker
    # link its card also has: Broken Visage's "Destroy target nonartifact
    # attacking creature" is a one-shot link, and it creates a Spirit token.
    assert need.strength(test_card("Raise the Alarm")) == need.strength(
        test_card("Viscera Seer")
    )
    assert _supply(need, "Broken Visage") == "supplies"
    assert need.strength(test_card("Broken Visage"))[:4] == (0, 0, 0, 1)


def test_an_opponents_creature_dying_is_fed_by_no_body_of_yours():
    # Toxrill: "Whenever a creature you don't control with a slime counter on
    # it dies". Sacrificing your own creature and making a token feed nothing;
    # a repeatable destroy does, and a one-shot one weakly.
    need = _need("Toxrill, the Corrosive", "opponents' creatures dying")
    assert not need.keys
    assert _supply(need, "Viscera Seer") == "nothing"
    assert _supply(need, "Raise the Alarm") == "nothing"
    assert _supply(need, "Visara the Dreadful") == "supplies"
    assert _supply(need, "Murder") == "weak"


def test_a_sacrifice_watcher_is_not_fed_by_a_destroy():
    # Legate Lanius: "Whenever an opponent sacrifices a creature". CR 701.21a:
    # sacrificing a permanent doesn't destroy it, and a destroyed creature was
    # not sacrificed. An edict feeds it; a destroy and your own outlet do not.
    need = _need("Legate Lanius, Caesar's Ace", "opponents' creatures being sacrificed")
    assert _supply(need, "Diabolic Edict") == "weak"
    assert _supply(need, "Murder") == "nothing"
    assert _supply(need, "Wrath of God") == "nothing"
    assert _supply(need, "Viscera Seer") == "nothing"


def test_a_commanders_own_death_is_fed_by_an_outlet_and_not_by_a_token():
    # Kokusho: "When Kokusho dies". An outlet can sacrifice it; a token is not
    # Kokusho.
    need = _need("Kokusho, the Evening Star", "the commander dying")
    assert _supply(need, "Viscera Seer") == "supplies"
    assert _supply(need, "Raise the Alarm") == "nothing"


def test_a_token_only_wait_is_not_fed_by_a_card_that_sacrifices_itself():
    # Grismold, the Dreadsower: "Whenever a creature token dies". A card is
    # no token (CR 111.1: a token represents a permanent that isn't
    # represented by a card), so Sakura-Tribe Elder's own death feeds nothing;
    # a token maker and an outlet do.
    need = _need("Grismold, the Dreadsower", "creatures that dies")
    assert _supply(need, "Sakura-Tribe Elder") == "nothing"
    assert _supply(need, "Raise the Alarm") == "supplies"
    assert _supply(need, "Viscera Seer") == "supplies"


def test_an_edict_feeds_the_side_that_sacrifices():
    # Cruel Edict: "Target opponent sacrifices a creature of their choice."
    # CR 701.21a: a player can't sacrifice a permanent they don't control, so
    # it is an opponent's creature that dies. It feeds Legate Lanius's
    # "Whenever an opponent sacrifices a creature" once, and Meren's "another
    # creature you control dies" never.
    lanius = _need(
        "Legate Lanius, Caesar's Ace", "opponents' creatures being sacrificed"
    )
    assert _supply(lanius, "Cruel Edict") == "weak"
    meren = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert _supply(meren, "Cruel Edict") == "nothing"


def test_two_death_triggers_of_one_commander_are_two_needs():
    # The Scorpion God watches "a creature with a -1/-1 counter on it dies"
    # and its own death. Needs are told apart by label, so each wait keeps its
    # own: an opponent's forced sacrifice feeds the first (weakly: once) and
    # not the second, which only a kill of your own creature feeds. A token is a body
    # for neither: the first asks for a counter on the creature
    # (``DeathWait.narrowed``), the second for the commander itself.
    labels = _labels(_needs("The Scorpion God"))
    assert {"creatures that dies", "the commander dying"} <= set(labels)
    first = _need("The Scorpion God", "creatures that dies")
    second = _need("The Scorpion God", "the commander dying")
    assert _supply(first, "Cruel Edict") == "weak"
    assert _supply(second, "Cruel Edict") == "nothing"
    assert _supply(first, "Raise the Alarm") == "nothing"
    assert _supply(second, "Raise the Alarm") == "nothing"


#: Cards that feed a death need nothing: the rest of a pool.
_NO_DEATHS = (
    "Serra Angel",
    "Sol Ring",
    "Arcane Signet",
    "Counterspell",
    "Cultivate",
    "Rampant Growth",
    "Llanowar Elves",
    "Birds of Paradise",
    "Divination",
    "Opt",
    "Ponder",
    "Brainstorm",
    "Negate",
    "Explore",
    "Swiftfoot Boots",
    "Lightning Greaves",
    "Commander's Sphere",
    "Mind Stone",
    "Kodama's Reach",
    "Farseek",
    "Preordain",
    "Grizzly Bears",
    "Giant Growth",
    "Naturalize",
    "Duress",
    "Dark Ritual",
    "Sign in Blood",
    "Night's Whisper",
    "Reanimate",
    # Not Animate Dead: its "that creature's controller sacrifices it" when the
    # Aura leaves is a death of the creature it returned under your control.
    "Zombify",
)


def test_a_death_needs_page_is_one_list_in_impact_order():
    """Dan's decisions of 2026-11-28: the page is ordered by the exact impact
    number, with no weak list apart. Wrath of God kills the creatures you
    have once; Raise the Alarm makes two bodies; Viscera Seer can sacrifice a
    creature on the measured share of the turns it is out (E28: an ability
    with another cost, 0.30 of them, round 16) and from when it arrives
    (E29); Murder kills one."""
    from mtg_utils._tuner.swaps import need_avenues

    need = _need("Meren of Clan Nel Toth", "creatures that dies")
    # The pool's own order (play-rate, in a tune) puts the one-shot causes first.
    pool = [
        test_card(name)
        for name in ("Wrath of God", "Murder", "Viscera Seer", "Raise the Alarm")
    ] + [test_card(name) for name in _NO_DEATHS]
    ((label, _depth, spec),) = need_avenues([need], [], pool)
    assert label == "creatures that dies (commander need)"
    assert [c["name"] for c in sorted(spec["_page"], key=spec["_lead"])] == [
        "Wrath of God",
        "Raise the Alarm",
        "Viscera Seer",
        "Murder",
    ]
    # What a cut that supplies the need is upgraded from stays the suppliers.
    assert [c["name"] for c in spec["_suppliers"]] == [
        "Viscera Seer",
        "Raise the Alarm",
    ]
    # The deck's count reads the suppliers alone.
    assert len(pool) == 34
    deck = [test_card("Murder"), test_card("Viscera Seer")]
    ((_label, depth, _spec),) = need_avenues([need], deck, pool)
    ((_label, empty_depth, _spec),) = need_avenues([need], [test_card("Murder")], pool)
    assert depth == empty_depth - 1


def test_a_leaves_trigger_is_fed_by_every_way_a_creature_leaves():
    """Vela the Night-Clad: "Whenever Vela or another creature you control
    leaves the battlefield". A blink and a bounce feed it as a sacrifice does
    (Dan, 2026-11-28: a blink "should count for abilities that are triggered
    on permanents leaving the battlefield"), and a blink each turn counts for
    more than a blink once."""
    need = _need("Vela the Night-Clad", "creatures that leaves")
    assert need.impact is not None
    closet = need.impact(test_card("Conjurer's Closet"))
    once = need.impact(test_card("Cloudshift"))
    assert closet > once > 0
    assert need.impact(test_card("Viscera Seer")) > once
    assert need.impact(test_card("Unsummon")) > 0
    assert need.impact(test_card("Giant Growth")) == 0


def test_a_blink_feeds_no_dies_trigger():
    need = _need("Meren of Clan Nel Toth", "creatures that dies")
    assert need.impact is not None
    assert need.impact(test_card("Cloudshift")) == 0
    assert need.impact(test_card("Conjurer's Closet")) == 0


def test_a_commanders_toughness_change_opens_a_need_for_the_kills_it_makes():
    """Maha, Its Feathers Night: "Creatures your opponents control have base
    toughness 1". On that board a -1/-1 to each creature kills every opposing
    creature, where on the plain one it kills the smallest (Dan, 2026-11-28:
    "Maha plus any permanent toughness reduction on your opponents side also
    just causes all their creatures to die"). A kill that never depended on
    toughness gains nothing."""
    need = _need(
        "Maha, Its Feathers Night", "kills the commander's toughness change makes"
    )
    assert need.impact is not None
    night = test_card("Night of Souls' Betrayal")
    charm = test_card("Golgari Charm")
    assert satisfies(night, need)
    assert satisfies(charm, need)
    # a sweep every turn's worth of arrivals against a sweep once
    assert need.impact(night) > need.impact(charm) > 1
    for name in ("Doom Blade", "Wrath of God", "Shock"):
        assert not satisfies(test_card(name), need), name


def test_a_commander_that_changes_no_opposing_toughness_opens_no_such_need():
    for name in ("Meren of Clan Nel Toth", "Mikaeus, the Unhallowed"):
        labels = {need.label for need in commander_needs([test_card(name)])}
        assert "kills the commander's toughness change makes" not in labels


def test_a_needs_number_counts_on_the_decks_own_board():
    """A Brawl commander's death need counts on the two-player board
    (``Format.board``), where one opponent's creatures can die, not on
    Commander's three."""
    from mtg_utils._analysis.links.impact import BRAWL

    card = test_card("Blasphemous Act")

    def death_need(board=None):
        return next(
            need
            for need in commander_needs([test_card("Judith, the Scourge Diva")], board)
            if need.impact is not None
        )

    assert death_need(BRAWL).impact(card) < death_need().impact(card)
