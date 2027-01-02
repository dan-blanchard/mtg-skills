"""Pins for the lane reads phase v0.104.0's newer parse
exposed (ADR-0056: every card read by name from the committed snapshot).

Each pin names the card, the key it must NOT carry (or the scope it must
carry), and the v0.104.0 shape the guard reads.
"""

import pytest

from mtg_utils.testkit import test_phase_records, test_signals


def _idents(name: str) -> set[str]:
    return {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


def test_chosen_group_bounce_is_not_mass_bounce():
    # "Return each chosen creature to your hand": a ``BounceAll`` whose owning
    # ability reads ``reads_chosen_group`` — the chosen set, not the board.
    assert not any(
        i.startswith("mass_bounce|") for i in _idents("The Eagles Are Coming!")
    )


def test_saga_self_return_is_not_permanent_recast():
    # Chapter III: "Exile this Saga, then return it to the battlefield" beside
    # a granted cast-from-graveyard permission — a SelfRef return from the
    # battlefield, not a graveyard re-delivery.
    assert not any(
        i.startswith("permanent_recast|") for i in _idents("Urabrask // The Great Work")
    )


def test_each_other_player_loses_is_not_you():
    # "its owner draws that many cards and each other player loses that much
    # life": ``AllExcept{exclude: ParentObjectTargetOwner}`` on the Goat's own
    # dies trigger is each other player, whom every lane reads as the opponents
    # (CR 102.2; the 2HG scan alone tells them apart) — never "you".
    idents = _idents("Oft-Nabbed Goat")
    assert "lifeloss_makers|opponents|" in idents
    assert "lifeloss_makers|you|" not in idents


# ── lifegain_matters: a self-bleed counts only when it can recur ────────────────
# Phase v0.104.0 types "you lose N life for each …" as a Controller loss, which
# the scaling self-loss arm read on one-shot spells and leave-the-battlefield
# triggers too. Engines only: a repeated loss wants lifegain sustain, so it emits
# wants_lifegain (a carer of the Lifegain avenue, not a lifegain card).


@pytest.mark.parametrize(
    "name",
    [
        "The One Ring",  # upkeep: lose 1 life for each burden counter
        "Demonic Lore",
        "Morinfen Avatar",
        "Netherborn Altar",  # activated
        "Embalmed Brawler",  # whenever it attacks or blocks
        "Dark Confidant",
        "Phyrexian Arena",  # the draw-bleed pin
    ],
)
def test_recurring_self_bleed_opens_lifegain(name):
    idents = _idents(name)
    assert "wants_lifegain|you|" in idents
    assert "lifegain_matters|you|" not in idents


@pytest.mark.parametrize(
    "name",
    [
        "Rain of Daggers",  # a spell: lose 2 life for each creature destroyed
        "Reign of Terror",
        "Stroke of Luck",
        "Revival Experiment",
        "Blex, Vexing Pest // Search for Blex",
        "Krovikan Whispers",  # once, when it's put into a graveyard
        "Phyrexian Etchings",
    ],
)
def test_one_shot_self_bleed_is_not_lifegain(name):
    assert not {"lifegain_matters|you|", "wants_lifegain|you|"} & _idents(name)


# ── own_target_spell: a real target, on the battlefield ─────────────────────────
# The lane is an instant or sorcery that targets YOUR PERMANENT; a permanent is a
# card or token on the battlefield (CR 110.1).


@pytest.mark.parametrize(
    "name",
    [
        # Graveyard cards: phase v0.104.0 writes "from your graveyard" as
        # ``controller: You`` + ``InZone: Graveyard``.
        "Pull from the Deep",
        "Reconstruct History",
        "Relive the Past",
        "Retrieve",
        "Rise from the Wreck",
        "Shreds of Sanity",
        "Thwart the Grave",
        "Finale of Promise",
        # Untargeted mass pumps: a ``PumpAll`` filter targets nothing.
        "Roar of Jukai",
        "Unnerving Assault",
    ],
)
def test_own_target_spell_needs_a_battlefield_target(name):
    assert "own_target_spell|you|" not in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Duelist's Flame",  # targeted pump
        # "put X +1/+1 counters on target creature you control"
        "Yuna's Whistle",
        "Ephemerate",
        "Infuriate",
    ],
)
def test_own_target_spell_keeps_targeted_own_permanents(name):
    assert "own_target_spell|you|" in _idents(name)


# ── Recovery-arm near misses ───────────────────────────────────────────────────
# Phase v0.104.0 parks these clauses whole; the recovery stage reads their verb.
# Each pair: the clause that must NOT earn the key, beside one that must.


@pytest.mark.parametrize(
    ("name", "ident", "fires"),
    [
        # "put a +1/+1 counter on target creature of defending player's choice":
        # the opponent aims it, so it is no combat buff of yours.
        ("Erithizon", "combat_trigger_boost|you|", False),
        ("Cait, Cage Brawler", "combat_trigger_boost|you|", True),
        # Power-scaled damage to a PLAYER is not a creature ping.
        ("Consuming Ferocity", "creature_ping|you|", False),
        ("Consuming Ferocity", "direct_damage|you|", True),
        ("Iron Mastiff", "creature_ping|you|", False),
        ("Iron Mastiff", "damage_equal_power|you|", True),
        ("Combo Attack", "creature_ping|you|", True),
        # "adapts as though it had no +1/+1 counters": places no counter.
        ("Biomancer's Familiar", "plus_one_makers|you|", False),
        ("Feast on the Fallen", "plus_one_makers|you|", True),
        # A replacement's "instead … you lose the game" is no win/lose plan.
        ("Enduring Angel // Angelic Enforcer", "win_lose_game|any|", False),
        # (A Pact's own unpaid-upkeep loss is a drawback too — Phase D,
        # test_lane_gaps_anthems_core; the recovered "they lose the game"
        # aimed at another player is the clause that earns the key.)
        (
            "Hidetsugu Consumes All // Vessel of the All-Consuming",
            "win_lose_game|any|",
            True,
        ),
        # A replacement's "exile it instead" is no ETB value to copy.
        ("Gut, Fanatical Priestess", "wants_cloning|you|", False),
        ("Uldaros Theorix", "wants_cloning|you|", True),
    ],
)
def test_recovered_verb_near_misses(name, ident, fires):
    assert (ident in _idents(name)) is fires


@pytest.mark.parametrize(
    ("name", "fires"),
    [
        # "Create a copy of the card with the chosen name": a new card from a
        # fixed list, not a copy of a permanent in play.
        ("Garth One-Eye", False),
        # "create a token that's a copy of that creature": a permanent in play.
        ("Hate Mirage", True),
    ],
)
def test_token_copy_needs_an_object_in_play(name, fires):
    assert ("token_copy_makers|you|" in _idents(name)) is fires


# ── Recovered clauses read through the seam's marks (ADR-0038) ────────────────
# Phase v0.104.0 parks these clauses as Unimplemented residues; the recovery
# stage decorates each node with its reading of the clause and the lanes test
# that reading.


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Old Man Willow", "sacrifice_outlets|you|"),  # imperative sacrifice
        ("Curator's Ward", "card_draw_engine|you|"),  # draw two cards (MANY)
        ("Aurora Champion", "tapper_engine|any|"),  # tap target creature
        ("Krond the Dawn-Clad", "exile_removal|you|"),  # exile target permanent
        ("Syrix, Carrier of the Flame", "removal|you|"),  # damage to any target
        ("Syrix, Carrier of the Flame", "damage_equal_power|you|"),
        ("Psychic Pickpocket", "bounce_tempo|you|"),  # target nonland permanent
        ("Command the Stage", "self_recurring|you|"),  # return this card
        ("Tom, Bert, and William", "dies_recursion|you|"),  # return them
        ("Dawn Evangel", "creature_recursion|you|hand"),
        ("Flowstone Sculpture", "self_boost|you|activated"),  # +1/+1 counter on ~
        ("Darigaaz Reincarnated", "named_counter_misc|you|"),  # egg counter
        (
            "Shaile, Dean of Radiance // Embrose, Dean of Shadow",
            "counter_distribute|you|",
        ),
        ("Underbridge Warlock", "graveyard_makers|you|"),  # you mill
    ],
)
def test_recovered_clause_reads_the_seams_marks(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    ("name", "absent"),
    [
        # "deals damage equal to its power to its controller": a player recipient.
        ("Consuming Ferocity", "creature_ping|"),
        # Erithizon's counter goes on a creature of the defending player's choice.
        ("Erithizon", "combat_trigger_boost|"),
        # "You may cast this card from your graveyard or from exile": the card's
        # own cast (SELF), not a pile of cards in exile.
        ("Squee, the Immortal", "exile_matters|"),
    ],
)
def test_recovered_clause_marks_keep_the_typed_vetoes(name, absent):
    assert not any(i.startswith(absent) for i in _idents(name))


def test_reanimation_from_an_opponents_graveyard_fills_no_graveyard_of_yours():
    # "the top creature card of defending player's graveyard": the typed Ashen
    # Powder (an opponent's graveyard) fires no graveyard_makers either.
    assert not any(i.startswith("graveyard_makers|") for i in _idents("Bone Dancer"))
    assert not any(i.startswith("graveyard_makers|") for i in _idents("Ashen Powder"))
    # "all creature cards in your opponents' graveyards" (THEIRS).
    assert not any(
        i.startswith("graveyard_makers|") for i in _idents("Supper for Spiders")
    )
    # Geth's Summons: the typed "from your graveyard" half fires; the corrupted
    # "from that player's graveyard" half (the opponents' side) does not.
    assert {
        i for i in _idents("Geth's Summons") if i.startswith("graveyard_makers|")
    } == {"graveyard_makers|you|"}


# ── Compound clauses and granted bodies (recovery.recover_concepts) ───────────
# The recovery stage reads a parked clause instruction by instruction, and a
# residue inside a granted ability's body through the shared granted walk, so a
# key a clause's second verb or a grant's own verb carries reads like a first
# verb's. Each of these was a bridge-ledger row through phase v0.104.0's bump.


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        # "you lose 1 life and you draw an additional card"
        ("Lord Skitter's Blessing", "card_draw_engine|you|"),
        ("Lord Skitter's Blessing", "wants_lifegain|you|"),
        # "you draw a card and you lose 1 life"
        ("Marchesa, Resolute Monarch", "wants_lifegain|you|"),
        ("Marchesa, Resolute Monarch", "lifeloss_makers|you|"),
        # "… put a velocity counter on it. Then if …, sacrifice it and draw two"
        ("Daredevil Dragster", "card_draw_engine|you|"),
        # "… remove an egg counter from it. Then if this card has no egg
        # counters on it, return it to the battlefield"
        ("Darigaaz Reincarnated", "dies_recursion|you|"),
        ("Death Spark", "self_recurring|you|"),
        # a granted "Unattach ~: It deals 1 damage to any target. Return ~ to
        # its owner's hand." (the grant names its granter)
        ("Razor Boomerang", "self_recurring|you|"),
        ("Toralf's Hammer", "self_recurring|you|"),
        # a granted "Sacrifice ~: ~ deals N damage to any target"
        ("Blazing Torch", "direct_damage|you|"),
        ("Ninja's Kunai", "direct_damage|you|"),
        # an emblem's "Tap an untapped artifact you control: ~ deals 1 damage …"
        ("Karn, Living Legacy", "direct_damage|you|"),
        # a granted trigger's "destroy target Equipment attached to it"
        ("Shackles of Treachery", "removal|you|"),
    ],
)
def test_later_instructions_and_granted_bodies_recover(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    ("name", "absent"),
    [
        # "That player chooses and sacrifices one of those creatures": the
        # second verb is that player's, not yours.
        ("Retribution", "sacrifice_outlets|"),
        ("Barrin's Spite", "sacrifice_outlets|"),
        # "reveal a permanent card from among them and put it into your hand":
        # "it" is the revealed card, not this one.
        ("Sandstalker Moloch", "self_recurring|"),
        # a replacement's own "then draw a card" is the replaced draw
        ("Aladdin's Lamp", "activated_draw|"),
        # phase's "(unless: you sacrifice it)" note is no instruction
        ("Town-Razer Tyrant", "self_etb_payload|"),
    ],
)
def test_later_instructions_keep_their_own_subject(name, absent):
    assert not any(i.startswith(absent) for i in _idents(name))


# ── Reads phase v0.104.0's new shapes lost ─────────────────────────────────────


def test_a_merged_zone_change_trigger_reads_each_clause():
    # "Whenever a creature dies or a creature card is put into a graveyard from
    # a library": one trigger, two ``zone_change_clauses``; the library one is a
    # graveyard arrival.
    from mtg_utils._analysis.signal_trees import signal_trees_for
    from mtg_utils._card_ir.crosswalk import trigger_zone_changes
    from mtg_utils.testkit import test_card

    assert "graveyard_matters|you|" in _idents("Dreadhound")
    record = test_card("Dreadhound")
    moves = {
        move
        for tree in signal_trees_for(record, bulk=record)
        for unit in tree.iter_units("trigger")
        for move in trigger_zone_changes(unit.node)
    }
    assert {("Battlefield", "Graveyard"), ("Library", "Graveyard")} <= moves


@pytest.mark.parametrize(
    ("name", "fires"),
    [
        # "Blitz—{2}{R}{R}, Discard a card": a way to cast it (CR 702.152a)
        ("Sabin, Master Monk", True),
        # A spell's optional keyword-cost discard is an outlet too (Dan,
        # 2026-10-10): you choose to pay it each time you cast the spell.
        # Escalate (CR 702.120a), buyback (CR 702.27a), flashback (CR 702.34a).
        ("Collective Brutality", True),
        ("Forbid", True),
        ("Demonic Collusion", True),
        ("Conflagrate", True),
        ("Twinned Vision", True),
        # Jump-start (CR 702.133a) and retrace (CR 702.81a): an optional discard
        # (retrace: a land card) to cast it from your graveyard, read by name
        # while phase leaves the cost untyped.
        ("Radical Idea", True),
        ("Raven's Crime", True),
        # A mandatory additional-cost discard is an outlet too (CR 601.2f; Dan,
        # 2026-10-10): you choose the card, and when to cast.
        ("Tormenting Voice", True),
        ("Thrill of Possibility", True),
        # A random discard can't be aimed: "Buyback—Pay 3 life, Discard a card
        # at random" is no outlet (Dan, 2026-10-10).
        ("Flowstone Flood", False),
        # An upkeep payment to keep the permanent (CR 702.30a echo, 702.24a
        # cumulative upkeep) is no discard outlet (Dan, 2026-10-09): a forced
        # payment, not a discard you make on demand.
        ("Deepcavern Imp", False),
        ("Rakdos Headliner", False),
        ("Vexing Sphinx", False),
    ],
)
def test_a_keyword_cost_discard_is_an_outlet_only_as_a_casting_cost(name, fires):
    assert ("discard_outlet|you|" in _idents(name)) is fires


@pytest.mark.parametrize(
    "name",
    [
        "Goblin Lore",  # an effect: "then discard three cards at random"
        "Amok",  # an activation cost: "{1}, Discard a card at random:"
        "Devastating Dreams",  # an additional cost: "discard X cards at random"
    ],
)
def test_a_random_discard_is_no_outlet(name):
    # A random discard can't be aimed at the card you want in your graveyard
    # (CR 701.9b; Dan, 2026-10-10), in every arm, the kept text mirror included.
    assert "discard_outlet|you|" not in _idents(name)


def test_a_chosen_opponents_discard_is_no_outlet():
    # Fervent Mastery: "an opponent discards any number of cards" is the chosen
    # opponent's (phase types it ``Controller`` after a ``Choose{Opponent}``),
    # and "discard three cards at random" can't be aimed.
    assert "discard_outlet|you|" not in _idents("Fervent Mastery")


def test_a_random_discard_still_makes_discards():
    # ``discard_makers`` (loot / rummage) keeps random discards (Dan,
    # 2026-10-10): a "whenever you discard" payoff fires whichever card goes.
    idents = _idents("Burning Inquiry")
    assert "discard_makers|you|" in idents
    assert "discard_outlet|you|" not in idents


@pytest.mark.parametrize(
    ("name", "key"), [("Radical Idea", "JumpStart"), ("Raven's Crime", "Retrace")]
)
def test_discard_cast_keywords_are_bare_keywords(name, key):
    """Phase's intended shape, not a misparse (vetting-2026-11-27): jump-start
    and retrace are keywords phase's engine implements, carried as a bare
    keyword name with no typed discard cost, so
    ``mana_and_wipes._UNTYPED_DISCARD_CAST_KEYWORDS`` reads the keyword."""
    keywords = [
        kw for rec in test_phase_records(name) for kw in rec.get("keywords") or ()
    ]
    assert key in keywords


# invariant: the rows that stay in the ledger
@pytest.mark.parametrize(
    ("name", "ident"),
    [
        # an Unknown trigger mode (ledger row exile_from_hand_trigger_unknown_mode)
        ("Hero of Bretagard", "exile_matters|you|"),
        ("Ranar the Ever-Watchful", "exile_matters|you|"),
        # the cast permission's Human half (artifact_or_human_graveyard_cast_parked)
        ("Arcade Gannon", "type_matters|you|Human"),
    ],
)
def test_lost_reads_restored_by_ledger_rows(name, ident):
    assert ident in _idents(name)


# invariant: nothing is lost where a rule takes over from a ledger row
@pytest.mark.parametrize(
    ("name", "ident"),
    [
        # cast from the graveyard for another cost, while you control a Giant
        ("Glimpse the Cosmos", "permanent_recast|you|"),
        ("Glimpse the Cosmos", "self_recurring|you|"),
        # double the damage, with no cards in hand
        ("Anthem of Rakdos", "damage_doubling|you|"),
        # the Ring tempts you, without a Ring-bearer
        ("Dúnedain Rangers", "ring_tempters|you|"),
    ],
)
def test_lost_reads_our_parser_has_back(name, ident):
    """Each was a ledger row's until our parser read the line."""
    assert ident in _idents(name)
