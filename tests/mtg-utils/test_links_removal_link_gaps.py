"""Before the removal lanes become labels: the link gaps the census found, fixed
at their cause (ADR-0070's amendment "before the removal lanes become labels:
the link gaps the census found"). Each gap's link facts on real cards, and each
of its largest movers' numbers through the public entry (``impact``) on the
three real boards, inside a two-sided range narrower than its move, around a
value worked in the comment from the card's oracle text and the number's own
pieces (``uses_by_turn`` and ``per_use``, the number's intermediates, printed by
``~/mtg/tuner-work/cause-graph/impact/removal-link-gaps/hand.py``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_death_links, card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import removes_for_a_row, sweeps_for_a_row
from mtg_utils.testkit import test_card

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002

#: The kill level of a timed single-target kill on every board (E31,
#: ``Board.kill_level``).
KILL = 0.915

BOARDS = (LIMITED, BRAWL, COMMANDER)


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _recovered(name: str) -> list[tuple]:
    """The card's leave links built from a clause phase left unparsed (verb
    ``Unimplemented``): route, whose, reach, types, whether a creature."""
    return sorted(
        (link.route, link.whose, link.reach, link.types, link.creature)
        for link in card_leave_links(test_card(name))
        if link.verb == "Unimplemented"
    )


# ── Gap 1: a recovered damage or destroy clause naming no creature ────────────


def test_recovered_damage_to_any_target_is_a_creature_a_planeswalker_a_battle():
    # Keranos, God of Storms: "Whenever you reveal a nonland card this way,
    # Keranos deals 3 damage to any target." Phase parks the clause; the
    # recovery reads "any target" (CR 115.4: "creatures, players,
    # planeswalkers, or battles"), as Lightning Bolt's typed link reads it.
    assert _recovered("Keranos, God of Storms") == [
        ("damage", "either", "one", ("Creature",), True),
        ("defense", "either", "one", ("Battle",), False),
        ("loyalty", "either", "one", ("Planeswalker",), False),
    ]
    assert any(
        link.route == "damage"
        for link in card_death_links(test_card("Keranos, God of Storms"))
    )


def test_a_recovered_destroy_of_an_aura_is_a_leave_link_alone():
    # Devout Harpist: "{T}: Destroy target Aura attached to a creature." An
    # Aura (CR 701.8a): the wider walk's link, no death link, and the removal
    # row by the label (a noncreature permanent of either side).
    assert _recovered("Devout Harpist") == [
        ("destroy", "either", "one", ("Enchantment",), False)
    ]
    assert not card_death_links(test_card("Devout Harpist"))
    for board in BOARDS:
        assert removes_for_a_row(test_card("Devout Harpist"), board)


def test_a_recovered_destroy_takes_the_side_its_words_name():
    # Argentum Masticore: "When you discard a card this way, destroy target
    # nonland permanent an opponent controls with mana value less than or
    # equal to the mana value of the discarded card." An opponent's permanent.
    assert _recovered("Argentum Masticore") == [
        ("destroy", "theirs", "one", ("Permanent",), True)
    ]


def test_a_recovered_mass_destroy_of_lands_is_read_and_of_auras_held():
    # Raiding Party: "Then destroy all Plains that weren't chosen this way by
    # any player." Every Plains not chosen, either side's: lands, which no row
    # or number reads.
    assert _recovered("Raiding Party") == [
        ("destroy", "either", "all", ("Land",), False)
    ]
    # Gauntlets of Chaos: "If those permanents are exchanged this way, destroy
    # all Auras attached to them." The Auras on the two permanents exchanged:
    # the reading names every Aura, so the clause is held (no link) rather
    # than read as a board wipe of enchantments.
    assert _recovered("Gauntlets of Chaos") == []
    for board in BOARDS:
        assert not sweeps_for_a_row(test_card("Gauntlets of Chaos"), board)


def test_the_targeted_half_of_a_recovered_mass_damage():
    # Homing Lightning: "deals 4 damage to target creature and each other
    # creature with the same name as that creature." The target creature is
    # one link beside the reach-all one.
    assert _recovered("Homing Lightning") == [
        ("damage", "either", "all", ("Creature",), True),
        ("damage", "either", "one", ("Creature",), True),
    ]


def test_what_gap_1_holds():
    # A recovered exile has no route yet: "Whenever Krond attacks, if it's
    # enchanted, exile target permanent." (Krond the Dawn-Clad) keeps no link.
    assert _recovered("Krond the Dawn-Clad") == []
    # An untargeted damage clause naming a planeswalker is no damage the
    # reading can place: Ajani Steadfast's emblem, "If a source would deal
    # damage to you or a planeswalker you control, prevent all but 1 of that
    # damage."
    assert _recovered("Ajani Steadfast") == []


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Mount Velus Manticore ({2}{R}{R}): "At the beginning of combat on your
        # turn, you may discard a card. When you do, this creature deals X
        # damage to any target." A recovered reading counts once, a ceiling on
        # its trigger at the step's own rate (the owner's ruling of
        # 2026-12-02): the smaller of the once reading, 0.7885 / 0.8433 /
        # 0.8831 uses (the number's intermediate) each taking a creature of
        # theirs untimed (the board's take: 0.7010 / 0.5003 / 0.9304) or 1.0
        # of yours, and the repeating one (on limited your side: 0.7413 uses
        # x 1.0, the smaller there). Was 0.
        ("Mount Velus Manticore", LIMITED, "theirs", 0.7885 * 0.7010),
        ("Mount Velus Manticore", BRAWL, "theirs", 0.8433 * 0.5003),
        ("Mount Velus Manticore", COMMANDER, "theirs", 0.8831 * 0.9304),
        ("Mount Velus Manticore", LIMITED, "yours", 0.7413),
        ("Mount Velus Manticore", BRAWL, "yours", 0.8433),
        ("Mount Velus Manticore", COMMANDER, "yours", 0.8831),
        # Keranos, God of Storms ({3}{U}{R}) and Magma Pummeler ({X}{R}{R}, X
        # read as the cast's): "deals 3 damage to any target", "it deals that
        # much damage to any target", each read once (a recovered reading):
        # the arrival row's share of seen copies of a five-mana creature
        # (0.7298 / 0.7998 / 0.8599, the number's intermediate), times the
        # kill level of a timed single-target kill on their side, 1.0 on
        # yours. Were 0.
        ("Keranos, God of Storms", LIMITED, "theirs", 0.7298 * KILL),
        ("Keranos, God of Storms", BRAWL, "theirs", 0.7998 * KILL),
        ("Keranos, God of Storms", COMMANDER, "theirs", 0.8599 * KILL),
        ("Keranos, God of Storms", COMMANDER, "yours", 0.8599),
        ("Magma Pummeler", COMMANDER, "theirs", 0.8599 * KILL),
        ("Magma Pummeler", COMMANDER, "yours", 0.8599),
        # Voracious Dragon ({3}{R}{R}): "Devour 1 / When this creature enters,
        # it deals damage to any target equal to twice the number of Goblins
        # it devoured." Its devour (your own creatures, CR 702.82a) and its
        # damage (either side's) are separate abilities, added on your side:
        # 2 x 0.8599 on Commander (was the devour alone, 0.8599); their side
        # the damage, 0.8599 x the kill level (was 0).
        ("Voracious Dragon", COMMANDER, "yours", 2 * 0.8599),
        ("Voracious Dragon", COMMANDER, "theirs", 0.8599 * KILL),
        # Zenith Flare ({2}{R}{W} instant): "deals X damage to any target":
        # one cast, a four-mana removal spell's arrival (0.7478 / 0.7626 /
        # 0.8413), times the kill level on their side. Was 0.
        ("Zenith Flare", LIMITED, "theirs", 0.7478 * KILL),
        ("Zenith Flare", BRAWL, "theirs", 0.7626 * KILL),
        ("Zenith Flare", COMMANDER, "theirs", 0.8413 * KILL),
        ("Zenith Flare", COMMANDER, "yours", 0.8413),
        # Argentum Masticore ({5}): the reflexive destroy of an opponent's
        # nonland permanent, read once (a recovered reading): its upkeep
        # trigger's uses (0.3899 / 0.5704 / 0.5820) times the board's take of
        # one of their creatures, untimed (0.7010 / 0.5003 / 0.9304). Was 0.
        ("Argentum Masticore", LIMITED, "theirs", 0.3899 * 0.7010),
        ("Argentum Masticore", BRAWL, "theirs", 0.5704 * 0.5003),
        ("Argentum Masticore", COMMANDER, "theirs", 0.5820 * 0.9304),
    ],
    ids=_id,
)
def test_gap_1_movers(name, board, side, hand):
    assert impact(test_card(name), board, side)[0] == pytest.approx(hand, abs=WITHIN)


# ── Gap 2: "that permanent or player" after "Choose any target" ───────────────


def test_that_permanent_or_player_is_the_target_chosen():
    # Blast of Genius: "Choose any target. Draw three cards, then discard a
    # card. Blast of Genius deals damage equal to the discarded card's mana
    # value to that permanent or player." The "it" is the choice of any target
    # (CR 115.4), read as "deals 3 damage to any target" is: a creature, a
    # planeswalker and a battle link. It had none.
    links = card_leave_links(test_card("Blast of Genius"))
    assert sorted((link.route, link.whose, link.reach) for link in links) == [
        ("damage", "either", "one"),
        ("defense", "either", "one"),
        ("loyalty", "either", "one"),
    ]


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Erratic Explosion ({2}{R} sorcery), Riddle of Lightning ({3}{R}{R}
        # instant): one cast, a removal spell's arrival at its mana value
        # (0.7920 / 0.7968 / 0.8631 and 0.7465 / 0.7482 / 0.8368, the number's
        # intermediate), times the kill level of a timed single-target kill
        # on their side, 1.0 on yours. Were 0.
        ("Erratic Explosion", LIMITED, "theirs", 0.7920 * KILL),
        ("Erratic Explosion", BRAWL, "theirs", 0.7968 * KILL),
        ("Erratic Explosion", COMMANDER, "theirs", 0.8631 * KILL),
        ("Erratic Explosion", COMMANDER, "yours", 0.8631),
        ("Riddle of Lightning", COMMANDER, "theirs", 0.8368 * KILL),
        ("Riddle of Lightning", COMMANDER, "yours", 0.8368),
        # Blast of Genius ({4}{U}{R} sorcery): 0.6527 / 0.6768 / 0.7958.
        ("Blast of Genius", LIMITED, "theirs", 0.6527 * KILL),
        ("Blast of Genius", COMMANDER, "theirs", 0.7958 * KILL),
    ],
    ids=_id,
)
def test_gap_2_movers(name, board, side, hand):
    assert impact(test_card(name), board, side)[0] == pytest.approx(hand, abs=WITHIN)


# ── Gap 5: "Destroy those creatures" read as one object ──────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=_id)
def test_a_wrath_of_what_is_attached_to_any_creature_reads_as_a_wrath(board):
    # End Hostilities ({3}{W}{W}): "Destroy all creatures and all permanents
    # attached to creatures." Every creature, and what is attached to any of
    # them: a sweep, read as Fumigate ({3}{W}{W}: "Destroy all creatures.")
    # is to the last digit. Its arm of permanents attached to creatures was
    # read as "attached to that creature" (Eaten by Spiders), reach one.
    end, fumigate = test_card("End Hostilities"), test_card("Fumigate")
    for side in ("theirs", "yours"):
        assert impact(end, board, side)[0] == pytest.approx(
            impact(fumigate, board, side)[0], abs=1e-9
        )
    assert sweeps_for_a_row(end, board)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Day of Black Sun ({X}{B}{B}, X read as the cast's: mana value 5):
        # "Each creature with mana value X or less loses all abilities until
        # end of turn. Destroy those creatures." Fumigate's sweep (1.8973 /
        # 1.4479 / 6.4962 on their side) times the board's share of creatures
        # with mana value at most the X its caster picks (0.892 / 0.955 /
        # 0.989, the number's intermediate). Was 0: "those" read as one
        # untyped object.
        (LIMITED, 1.6924),
        (BRAWL, 1.3827),
        (COMMANDER, 6.4247),
    ],
    ids=_id,
)
def test_those_creatures_after_a_group_are_the_group(board, hand):
    card = test_card("Day of Black Sun")
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, abs=WITHIN)
    assert sweeps_for_a_row(card, board)


def test_what_gap_5_holds():
    # Divine Reckoning: "Each player chooses a creature they control. Destroy
    # the rest." Phase writes "the rest" as the set chosen; nothing in its
    # structure tells it from "those". It keeps its reach-one link.
    (link,) = [
        link
        for link in card_leave_links(test_card("Divine Reckoning"))
        if link.route == "destroy"
    ]
    assert link.reach == "one"


# ── Gap 3: the side misreads ──────────────────────────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=_id)
def test_those_creatures_fight_each_other_reads_as_a_fight(board):
    # Blizzard Brawl ({G} snow sorcery): "Choose target creature you control
    # and target creature you don't control. (...) Then those creatures fight
    # each other." The creature yours fights is the second choice (CR
    # 701.14a), read as Prey Upon ({G} sorcery: "Target creature you control
    # fights target creature you don't control.") is, to the last digit. It
    # was read as your creature fighting itself, yours.
    brawl, prey = test_card("Blizzard Brawl"), test_card("Prey Upon")
    for side in ("theirs", "yours"):
        assert impact(brawl, board, side)[0] == pytest.approx(
            impact(prey, board, side)[0], abs=1e-9
        )
    assert removes_for_a_row(brawl, board)


def test_a_fight_of_another_creature_you_control_stays_yours():
    # Golden Guardian: "{2}: This creature fights another target creature you
    # control." Both creatures are yours: no removal.
    links = card_leave_links(test_card("Golden Guardian // Gold-Forge Garrison"))
    assert [link.whose for link in links if link.route == "fight"] == ["yours"]


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Joust ({1}{R} sorcery): one cast, a two-mana removal spell's arrival
        # (0.7891 / 0.8034 / 0.8650, the number's intermediate), times a fight
        # spell's share of the kill level, 0.96 x 0.915, on their side and
        # 0.96 on yours. Was 0 on their side.
        ("Joust", LIMITED, "theirs", 0.7891 * 0.96 * KILL),
        ("Joust", BRAWL, "theirs", 0.8034 * 0.96 * KILL),
        ("Joust", COMMANDER, "theirs", 0.8650 * 0.96 * KILL),
        ("Joust", COMMANDER, "yours", 0.8650 * 0.96),
        # T'Pring, Never Parted ({3}{G}{U}): "When T'Pring enters, choose
        # another target creature you control and target creature an opponent
        # controls. You may have the chosen creatures fight each other." A
        # five-mana creature's arrival (0.7298 / 0.7998 / 0.8599) times a
        # fight no spell delivers, 0.867 of a plain kill, either side. Was 0
        # on their side.
        ("T'Pring, Never Parted", LIMITED, "theirs", 0.7298 * 0.867),
        ("T'Pring, Never Parted", COMMANDER, "theirs", 0.8599 * 0.867),
        # Aggressive Biomancy ({X}{X}{G}{U}, mana value 5 at the cast's X):
        # "Create X tokens that are copies of target creature you control,
        # except they have 'When this token enters, it fights up to one target
        # creature you don't control.'" The copies' added ability (CR 707.9a),
        # once: 0.7465 / 0.7482 / 0.8368 uses times the board's take of an
        # untimed fight on their side (0.6487 / 0.4588 / 0.9057, the number's
        # intermediate). It had no fight link.
        ("Aggressive Biomancy", LIMITED, "theirs", 0.7465 * 0.6487),
        ("Aggressive Biomancy", BRAWL, "theirs", 0.7482 * 0.4588),
        ("Aggressive Biomancy", COMMANDER, "theirs", 0.8368 * 0.9057),
    ],
    ids=_id,
)
def test_gap_3_movers(name, board, side, hand):
    assert impact(test_card(name), board, side)[0] == pytest.approx(hand, abs=WITHIN)


# ── Gap 6: parked fights, and bounces of a trigger's own object ───────────────


def test_a_parked_fight_names_a_creature():
    # Gimli, Mournful Avenger: "When this ability resolves for the third time
    # this turn, Gimli fights up to one target creature you don't control."
    # Phase parks the clause and the recovery reads no type: only creatures
    # fight (CR 701.14a), either side's, as a typed fight is.
    assert _recovered("Gimli, Mournful Avenger") == [
        ("fight", "either", "one", ("Creature",), True)
    ]
    # Hans Eriksson: "When you put a creature card onto the battlefield this
    # way, it fights Hans Eriksson." No target, no creature of another player:
    # the creature it put onto the battlefield and the card, both yours.
    assert {link[1] for link in _recovered("Hans Eriksson")} == {"yours"}


@pytest.mark.parametrize(
    ("name", "whose", "to"),
    [
        # "Whenever a creature becomes the target of a spell or ability,
        # return that creature to its owner's hand." (Cowardice)
        ("Cowardice", "either", "hand"),
        # "Whenever this creature blocks a creature, return that creature to
        # its owner's hand at end of combat." (Wall of Tears): the creature it
        # blocks, an attacker of another player's (CR 509.1a)
        ("Wall of Tears", "theirs", "hand"),
        # "Whenever this creature becomes blocked by a creature, put that
        # creature on top of its owner's library." (Elven Warhounds)
        ("Elven Warhounds", "theirs", "library"),
        # "Whenever a creature you control becomes blocked, you may return it
        # to its owner's hand." (Cunning Evasion)
        ("Cunning Evasion", "yours", "hand"),
    ],
)
def test_a_bounce_of_a_triggers_own_object(name, whose, to):
    links = [
        link
        for link in card_leave_links(test_card(name))
        if link.route == "move" and link.to == to
    ]
    assert [link.whose for link in links] == [whose]


def test_an_it_after_another_instruction_is_no_trigger_object():
    # Whiskervale Forerunner: "look at the top five cards of your library. You
    # may reveal a creature card (...) If you don't put it onto the
    # battlefield, put it into your hand." The "it" is the card revealed,
    # never the creature that became the target.
    assert not card_leave_links(test_card("Whiskervale Forerunner"))


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Norin, Swift Survivalist ({R}), Grazilaxx, Illithid Scholar
        # ({2}{U}), Monk Gyatso ({3}{W}): your own creature exiled or returned
        # as it becomes blocked or targeted, read once (no rate for the
        # event): the card's arrival (0.9384, 0.9013, 0.8831 on Commander,
        # the number's intermediate) times 1.0 of your creatures. Were 0.
        ("Norin, Swift Survivalist", LIMITED, "yours", 0.9017),
        ("Norin, Swift Survivalist", COMMANDER, "yours", 0.9384),
        ("Grazilaxx, Illithid Scholar", COMMANDER, "yours", 0.9013),
        ("Monk Gyatso", COMMANDER, "yours", 0.8831),
        # Wall of Tears ({1}{U}): the attacker it blocks returned, read once:
        # 0.8713 / 0.9034 / 0.9189 uses times the board's take of one of
        # their creatures, untimed (0.7010 / 0.5003 / 0.9304). Was 0.
        ("Wall of Tears", LIMITED, "theirs", 0.8713 * 0.7010),
        ("Wall of Tears", BRAWL, "theirs", 0.9034 * 0.5003),
        ("Wall of Tears", COMMANDER, "theirs", 0.9189 * 0.9304),
        # Crystallization ({G/U}{W} Aura): "When enchanted creature becomes
        # the target of a spell or ability, exile that creature." Once:
        # 0.8300 / 0.8533 / 0.8773 uses, the kill level on their side.
        ("Crystallization", LIMITED, "theirs", 0.8300 * KILL),
        ("Crystallization", COMMANDER, "theirs", 0.8773 * KILL),
        ("Crystallization", COMMANDER, "yours", 0.8773),
        # Gimli, Mournful Avenger ({1}{R}{G}): its fight read once (a
        # recovered reading): 0.9013 uses on Commander times an untimed
        # fight's take (0.9057 of theirs, 0.9388 of yours). Was 0.
        ("Gimli, Mournful Avenger", COMMANDER, "theirs", 0.9013 * 0.9057),
        ("Gimli, Mournful Avenger", COMMANDER, "yours", 0.9013 * 0.9388),
    ],
    ids=_id,
)
def test_gap_6_movers(name, board, side, hand):
    assert impact(test_card(name), board, side)[0] == pytest.approx(hand, abs=WITHIN)


# ── Gap 4: a toughness set to 0 ───────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "uses"),
    [(LIMITED, 0.7891), (BRAWL, 0.8034), (COMMANDER, 0.8650)],
    ids=_id,
)
def test_base_toughness_0_is_a_kill(board, uses):
    # Multiply by Zero ({1}{B} instant): "Target creature has base power and
    # toughness 0/0 until end of turn." Its toughness set to 0 (CR 613.4b)
    # puts it into its owner's graveyard (CR 704.5f): a two-mana removal
    # spell's arrival (the number's intermediate) times the kill level on
    # their side, 1.0 on yours. Was 0.
    card = test_card("Multiply by Zero")
    assert impact(card, board, "theirs")[0] == pytest.approx(uses * KILL, abs=WITHIN)
    assert impact(card, board, "yours")[0] == pytest.approx(uses, abs=WITHIN)
    assert removes_for_a_row(card, board)


# ── The removal labels' facts on the links this slice builds ──────────────────
# ``DeathLink.targeted`` by the shared read where the instruction is typed
# (``reads.effect_targets_object``) and by the recovery stage's marks where it
# is parked: the verb's own object a target (``TARGET_OBJECT``), never a mass
# object; a parked fight by its clause's ``TARGETED`` mark (a fight's only
# objects are the two creatures, CR 701.14a). ``DeathLink.ultimate`` by the
# unit, as every link carries it.


@pytest.mark.parametrize(
    ("name", "route", "reach", "targeted"),
    [
        # recovered damage to "any target" (CR 115.4, 115.10a): a target
        ("Keranos, God of Storms", "damage", "one", True),
        ("Keranos, God of Storms", "loyalty", "one", True),
        ("Keranos, God of Storms", "defense", "one", True),
        ("Zenith Flare", "damage", "one", True),
        # a recovered destroy of "target Aura attached to a creature"
        ("Devout Harpist", "destroy", "one", True),
        ("Argentum Masticore", "destroy", "one", True),
        # "destroy all Plains that weren't chosen": no target
        ("Raiding Party", "destroy", "all", False),
        # "You destroy four lands you control": no target
        ("Burning of Xinye", "destroy", "one", False),
        # "target player or planeswalker and each creature …": the
        # planeswalker is the target, each creature is not
        ("Bonfire of the Damned", "loyalty", "one", True),
        ("Bonfire of the Damned", "damage", "all", False),
        # "target creature and each other creature with the same name": the
        # target half is the target
        ("Homing Lightning", "damage", "one", True),
        ("Homing Lightning", "damage", "all", False),
        ("Izzet Staticaster", "damage", "one", True),
        # a parked fight of "up to one target creature you don't control"
        ("Gimli, Mournful Avenger", "fight", "one", True),
        ("Tolsimir, Friend to Wolves", "fight", "one", True),
        # "it fights Hans Eriksson": no target
        ("Hans Eriksson", "fight", "one", False),
        # "that permanent or player" after "Choose any target"
        ("Blast of Genius", "damage", "one", True),
        ("Blast of Genius", "loyalty", "one", True),
        # the creature fought, the second of two targets
        ("Joust", "fight", "one", True),
        ("Blizzard Brawl", "fight", "one", True),
        # the copy token's added "it fights up to one target creature"
        ("Aggressive Biomancy", "fight", "one", True),
        # "Destroy those creatures" after a group effect; "all permanents
        # attached to creatures": no target
        ("Day of Black Sun", "destroy", "all", False),
        ("End Hostilities", "destroy", "all", False),
        # "Target creature has base power and toughness 0/0"
        ("Multiply by Zero", "shrink", "one", True),
        # a trigger's own object moved: the creature that became a target, or
        # that this creature blocks, is not this ability's target
        ("Cowardice", "move", "one", False),
        ("Wall of Tears", "move", "one", False),
        ("Crystallization", "move", "one", False),
    ],
    ids=str,
)
def test_the_slices_links_carry_targeted(name, route, reach, targeted):
    links = [
        link
        for link in card_leave_links(test_card(name))
        if link.route == route and link.reach == reach
    ]
    assert links
    assert {link.targeted for link in links} == {targeted}


def test_a_recovered_link_of_an_ultimate_carries_it():
    # Karn, Living Legacy's [-7] (loyalty 4): the emblem's "deals 1 damage to
    # any target", every link of it
    links = [
        link
        for link in card_leave_links(test_card("Karn, Living Legacy"))
        if link.verb == "Unimplemented"
    ]
    assert {link.route for link in links} == {"damage", "loyalty", "defense"}
    assert all(link.ultimate and link.targeted for link in links)
    # and none of the slice's other links is one
    assert not any(
        link.ultimate for link in card_leave_links(test_card("Keranos, God of Storms"))
    )


# ── Fix round 1: what the review found ────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "side", "hand"),
    [
        # Combustion Man ({3}{R}{R}): "Whenever Combustion Man attacks, destroy
        # target permanent unless its controller has Combustion Man deal damage
        # to them equal to his power." On your own side the permanent is yours
        # and its controller you: the "unless" is your option, declined (the
        # owner's G58, as G110 REVISED applies it; CR 118.12a), so the destroy
        # happens in full. Read once (a recovered reading), a ceiling on the
        # attack trigger's own rate: 0.5820 / 0.5704 uses (the number's
        # intermediate) on Commander and Brawl, where the repeating reading
        # is larger; on limited the repeating reading, 0.3879, is smaller
        # than the once one (0.3899). Were 0.4074 / 0.3993 / 0.2715, the
        # condition value.
        (COMMANDER, "yours", 0.5820),
        (BRAWL, "yours", 0.5704),
        (LIMITED, "yours", 0.3879),
        # On another player's side it is that player's decision, at the one
        # condition value (0.70), as before: 0.5820 / 0.5704 / 0.3899 uses
        # times the board's take of one of their creatures, untimed (0.9304 /
        # 0.5003 / 0.7010).
        (COMMANDER, "theirs", 0.5820 * 0.9304 * 0.70),
        (BRAWL, "theirs", 0.5704 * 0.5003 * 0.70),
        (LIMITED, "theirs", 0.3899 * 0.7010 * 0.70),
    ],
    ids=_id,
)
def test_an_unless_its_controller_decides_is_yours_declined_on_your_side(
    board, side, hand
):
    card = test_card("Combustion Man")
    assert impact(card, board, side)[0] == pytest.approx(hand, abs=WITHIN)


def test_an_unless_its_controller_decides_is_a_decider_not_a_condition():
    # The record holds the "unless" as a decider who may be the controller
    # (the controller of the permanent destroyed), no condition: certain on
    # your share, another player's decision on theirs.
    for share, certain in (("you", True), ("another", False)):
        (link,) = [
            link
            for link in card_leave_links(test_card("Combustion Man"), share)
            if link.route == "destroy"
        ]
        assert not link.conditional
        assert link.certain is certain
