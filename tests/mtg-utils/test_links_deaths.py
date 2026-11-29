"""The "a creature dies" links and waits (``_analysis.links.deaths``), on real
cards (ADR-0056). A link carries facts, never a verdict; these pin the facts a
real card's text gives each route, each side, each delivery, and ``feeds``."""

from __future__ import annotations

from pathlib import Path

import pytest

from mtg_utils._analysis.links import death_rules, deaths
from mtg_utils._analysis.links.deaths import (
    EFFECT_ROUTES,
    NO_DEATH_EFFECTS,
    ROUTES,
    UNREAD_DEATH_EFFECTS,
    DeathLink,
    DeathWait,
    card_death_links,
    card_death_waits,
    card_leave_links,
    feeds,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[DeathLink, ...]:
    return card_death_links(test_card(name))


def _waits(name: str) -> tuple[DeathWait, ...]:
    return card_death_waits(test_card(name))


def _facts(link: DeathLink) -> tuple:
    """Every fact but the card's name."""
    return (
        link.route,
        link.whose,
        link.reach,
        link.role,
        link.delivery,
        link.repeatable,
        link.verb,
    )


# ── the roster gate ────────────────────────────────────────────────────────────


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is a death route, an
    effect that makes no creature die by itself, or one that can and isn't read
    yet. A new variant fails here until someone classifies it."""
    routes, quiet, unread = (
        set(EFFECT_ROUTES),
        set(NO_DEATH_EFFECTS),
        set(UNREAD_DEATH_EFFECTS),
    )
    assert not routes & quiet
    assert not routes & unread
    assert not quiet & unread
    assert routes | quiet | unread == set(EFFECT_VARIANTS)


def test_every_effect_that_kills_nothing_is_classified_for_leaving():
    """The leave side's gate: each effect that makes no creature die moves a
    permanent off the battlefield by a route the wider walk reads (a bounce, a
    tuck), by one it doesn't read yet (forage's Food, CR 701.61a), or moves
    none. A new variant placed among the quiet ones has to say which."""
    leave, unread, still = (
        set(deaths.LEAVE_ROUTES),
        set(deaths.UNREAD_LEAVE_EFFECTS),
        set(deaths.NO_LEAVE_EFFECTS),
    )
    assert not leave & unread
    assert not leave & still
    assert not unread & still
    assert leave | unread | still == set(NO_DEATH_EFFECTS)


def test_every_rule_row_is_placed():
    """The rules gate's rows point at something that exists: a route row at a
    route, a keyword row at a keyword whose row cites that rule's family, a
    restatement at another row. Every route but the definition itself (a direct
    move, CR 700.4) and a fight (damage, by CR 701.14a) has its rule in the
    gate, and so has every keyword."""
    rows = death_rules.RULES
    kinds = {kind for kind, _detail in rows.values()}
    assert kinds == {
        "route",
        "keyword",
        "node",
        "state",
        "restates",
        "other",
        "mention",
        "gap",
    }
    routes = {detail for kind, detail in rows.values() if kind == "route"}
    assert routes == set(ROUTES) - {"move", "fight"}
    keywords = {detail for kind, detail in rows.values() if kind == "keyword"}
    assert keywords == set(deaths.KEYWORD_SACRIFICES)
    for number, (kind, detail) in rows.items():
        if kind == "keyword":
            cited = deaths.KEYWORD_SACRIFICES[detail].rule.removeprefix("CR ")
            assert cited.rstrip("abcdefghijklmnopqrstuvwxyz") == number.rstrip(
                "abcdefghijklmnopqrstuvwxyz"
            )
        if kind == "restates":
            assert detail in rows
            assert rows[detail][0] != "restates"


def test_death_rules_match_the_newest_local_cr():
    """Every rule the gate's saved searches hit has a row, and no row is left
    over. Against the newest ``comprehensive-rules-*.txt`` a ``download-rules``
    left in the repo (none in CI: skipped): classify a rule a new Comprehensive
    Rules release adds, and drop one it removes."""
    from mtg_utils.rules_lookup import load_rules

    repo = Path(__file__).resolve().parents[2]
    found = sorted(repo.glob("*/comprehensive-rules-*.txt"), key=lambda p: p.name)
    if not found:
        pytest.skip("no Comprehensive Rules file downloaded in the repo")
    assert death_rules.rules_hit(load_rules(found[-1])) == set(death_rules.RULES)


def test_every_route_names_its_rule():
    assert {route for route, _reach in EFFECT_ROUTES.values()} <= set(ROUTES)
    assert set(deaths.RECOVERED_ROUTES.values()) <= set(ROUTES)
    assert all(rule.endswith("700.4") for rule, _certain in ROUTES.values())


# ── one card per route, side, reach, role and delivery ─────────────────────────


@pytest.mark.parametrize(
    ("name", "facts"),
    [
        # destroy: one creature, either side, a spell, once
        (
            "Doom Blade",
            ("destroy", "either", "one", "effect", "spell", False, "Destroy"),
        ),
        (
            "Wrath of God",
            ("destroy", "either", "all", "effect", "spell", False, "DestroyAll"),
        ),
        # sacrifice as a cost, yours, repeatable
        (
            "Viscera Seer",
            ("sacrifice", "yours", "one", "cost", "activated", True, "Sacrifice"),
        ),
        # an edict: their creature, a trigger that repeats
        (
            "Grave Pact",
            (
                "sacrifice",
                "theirs",
                "one",
                "effect",
                "triggered:dies",
                True,
                "Sacrifice",
            ),
        ),
        # the card itself, its own enters trigger: once
        (
            "Vexing Devil",
            (
                "sacrifice",
                "self",
                "one",
                "effect",
                "triggered:enters",
                False,
                "Sacrifice",
            ),
        ),
        # damage, one or all
        (
            "Lightning Bolt",
            ("damage", "either", "one", "effect", "spell", False, "DealDamage"),
        ),
        (
            "Pyroclasm",
            ("damage", "either", "all", "effect", "spell", False, "DamageAll"),
        ),
        ("Prey Upon", ("fight", "either", "one", "effect", "spell", False, "Fight")),
        # shrink: a -N/-N pump, -1/-1 counters on every creature
        ("Disfigure", ("shrink", "either", "one", "effect", "spell", False, "Pump")),
        (
            "Black Sun's Zenith",
            ("shrink", "either", "all", "effect", "spell", False, "PutCounterAll"),
        ),
        (
            "Massacre Wurm",
            ("shrink", "theirs", "all", "effect", "triggered:enters", False, "PumpAll"),
        ),
        # an activated ability whose cost sacrifices the card goes off once
        (
            "Bounty Agent",
            ("destroy", "either", "one", "effect", "activated", False, "Destroy"),
        ),
        # a static toughness reduction: all of theirs, or the one enchanted
        (
            "Elesh Norn, Grand Cenobite",
            ("shrink", "theirs", "all", "static", "static", True, "AddToughness"),
        ),
        (
            "Dead Weight",
            ("shrink", "either", "one", "static", "static", True, "AddToughness"),
        ),
    ],
)
def test_a_cards_link_facts(name, facts):
    assert facts in {_facts(link) for link in _links(name)}


def test_an_unparsed_clause_links_through_its_recovered_concept():
    """Whipkeeper's "deals damage to target creature equal to the damage already
    dealt to it this turn" is a clause phase leaves unparsed; the recovery
    stage's ``deal_damage`` concept stands in (``RECOVERED_ROUTES``). Its
    ``whose`` is the recovery stage's scope, not pinned here."""
    (link,) = _links("Whipkeeper")
    assert (link.route, link.role, link.delivery, link.repeatable, link.verb) == (
        "damage",
        "effect",
        "activated",
        True,
        "Unimplemented",
    )


def test_route_rule_and_certainty():
    """A destroy, a sacrifice or a move is certain; damage, a fight and a
    shrink kill only when the number is big enough (CR 704.5g / 704.5f)."""
    (blade,) = _links("Doom Blade")
    assert (blade.rule, blade.certain) == ("CR 701.8a + 700.4", True)
    (bolt,) = _links("Lightning Bolt")
    assert (bolt.rule, bolt.certain) == ("CR 704.5g + 701.8a + 700.4", False)
    (shrink,) = _links("Disfigure")
    assert (shrink.rule, shrink.certain) == ("CR 704.5f + 700.4", False)


def test_a_counted_shrink_is_read():
    """A counted negative toughness is a shrink too (``reads.negative_pt_field``):
    Mutilate's "All creatures get -1/-1 until end of turn for each Swamp you
    control"."""
    facts = {_facts(link) for link in _links("Mutilate")}
    assert ("shrink", "either", "all", "effect", "spell", False, "PumpAll") in facts


def test_a_granted_ability_links():
    """Wolfhunter's Quiver's equipped creature has "{T}: This creature deals 1
    damage to any target" (CR 113.1a: abilities can be granted by effects)."""
    facts = {_facts(link) for link in _links("Wolfhunter's Quiver")}
    assert (
        "damage",
        "either",
        "one",
        "effect",
        "granted:activated",
        True,
        "DealDamage",
    ) in facts


@pytest.mark.parametrize(
    ("name", "keyword", "facts"),
    [
        ("Silumgar Butcher", "Exploit", ("yours", "effect", "triggered:enters")),
        ("Elder Deep-Fiend", "Emerge", ("yours", "cost", "cost")),
        ("Patron of the Kitsune", "Offering", ("yours", "cost", "cost")),
        ("Wren's Run Packmaster", "Champion", ("self", "effect", "triggered:enters")),
        ("Rot-Curse Rakshasa", "Decayed", ("self", "effect", "triggered:attacks")),
        ("Star Athlete", "Blitz", ("self", "effect", "delayed")),
        ("Impulsive Pilferer", "Encore", ("yours", "effect", "activated")),
    ],
)
def test_a_keywords_sacrifice(name, keyword, facts):
    (link,) = [link for link in _links(name) if link.verb == keyword]
    assert (link.route, link.whose, link.role, link.delivery) == ("sacrifice", *facts)
    assert link.rule.startswith(deaths.KEYWORD_SACRIFICES[keyword].rule)
    assert link.repeatable is False


@pytest.mark.parametrize(
    ("name", "facts"),
    [
        ("Mycoloth", ("Creature", "effect", "replacement")),
        ("Light 'Em Up", ("Creature", "cost", "spell")),
        ("Make Disappear", ("Creature", "cost", "spell")),
        ("Torch the Tower", ("Artifact", "cost", "spell")),
        ("Feasting Hobbit", ("Artifact", "effect", "replacement")),
    ],
)
def test_a_keyword_phase_types_as_a_node_is_one_sacrifice(name, facts):
    """Devour, casualty and bargain are typed by phase as the card's own
    ``Sacrifice`` node (a replacement's effect, the spell's additional cost):
    read as that node, one sacrifice and never a second link off the keyword.
    "Devour Food 3" sacrifices Foods (CR 702.82c; a Food is an artifact, CR
    205.3g), bargain an artifact, an enchantment or a token (CR 702.166a)."""
    links = [
        link
        for link in card_leave_links(test_card(name))
        if link.route == "sacrifice" and link.whose == "yours"
    ]
    (link,) = links
    assert (link.types[0], link.role, link.delivery) == facts
    assert link.verb == "Sacrifice"


def test_a_keyword_quality_types_what_it_sacrifices():
    """ "Artifact offering" (CR 702.48a: "sacrifice a [quality] permanent")
    sacrifices an artifact, no creature by itself: a leave link, no death
    link (Blast-Furnace Hellkite). "Goblin offering" sacrifices a creature."""
    card = test_card("Blast-Furnace Hellkite")
    (link,) = [link for link in card_leave_links(card) if link.verb == "Offering"]
    assert (link.types, link.creature) == (("Artifact",), False)
    assert not [
        link for link in _links("Blast-Furnace Hellkite") if link.verb == "Offering"
    ]
    (goblin,) = [
        link for link in _links("Patron of the Akki") if link.verb == "Offering"
    ]
    assert (goblin.types, goblin.creature) == (("Creature",), True)


def test_a_keyword_that_sacrifices_its_own_tokens_kills_no_other_creature():
    """Mobilize's Warriors are sacrificed at the next end step (CR 702.181a):
    a creature token of yours dies on every attack, and nothing else does. So
    it feeds a wait on any creature of yours and on a token, and neither a wait
    on a nontoken creature nor one on the card with the wait itself."""
    (link,) = [
        link for link in _links("Dalkovan Packbeasts") if link.verb == "Mobilize"
    ]
    assert (link.whose, link.delivery, link.repeatable, link.tokens_only) == (
        "yours",
        "triggered:attacks",
        True,
        True,
    )
    assert feeds(link, _wait("Zulaport Cutthroat", "dies"))
    assert feeds(link, _wait("Grismold, the Dreadsower", "dies"))
    assert not feeds(link, _wait("Ashling, the Limitless", "sacrificed"))
    assert not feeds(link, _wait("Kokusho, the Evening Star", "dies"))


def test_a_saga_creature_is_sacrificed_after_its_last_chapter():
    """CR 704.5s: a Saga whose lore counters reach its final chapter number is
    sacrificed by its controller, a state-based action no effect node carries.
    A Saga that is a creature dies that way."""
    (link,) = [link for link in _links("Summon: Valefor") if link.verb == "Saga"]
    assert (link.route, link.whose, link.delivery, link.repeatable) == (
        "sacrifice",
        "self",
        "state",
        False,
    )
    assert link.rule == "CR 704.5s + 701.21a + 700.4"
    assert not [link for link in _links("The Eldest Reborn") if link.verb == "Saga"]


# ── the legend rule (CR 704.5j) ────────────────────────────────────────────────


def test_a_copy_of_your_legendary_creature_makes_one_die():
    """Clone can enter as a copy of a legendary creature you control; you then
    choose one and the other is put into its owner's graveyard (CR 704.5j),
    which is dying (CR 700.4). Only if what it copies is legendary."""
    (link,) = _links("Clone")
    assert (link.route, link.whose, link.certain, link.rule) == (
        "legend",
        "yours",
        False,
        "CR 704.5j + 700.4",
    )
    assert link.verb == "BecomeCopy"


@pytest.mark.parametrize(
    "name",
    [
        "Spark Double",  # a copy "except it isn't legendary"
        "Helm of the Host",  # "except the token isn't legendary"
        "Kiki-Jiki, Mirror Breaker",  # "target nonlegendary creature you control"
        "Sakashima of a Thousand Faces",  # the legend rule doesn't apply to yours
    ],
)
def test_a_copy_that_gets_around_the_legend_rule_kills_nothing_by_it(name):
    assert not [link for link in _links(name) if link.route == "legend"]


def test_which_routes_get_past_indestructible():
    """CR 702.12b: an indestructible permanent can't be destroyed and ignores
    lethal damage. A sacrifice, toughness 0 and the legend rule are not
    destruction (CR 701.8b)."""
    assert set(ROUTES) >= deaths.PAST_INDESTRUCTIBLE
    assert not _links("Doom Blade")[0].past_indestructible
    assert not _links("Lightning Bolt")[0].past_indestructible
    assert _links("Disfigure")[0].past_indestructible
    assert _links("Viscera Seer")[0].past_indestructible
    assert _links("Clone")[0].past_indestructible


# ── who sacrifices (CR 701.21a) ────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "whose"),
    [
        # "At the beginning of each player's upkeep, that player sacrifices …"
        ("Braids, Cabal Minion", "either"),
        # "Each player … sacrifices all creatures they control"
        ("Living Death", "either"),
        # "Whenever an opponent searches their library, that player sacrifices …"
        ("Ob Nixilis, Unshackled", "theirs"),
        # combat damage to a player: that player sacrifices
        ("Demon of Loathing", "theirs"),
        # "Any number of target players each … sacrifice": you can be one
        ("Priest of Forgotten Gods", "either"),
        # "Any number of target opponents each sacrifice …"
        ("Will of the Abzan", "theirs"),
        # "Target opponent sacrifices a creature of their choice."
        ("Cruel Edict", "theirs"),
        # "Target player sacrifices a creature of their choice.": you can be it
        ("Diabolic Edict", "either"),
        # its -2 "Target player sacrifices", its -6 "That player sacrifices …"
        ("Liliana of the Veil", "either"),
        # "any player may sacrifice two creatures": you among them
        ("Prowling Pangolin", "either"),
        ("Smokestack", "either"),  # each player's upkeep
    ],
)
def test_whose_creature_a_sacrifice_kills(name, whose):
    edicts = [
        link
        for link in _links(name)
        if link.route == "sacrifice" and link.role == "effect" and link.whose != "self"
    ]
    assert edicts
    assert {link.whose for link in edicts} == {whose}


def test_your_own_sacrifice_cost_is_yours():
    (cost,) = [link for link in _links("Viscera Seer") if link.role == "cost"]
    assert cost.whose == "yours"


def test_a_saga_chapter_goes_off_once():
    """The Eldest Reborn's chapter I, "Each opponent sacrifices a creature or
    planeswalker": a chapter triggers as the lore counters reach its number
    (CR 715.2b), once."""
    (link,) = _links("The Eldest Reborn")
    assert (link.whose, link.delivery, link.repeatable) == (
        "theirs",
        "triggered:counter_added",
        False,
    )


def test_an_enters_or_attacks_trigger_repeats():
    """Korvold's "Whenever Korvold enters or attacks, sacrifice another
    permanent" goes off on each attack (``reads.unit_repeats(attacks_again=
    True)``)."""
    (link,) = _links("Korvold, Fae-Cursed King")
    assert (link.delivery, link.repeatable) == ("triggered:entersorattacks", True)


@pytest.mark.parametrize(
    ("name", "certain"),
    [
        # "any opponent may have it deal 4 damage to them. If a player does,
        # sacrifice this creature": the opponent decides
        ("Vexing Devil", False),
        # "its controller sacrifices a permanent … unless they pay {1}"
        ("Fade Away", False),
        # evoke's "if its evoke cost was paid": its controller decides
        ("Mulldrifter", True),
        # "sacrifice this creature unless you discard a card": its controller
        ("Masticore", True),
    ],
)
def test_a_sacrifice_another_player_decides_is_uncertain(name, certain):
    sacrifices = [link for link in _links(name) if link.route == "sacrifice"]
    assert sacrifices
    assert {link.certain for link in sacrifices} == {certain}


def test_a_sacrificed_artifact_type_is_no_creature():
    """Gilded Goose's "Sacrifice a Food": Food is an artifact type (CR
    205.3g), not a creature type (CR 205.3m), so its costs kill nothing."""
    assert _links("Gilded Goose") == ()


# ── waits ──────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "wait"),
    [
        ("Zulaport Cutthroat", ("dies", "yours", True, ("Creature",))),
        ("Blood Artist", ("dies", "any", True, ("Creature",))),
        ("Massacre Wurm", ("dies", "theirs", False, ("Creature",))),
        ("Doomed Traveler", ("dies", "self", False, ())),
        # an Equipment's equipped creature is yours (CR 702.6a)
        ("Skullclamp", ("dies", "yours", False, ("Creature",))),
        (
            "Halvar, God of Battle // Sword of the Realms",
            ("dies", "yours", False, ("Creature",)),
        ),
        # an Aura's: anyone's ("Enchant creature"), or the side its enchant
        # restriction names ("Enchant creature you control")
        ("Abduction", ("dies", "any", False, ("Creature",))),
        ("Necrogen Communion", ("dies", "yours", False, ("Creature",))),
        ("Mortician Beetle", ("sacrificed", "any", False, ("Creature",))),
        ("Silumgar Butcher", ("exploited", "any", False, ("Creature",))),
    ],
)
def test_a_cards_wait(name, wait):
    assert wait in {(w.event, w.whose, w.another, w.types) for w in _waits(name)}


def test_an_equipments_static_shrink_is_on_your_creature():
    """Skullclamp's "Equipped creature gets +1/-1": the equipped creature is
    yours (CR 702.6a); Dead Weight's "Enchant creature" can be anyone's."""
    (clamp,) = _links("Skullclamp")
    assert (clamp.route, clamp.whose, clamp.reach) == ("shrink", "yours", "one")
    (weight,) = _links("Dead Weight")
    assert weight.whose == "either"


@pytest.mark.parametrize(
    ("name", "event", "tokens"),
    [
        ("Gluttonous Guest", "sacrificed", True),  # "you sacrifice a Blood token"
        ("Ashling, the Limitless", "sacrificed", False),  # "a nontoken Elemental"
        ("Zulaport Cutthroat", "dies", None),
    ],
)
def test_a_wait_says_whether_it_watches_tokens(name, event, tokens):
    assert _wait(name, event).tokens is tokens


def test_a_sacrifice_wait_names_what_it_watches():
    """A sacrifice wait is kept whatever it watches; its types say what:
    Korvold's "Whenever you sacrifice a permanent"."""
    korvold = _wait("Korvold, Fae-Cursed King", "sacrificed")
    assert (korvold.whose, korvold.types) == ("yours", ("Permanent",))


def test_a_card_with_no_death_trigger_waits_for_nothing():
    assert _waits("Doom Blade") == ()


# ── feeds ──────────────────────────────────────────────────────────────────────


def _one(name: str, route: str) -> DeathLink:
    return next(link for link in _links(name) if link.route == route)


def _wait(name: str, event: str) -> DeathWait:
    return next(w for w in _waits(name) if w.event == event)


def test_a_destroyed_creature_was_not_sacrificed():
    """A sacrifice is its own act, its controller moving the permanent (CR
    701.21a); destruction comes only from a "destroy" effect or the lethal
    damage and deathtouch state-based actions (CR 701.8b). A destroy feeds no
    sacrifice wait."""
    beetle = _wait("Mortician Beetle", "sacrificed")
    assert not feeds(_one("Doom Blade", "destroy"), beetle)
    assert feeds(_one("Viscera Seer", "sacrifice"), beetle)


def test_feeds_reads_whose_creature_dies():
    yours = _wait("Zulaport Cutthroat", "dies")
    theirs = _wait("Massacre Wurm", "dies")
    anyone = _wait("Blood Artist", "dies")
    edict = _one("Grave Pact", "sacrifice")  # their creature
    outlet = _one("Viscera Seer", "sacrifice")  # your creature
    removal = _one("Doom Blade", "destroy")  # either
    assert not feeds(edict, yours)
    assert feeds(edict, theirs)
    assert feeds(outlet, yours)
    assert not feeds(outlet, theirs)
    assert feeds(removal, yours)
    assert feeds(removal, theirs)
    assert feeds(removal, anyone)


def test_the_card_itself_feeds_a_wait_on_yours_not_on_itself_elsewhere():
    devil = _one("Vexing Devil", "sacrifice")
    assert devil.whose == "self"
    assert feeds(devil, _wait("Zulaport Cutthroat", "dies"))
    # equipped by Skullclamp, the card itself is the creature it watches
    assert feeds(devil, _wait("Skullclamp", "dies"))
    assert not feeds(devil, _wait("Doomed Traveler", "dies"))


# ── a permanent leaves the battlefield ─────────────────────────────────────────


def _leaves(name: str) -> list[tuple]:
    return [
        (link.route, link.whose, link.reach, link.role, link.to, link.back, link.types)
        for link in card_leave_links(test_card(name))
    ]


@pytest.mark.parametrize(
    ("name", "facts"),
    [
        # a return to its owner's hand
        ("Unsummon", ("move", "either", "one", "effect", "hand", "", ("Creature",))),
        # exile, for good
        (
            "Swords to Plowshares",
            ("move", "either", "one", "effect", "exile", "", ("Creature",)),
        ),
        # exile until the card leaves: "until this enchantment leaves the battlefield"
        (
            "Oblivion Ring",
            (
                "move",
                "either",
                "one",
                "effect",
                "exile",
                "until_leaves",
                ("Permanent",),
            ),
        ),
        # a blink: your own creature, back at once
        (
            "Cloudshift",
            ("move", "yours", "one", "effect", "exile", "blink", ("Creature",)),
        ),
        # a tuck
        (
            "Chaos Warp",
            ("move", "either", "one", "effect", "library", "", ("Permanent",)),
        ),
        # a tuck phase types as a library position, not a zone change
        (
            "Excommunicate",
            ("move", "either", "one", "effect", "library", "", ("Creature",)),
        ),
        # every creature, to hands
        ("Evacuation", ("move", "either", "all", "effect", "hand", "", ("Creature",))),
        # a permanent that is no creature
        (
            "Naturalize",
            (
                "destroy",
                "either",
                "one",
                "effect",
                "graveyard",
                "",
                ("Artifact", "Enchantment"),
            ),
        ),
        # an opponent's permanent only
        (
            "Cyclonic Rift",
            ("move", "theirs", "one", "effect", "hand", "", ("Permanent",)),
        ),
    ],
)
def test_a_cards_leave_link(name, facts):
    assert facts in _leaves(name)


def test_a_card_in_another_zone_leaves_no_battlefield():
    """A move's target in a graveyard is no permanent: phase marks it with its
    zone. Regrowth returns a card from a graveyard, Cremate exiles one."""
    assert not card_leave_links(test_card("Regrowth"))
    assert not card_leave_links(test_card("Cremate"))


def test_a_sacrifice_cost_of_an_artifact_is_a_leave_link_and_no_death_link():
    """Krark-Clan Ironworks sacrifices an artifact: a permanent of yours leaves
    the battlefield, and the instruction names no creature."""
    (link,) = card_leave_links(test_card("Krark-Clan Ironworks"))
    assert (link.route, link.whose, link.role, link.types, link.creature) == (
        "sacrifice",
        "yours",
        "cost",
        ("Artifact",),
        False,
    )
    assert not _links("Krark-Clan Ironworks")


@pytest.mark.parametrize(
    "name",
    [
        "Doom Blade",
        "Wrath of God",
        "Viscera Seer",
        "Lightning Bolt",
        "Disfigure",
        "Clone",
        "Massacre Wurm",
        "Dalkovan Packbeasts",
        "Summon: Valefor",
        "Swords to Plowshares",
        "Naturalize",
        "Oblivion Ring",
        "Beast Within",
    ],
)
def test_the_death_links_are_one_slice_of_the_leave_links(name):
    """ "Dies" is one kind of leaving the battlefield (CR 700.4): the death
    links are the leave links that put a creature into a graveyard, no more
    and no fewer."""
    card = test_card(name)
    assert card_death_links(card) == tuple(
        link
        for link in card_leave_links(card)
        if link.to == "graveyard" and link.creature
    )


# ── damage to a planeswalker or a battle (CR 120.3c / 120.3h) ──────────────────


def test_damage_to_a_planeswalker_is_a_leave_link_and_no_death_link():
    """Lava Axe "deals 5 damage to target player or planeswalker": loyalty
    counters come off (CR 120.3c) and a planeswalker with loyalty 0 is put into
    its owner's graveyard (CR 704.5i). No creature is named."""
    (axe,) = card_leave_links(test_card("Lava Axe"))
    assert (axe.route, axe.rule, axe.certain, axe.types, axe.creature) == (
        "loyalty",
        "CR 120.3c + 704.5i + 700.4",
        False,
        ("Planeswalker",),
        False,
    )
    assert axe.past_indestructible
    assert not _links("Lava Axe")


def test_any_target_is_a_creature_a_planeswalker_or_a_battle():
    """CR 115.4: "any target" may be a creature, a player, a planeswalker or a
    battle. The creature link is the death link; the other two are their own."""
    routes = {link.route: link.types for link in card_leave_links(test_card("Shock"))}
    assert routes == {
        "damage": ("Creature",),
        "loyalty": ("Planeswalker",),
        "defense": ("Battle",),
    }
    assert [link.route for link in _links("Shock")] == ["damage"]


def test_damage_to_each_planeswalker_reaches_all():
    assert (
        "loyalty",
        "either",
        "all",
        "effect",
        "graveyard",
        "",
        ("Planeswalker",),
    ) in (_leaves("Magmaquake"))


def test_a_planeswalker_arm_says_whose_it_is():
    """ "Target opponent or planeswalker" (Fireblade Artist): the opponent arm
    names a player; the planeswalker is anyone's."""
    (walker,) = [
        link
        for link in card_leave_links(test_card("Fireblade Artist"))
        if link.route == "loyalty"
    ]
    assert walker.whose == "either"


# ── reach, sides and what an instruction names ─────────────────────────────────


@pytest.mark.parametrize(
    ("name", "reach"),
    [
        # "then sacrifices all creatures they control"
        ("Living Death", "all"),
        # "Each player sacrifices all permanents they control that are …"
        ("All Is Dust", "all"),
        # a fixed number
        ("Barter in Blood", "one"),
        # a count of something else: "for each black creature you control"
        ("Din of the Fireherd", "one"),
    ],
)
def test_a_sacrifice_of_every_match_reaches_all(name, reach):
    link = next(
        link
        for link in _links(name)
        if link.route == "sacrifice" and link.role == "effect"
    )
    assert link.reach == reach


def test_a_keep_some_sacrifice_names_its_filter_and_every_player():
    """Archfiend of Depravity's "chooses up to two creatures they control, then
    sacrifices the rest" names creatures by its filter, Cataclysm by its
    categories; each is every player's."""
    fiend = _one("Archfiend of Depravity", "sacrifice")
    assert (fiend.whose, fiend.reach, fiend.repeatable) == ("either", "all", True)
    assert _one("Cataclysm", "sacrifice").whose == "either"


def test_a_sweep_with_no_controller_is_either_sides():
    """Kindred Dominance's "Destroy all creatures that aren't of the chosen
    type" names no controller: the tree's default scope is no reading."""
    assert _one("Kindred Dominance", "destroy").whose == "either"


def test_an_it_is_the_object_the_chain_names():
    """Burning Cloak's "deals 2 damage to that creature" is the targeted
    creature. Galvanic Blast's "deals 4 damage instead" restates its one link."""
    cloak = _one("Burning Cloak", "damage")
    assert (cloak.whose, cloak.reach) == ("either", "one")
    assert [link.route for link in _links("Galvanic Blast")] == ["damage"]


def test_only_creatures_fight():
    """CR 701.14a: a fight is between creatures, whatever names them — "Then
    those creatures fight each other" (Longstalk Brawl)."""
    assert _one("Longstalk Brawl", "fight").whose == "either"


@pytest.mark.parametrize(
    ("name", "facts"),
    [
        # an Equipment is an artifact (CR 205.3g)
        (
            "Acid Web Spider",
            ("destroy", "either", "one", "effect", "graveyard", "", ("Artifact",)),
        ),
        # a Forest is a land (CR 205.3i)
        (
            "Acid Rain",
            ("destroy", "either", "all", "effect", "graveyard", "", ("Land",)),
        ),
        # a Rebel is a creature (CR 205.3m)
        (
            "Rebel Informer",
            ("move", "either", "one", "effect", "library", "", ("Creature",)),
        ),
    ],
)
def test_a_subtype_names_its_permanent_type(name, facts):
    assert facts in _leaves(name)


def test_a_destroyed_it_is_a_permanent_of_no_known_type():
    """CR 701.8a: only a permanent is destroyed. Call to the Void's "Destroy
    each creature chosen this way" is typed as a reference the tree doesn't
    type: a leave link, and no death link."""
    (link,) = card_leave_links(test_card("Call to the Void"))
    assert (link.route, link.reach, link.types, link.creature) == (
        "destroy",
        "all",
        (),
        False,
    )
    assert not _links("Call to the Void")


def test_a_triggers_it_is_the_object_that_set_it_off():
    """Sylvan Basilisk's "Whenever this creature becomes blocked by a creature,
    destroy that creature": the blocker, another player's creature (CR
    509.1a). Aether Flash's "Whenever a creature enters, this enchantment
    deals 2 damage to it": the creature the trigger watches."""
    basilisk = _one("Sylvan Basilisk", "destroy")
    assert (basilisk.whose, basilisk.types, basilisk.repeatable) == (
        "theirs",
        ("Creature",),
        True,
    )
    assert _one("Aether Flash", "damage").whose == "either"


# ── abilities handed out ───────────────────────────────────────────────────────


def test_a_granted_trigger_links():
    """Harmonic Sliver: "All Slivers have 'When this permanent enters, destroy
    target artifact or enchantment.'" """
    (link,) = card_leave_links(test_card("Harmonic Sliver"))
    assert (link.route, link.delivery, link.types) == (
        "destroy",
        "granted:triggered",
        ("Artifact", "Enchantment"),
    )


def test_an_ability_an_effect_hands_out_links():
    """Brawl: "Until end of turn, all creatures gain '{T}: This creature deals
    damage equal to its power to target creature.'" A one-shot spell hands it
    out, so it does not repeat."""
    (link,) = _links("Brawl")
    assert (link.route, link.delivery, link.repeatable) == (
        "damage",
        "granted:activated",
        False,
    )


def test_a_tokens_ability_links_and_its_own_sacrifice_does_not():
    """Maestros Diabolist's Devil has "When this token dies, it deals 1 damage
    to any target". Awakening Zone's Eldrazi Spawn has "Sacrifice this token:
    Add {C}", which the read does not take as the card's own sacrifice."""
    assert "damage" in {link.route for link in _links("Maestros Diabolist")}
    assert not _links("Awakening Zone")


def test_this_in_a_granted_ability_is_its_holder():
    """Goldspan Dragon: "Treasures you control have '{T}, Sacrifice this
    artifact: …'" sacrifices a Treasure of yours, never the Dragon. Basal
    Sliver's "All Slivers have 'Sacrifice this permanent: Add {B}{B}'" lets
    each Sliver's controller sacrifice it."""
    assert not _links("Goldspan Dragon")
    (treasure,) = card_leave_links(test_card("Goldspan Dragon"))
    assert (treasure.whose, treasure.types, treasure.role, treasure.creature) == (
        "yours",
        ("Artifact",),
        "cost",
        False,
    )
    sliver = _one("Basal Sliver", "sacrifice")
    assert (sliver.whose, sliver.delivery) == ("either", "granted:activated")


# ── toughness by other means ───────────────────────────────────────────────────


def test_a_switch_of_power_and_toughness_is_a_shrink():
    """CR 613.4d: the creature's toughness becomes its power; at power 0 it
    has toughness 0 (CR 704.5f)."""
    switch = _one("Twisted Image", "shrink")
    assert (switch.certain, switch.verb) == (False, "SwitchPT")


def test_a_toughness_reduction_handed_out_with_other_changes_is_a_shrink():
    """Flowstone Strike: "Target creature gets +1/-1 and gains haste until end
    of turn", which phase types as one conferred effect."""
    strike = _one("Flowstone Strike", "shrink")
    assert (strike.whose, strike.reach, strike.delivery) == ("either", "one", "spell")


def test_a_shrink_of_an_it_names_a_creature():
    """Flanking (CR 702.25a): "the blocking creature gets -1/-1 until end of
    turn", typed as the trigger's object. Only a creature has a toughness to
    lower, and the blocker is another player's (CR 509.1a)."""
    flank = _one("Benalish Cavalry", "shrink")
    assert (flank.whose, flank.types, flank.repeatable) == (
        "theirs",
        ("Creature",),
        True,
    )


def test_a_counted_static_reduction_is_a_shrink():
    """Quag Sickness: "Enchanted creature gets -1/-1 for each Swamp you
    control" (``reads.pt_mod_signs``)."""
    sick = _one("Quag Sickness", "shrink")
    assert (sick.role, sick.reach) == ("static", "one")


def test_damage_to_a_creatures_controller_kills_no_creature():
    """Chandra's Outrage "deals 4 damage to target creature and 2 damage to
    that creature's controller": one link, the creature's."""
    assert [link.route for link in _links("Chandra's Outrage")] == ["damage"]


# ── the numbers a link works with ──────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "route", "amount"),
    [
        ("Shock", "damage", 2),
        ("Slagstorm", "damage", 3),
        ("Disfigure", "shrink", 2),
        ("Massacre Wurm", "shrink", 2),
        ("Elesh Norn, Grand Cenobite", "shrink", 2),  # a static -2/-2
        ("Black Sun's Zenith", "shrink", None),  # X counters
        ("Quag Sickness", "shrink", None),  # counted off the board
        ("Doom Blade", "destroy", None),  # a route with no number
    ],
)
def test_a_link_says_the_number_it_works_with(name, route, amount):
    assert _one(name, route).amount == amount


def test_a_restated_it_keeps_the_first_number():
    """Galvanic Blast deals 2 damage, "4 damage instead" with metalcraft: one
    link, with the number the card always has."""
    (blast,) = _links("Galvanic Blast")
    assert blast.amount == 2


def test_an_activated_link_says_the_mana_each_use_asks():
    """Prodigal Sorcerer's {T} asks none; Pestilence's {B} asks one. A spell's
    cost is the card's, and a trigger asks nothing."""
    assert _one("Prodigal Sorcerer", "damage").mana == 0
    assert _one("Pestilence", "damage").mana == 1
    assert _one("Shock", "damage").mana is None
    assert _one("Massacre Wurm", "shrink").mana is None


def test_an_overloaded_spell_reaches_all():
    """CR 702.96a: cast for its overload cost, a spell's text has "each" for
    every "target". Cyclonic Rift returns one nonland permanent you don't
    control, or each of them."""
    reach = {
        (link.reach, link.verb, link.whose)
        for link in card_leave_links(test_card("Cyclonic Rift"))
    }
    assert reach == {("one", "Bounce", "theirs"), ("all", "Overload", "theirs")}
    assert {link.reach for link in _links("Damn")} == {"one", "all"}


def _own_sacrifices(name: str) -> list[DeathLink]:
    return [
        link
        for link in card_leave_links(test_card(name))
        if link.route == "sacrifice" and link.whose == "yours"
    ]


@pytest.mark.parametrize(
    ("name", "types", "delivery"),
    [
        # an alternative cost (CR 118.9): "You may sacrifice a nontoken blue
        # creature rather than pay this spell's mana cost"
        ("Flare of Denial", ("Creature",), "spell"),
        ("Fireblast", ("Land",), "spell"),
        # a keyword's cost: "Flashback—Sacrifice a creature" (CR 702.34a),
        # "Morph—Sacrifice another creature" (CR 702.37e: the morph cost is
        # paid to turn the face-down permanent face up)
        ("Cabal Therapy", ("Creature",), "spell"),
        ("Gift of Doom", ("Creature",), None),
        # a sacrifice paid to keep the permanent: "Cumulative
        # upkeep—Sacrifice a creature"
        ("Phyrexian Soulgorger", ("Creature",), None),
    ],
)
def test_a_sacrifice_paid_as_an_alternative_or_keyword_cost_is_a_link(
    name, types, delivery
):
    """A sacrifice the card's own text lets you pay in place of, or on top
    of, a mana cost is a sacrifice of your own permanent: a cost, whatever
    cost surface phase files it under."""
    links = [link for link in _own_sacrifices(name) if link.role == "cost"]
    assert links, name
    assert any(link.types == types for link in links), [link.types for link in links]
    if delivery:
        assert {link.delivery for link in links} == {delivery}


def test_a_keyword_the_card_hands_out_carries_its_sacrifice():
    """Casualty given to spells you cast (CR 702.153a: "you may sacrifice a
    creature with power N or greater"), devour on a token the card makes (CR
    702.82a), and a devour phase left unparsed: each is the keyword's own
    sacrifice, of a creature of yours."""
    anhelo = _own_sacrifices("Anhelo, the Painter")
    assert [(link.verb, link.delivery, link.repeatable) for link in anhelo] == [
        ("Casualty", "granted:cost", True)
    ]
    brood = _own_sacrifices("Dragon Broodmother")
    assert [(link.verb, link.delivery) for link in brood] == [
        ("Devour", "granted:token")
    ]
    assert brood[0].repeatable  # a token each upkeep
    thromok = _own_sacrifices("Thromok the Insatiable")
    assert [link.verb for link in thromok] == ["Devour"]


def test_a_sacrifice_of_a_token_names_a_permanent():
    """ "Sacrifice a token or a land" (West Wind Avatar): a token on the
    battlefield is a permanent of whatever type it is (CR 110.1), so the
    link names more than lands."""
    (link,) = _own_sacrifices("West Wind Avatar")
    assert set(link.types) == {"Land", "Permanent"}


def test_a_payment_to_keep_a_permanent_comes_due_at_each_upkeep():
    """ "Cumulative upkeep—Sacrifice a creature" (Phyrexian Soulgorger, CR
    702.24a) is a sacrifice at each of your upkeeps, not a cost of the cast."""
    (link,) = [
        link for link in _own_sacrifices("Phyrexian Soulgorger") if link.role == "cost"
    ]
    assert link.repeatable
    assert link.delivery == "triggered:phase"


# ── the 2026-11-29 review of the links against real cards ──────────────────────


def _leave_links(name: str) -> tuple[DeathLink, ...]:
    return card_leave_links(test_card(name))


@pytest.mark.parametrize("name", ["Anger of the Gods", "Lava Coil", "Torch the Tower"])
def test_exile_it_instead_kills_nothing(name):
    """ "If a creature dealt damage this way would die this turn, exile it
    instead" (CR 614.1a: "instead" makes a replacement effect): what the
    spell's damage would put into a graveyard is exiled, so no creature dies
    (Anger of the Gods' ruling). A leave link to exile, no death link."""
    assert not [link for link in _links(name) if link.role == "effect"]
    hits = [link for link in _leave_links(name) if link.route in ("damage", "loyalty")]
    assert hits
    assert {link.to for link in hits} == {"exile"}


@pytest.mark.parametrize(
    "name",
    [
        "Ohran Viper",
        "Stinkweed Imp",
        "Toxin Sliver",
        "Creepy Doll",
        "Frozen Solid",
        "Dwindle",
    ],
)
def test_the_creature_a_trigger_hit_is_a_creature(name):
    """ "Whenever this creature deals combat damage to a creature, destroy that
    creature" names the damaged creature (phase's ``EventTarget``, the
    trigger's ``valid_target``); "When enchanted creature blocks, destroy it"
    the creature the Aura is on (its enchant ability, CR 303.4a). Each is a
    creature: a death link."""
    (link,) = [link for link in _links(name) if link.route == "destroy"]
    assert (link.types, link.creature) == (("Creature",), True)


def test_a_coin_flip_outcome_is_conditional():
    """ "Flip a coin. If you win the flip, destroy that creature" (Creepy Doll):
    the destruction happens only on the flip's result (CR 705.2)."""
    (link,) = [link for link in _links("Creepy Doll") if link.route == "destroy"]
    assert link.conditional


@pytest.mark.parametrize("name", ["Kudzu", "Erosion"])
def test_an_auras_land_is_a_land(name):
    """An Aura's trigger on the land it enchants ("Enchant land": Kudzu's
    "destroy it", Erosion's "destroy that land") takes a land: a leave link
    typed Land, no death link."""
    (link,) = [link for link in _leave_links(name) if link.route == "destroy"]
    assert (link.types, link.creature) == (("Land",), False)
    assert not [link for link in _links(name) if link.route == "destroy"]


@pytest.mark.parametrize(
    ("name", "types", "to"),
    [
        ("Kiki-Jiki, Mirror Breaker", ("Creature",), "graveyard"),
        ("Feldon of the Third Path", ("Creature", "Artifact"), "graveyard"),
        ("Thatcher Revolt", ("Creature",), "graveyard"),
        ("Splinter Twin", ("Creature",), "exile"),
    ],
)
def test_the_tokens_a_card_just_made_are_its_own(name, types, to):
    """ "Create a token that's a copy of …. Sacrifice it at the beginning of the
    next end step" (Kiki-Jiki, Mirror Breaker; phase's ``LastCreated``), "Sacrifice
    those tokens" (Thatcher Revolt; ``TrackedSet``), and the copy an Aura's
    granted ability makes and exiles (Splinter Twin): the tokens it made, yours,
    and nothing else (``tokens_only``)."""
    (link,) = [
        link
        for link in _leave_links(name)
        if link.tokens_only and link.route != "legend"
    ]
    assert (link.whose, link.types, link.creature, link.to) == (
        "yours",
        types,
        True,
        to,
    )
    assert link.delivery == "delayed"


@pytest.mark.parametrize("name", ["Animate Dead", "Dance of the Dead"])
def test_the_creature_an_aura_returned_is_yours(name):
    """ "Return enchanted creature card to the battlefield under your control
    … When this Aura leaves the battlefield, that creature's controller
    sacrifices it": the creature entered under your control (CR 110.2), so its
    sacrifice is yours, of a creature card."""
    (link,) = [link for link in _links(name) if link.route == "sacrifice"]
    assert (link.whose, link.types, link.tokens_only) == ("yours", ("Creature",), False)


@pytest.mark.parametrize(
    "name", ["Banishing Light", "Banisher Priest", "Ixalan's Binding", "Oblivion Ring"]
)
def test_an_exile_until_this_leaves_comes_back(name):
    """ "Exile target … until this enchantment leaves the battlefield" (CR
    610.3) and Oblivion Ring's older pair of triggers: the exiled permanent
    returns when the card leaves (``reads.exiles_until_host_leaves``)."""
    (link,) = [link for link in _leave_links(name) if link.to == "exile"]
    assert link.back == "until_leaves"


def test_a_delayed_trigger_says_it_is_one():
    """A link a delayed triggered ability delivers (CR 603.7) says so, with how
    the ability that made it is delivered: Slave of Bolas' end-step sacrifice
    once per cast, Sneak Attack's once per activation; Massacre Girl's
    "Whenever a creature dies this turn" goes off on each death that turn."""
    (slave,) = [link for link in _links("Slave of Bolas") if link.route == "sacrifice"]
    assert (slave.delivery, slave.via, slave.repeatable) == ("delayed", "spell", False)
    (sneak,) = [link for link in _links("Sneak Attack") if link.route == "sacrifice"]
    assert (sneak.delivery, sneak.via, sneak.repeatable) == (
        "delayed",
        "activated",
        True,
    )
    first, second = _links("Massacre Girl")
    assert (first.delivery, first.refires) == ("triggered:enters", False)
    assert (second.delivery, second.via, second.refires) == (
        "delayed",
        "triggered:enters",
        True,
    )


def test_a_trigger_granted_to_a_group_repeats():
    """ "All Slivers have 'When this permanent enters, destroy target artifact
    or enchantment'" (Harmonic Sliver): each Sliver that enters fires its own
    (CR 603.2), so it goes off again while the card stays."""
    (link,) = _leave_links("Harmonic Sliver")
    assert (link.delivery, link.repeatable) == ("granted:triggered", True)


def test_the_card_sacrificing_itself_has_no_narrowing():
    """Heart Wolf's "sacrifice this creature" is the card itself, not the Dwarf
    its ability targets: no ``Subtype:Dwarf`` narrowing."""
    (link,) = [link for link in _links("Heart Wolf") if link.route == "sacrifice"]
    assert (link.whose, link.narrowed) == ("self", ())


def test_the_planeswalker_a_creature_attacks_is_theirs():
    """ "Deals 1 damage to the player or planeswalker it's attacking" (Hellrider):
    a planeswalker the defending player controls (CR 506.2)."""
    (link,) = [link for link in _leave_links("Hellrider") if link.route == "loyalty"]
    assert link.whose == "theirs"


def test_a_waits_narrowing_keeps_what_it_names():
    """A wait keeps what else its filter asks, with the value: "another
    non-Spirit creature" (Requiem Angel), "a black creature" and "a green
    creature" (Savra, Queen of the Golgari)."""
    (angel,) = _waits("Requiem Angel")
    assert angel.narrowed == ("Non:Spirit",)
    assert {w.narrowed for w in _waits("Savra, Queen of the Golgari")} == {
        ("HasColor:Black",),
        ("HasColor:Green",),
    }


def test_a_counter_narrowing_says_without():
    """ "Destroy each nonland permanent without a fate counter on it" (Oblivion
    Stone): the counter comparison and its kind."""
    (link,) = [
        link for link in _leave_links("Oblivion Stone") if link.verb == "DestroyAll"
    ]
    assert "Counters:EQ:0:fate" in link.narrowed


def test_a_coin_flip_edict_is_each_players():
    """ "Each player flips a coin. Each player whose coin comes up tails
    sacrifices a creature" (Goblin Assassin): an edict of each player, one
    creature each, on the flip's result."""
    (link,) = _links("Goblin Assassin")
    assert (link.reach, link.each_player, link.conditional) == ("one", True, True)


def test_an_exploit_payoff_fires_once():
    """ "When this creature exploits a creature" (Rot-Tide Gargantua) fires as
    its own exploit resolves (CR 702.110b), which triggers as it enters (CR
    702.110a): once."""
    (link,) = [link for link in _links("Rot-Tide Gargantua") if link.whose == "theirs"]
    assert link.repeatable is False


def test_exiling_a_creature_that_died_is_no_leave():
    """ "When the creature dies this turn, exile the creature" (Whippoorwill):
    it has died (CR 700.4) and is exiled out of a graveyard."""
    assert not _leave_links("Whippoorwill")


def test_a_mode_chosen_again_is_counted():
    """ "Choose three. You may choose the same mode more than once" (Fiery
    Confluence): its 1 damage to each creature can come three times in one cast
    (CR 700.2d)."""
    (link,) = [link for link in _links("Fiery Confluence") if link.route == "damage"]
    assert (link.amount, link.mode_times) == (1, 3)


def test_feeds_is_right_by_itself():
    """``feeds`` holds for any link and wait, whatever its caller filters: an
    "exploits" wait of the card's own is fed only by its own exploit (CR
    702.110b; Viscera Seer feeds no Sidisi's Faithful); a sacrifice wait on a
    creature by no Treasure (Goldspan Dragon, Smothering Abomination); a "dies"
    wait by no exile (Swords to Plowshares, Blood Artist; CR 700.4)."""
    sidisi = _wait("Sidisi's Faithful", "exploited")
    assert sidisi.by_self
    seer = next(link for link in _links("Viscera Seer") if link.role == "cost")
    assert not feeds(seer, sidisi)
    own = next(link for link in _links("Sidisi's Faithful") if link.verb == "Exploit")
    assert feeds(own, sidisi)
    treasure = next(
        link for link in _leave_links("Goldspan Dragon") if link.route == "sacrifice"
    )
    assert not feeds(treasure, _wait("Smothering Abomination", "sacrificed"))
    swords = next(
        link for link in _leave_links("Swords to Plowshares") if link.to == "exile"
    )
    assert not feeds(swords, _wait("Blood Artist", "dies"))
