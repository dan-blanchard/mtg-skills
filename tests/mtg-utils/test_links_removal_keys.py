"""The removal lanes as views over the links (ADR-0070, "the removal lanes
become labels", parts one to three): the ``exile_until_leaves``,
``exile_removal`` and ``fight_makers`` keys, the ``land_destruction`` subjects,
``bounce_tempo`` and ``removal`` are emitted by their views in
``labels.KEY_VIEWS``, and a card whose clause the links do not read keeps its key
by a bridge-ledger row. Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.bridge_ledger import bridge_fires, bridges_for
from mtg_utils._analysis.lanes.graveyard_lifeloss import _fight_makers
from mtg_utils._analysis.lanes.mana_and_wipes import _exile_removal
from mtg_utils._analysis.lanes.removal_tutors import _land_destruction, _removal
from mtg_utils._analysis.lanes.stax_and_tempo import _exile_until_leaves
from mtg_utils._analysis.lanes.triggers_damage import _bounce_tempo
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.labels import (
    card_key_view_links,
    damages_one,
    key_view_links,
    land_removal_kinds,
    removes_its_aura_target,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card, test_signals
from mtg_utils.theme_presets import get_preset
from mtg_utils.twohg_scan import classify_card


def _served(name: str, key: str) -> set[tuple[str, str]]:
    return {(s.scope, s.subject) for s in test_signals(name) if s.key == key}


# ── exile_until_leaves ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "exile another target nonland permanent until this enchantment leaves
        # the battlefield"
        "Banishing Light",
        # in by the label: "exile each nonland permanent with mana value 2 or less
        # until this enchantment leaves the battlefield" (CR 610.3), every one its
        # filter names
        "Temporary Lockdown",
        "Consulate Crackdown",
        # kept by a ledger row: "Whenever a creature deals combat damage to you, if
        # Hixus entered this turn, exile that creature until Hixus leaves the
        # battlefield" (an event whose object the links do not read)
        "Hixus, Prison Warden",
        # kept by a ledger row: "exile a nonland card from their hand or the chosen
        # creature until Cloak and Dagger leave the battlefield"
        "Cloak and Dagger, Entwined",
    ],
)
def test_an_o_ring_exile_is_exile_until_leaves(name):
    assert _served(name, "exile_until_leaves") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "exile any number of non-Angel creatures you control until this creature
        # leaves the battlefield": your own creatures, a delayed blink (the owner's
        # decision of 2026-12-13), no removal
        "Glorious Protector",
        # "Exile that card until this creature leaves the battlefield": a card in
        # an opponent's hand, no permanent (CR 400.1)
        "Brain Maggot",
        # "Whenever you sacrifice another creature, exile it": the card in a
        # graveyard, no permanent
        "Prowling Geistcatcher",
    ],
)
def test_an_exile_of_no_permanent_of_another_player_is_not(name):
    assert not _served(name, "exile_until_leaves")


def test_exile_until_leaves_rows_fire_on_their_pins():
    rows = bridges_for("exile_until_leaves")
    assert {pin for row in rows for pin in row.pins} == {
        "Hixus, Prison Warden",
        "Cloak and Dagger, Entwined",
    }


def _ledger_kept(card: dict, key: str) -> bool:
    return any(
        bridge_fires(row.bridge_id, tree)
        for row in bridges_for(key)
        for tree in trees_for(card, bulk=card)
    )


def test_the_until_leaves_lane_and_its_view_agree_on_every_snapshot_card():
    """The lane emits per face exactly where the card's links hold a link in the
    key's view: the per-tree and per-card forms read one fact."""
    for card in snapshot_records():
        lane = any(_exile_until_leaves(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "exile_until_leaves")), card[
            "name"
        ]


def test_the_until_leaves_key_is_its_view_or_a_ledger_row():
    for name in ("Banishing Light", "Hixus, Prison Warden", "Glorious Protector"):
        card = test_card(name)
        served = bool(_served(name, "exile_until_leaves"))
        view = bool(card_key_view_links(card, "exile_until_leaves"))
        assert served == (view or _ledger_kept(card, "exile_until_leaves")), name


# ── exile_removal ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Swords to Plowshares",
        # in by the label: "If that permanent is black, exile it instead" (a
        # conditional exile)
        "Divine Smite",
        # in by the label: a granted "you may exile target creature an opponent
        # controls until this creature leaves the battlefield"
        "Constricting Sliver",
        # in by the label: "each player chooses two nontoken, non-Vehicle creatures
        # they control. Exile them" (a forced exile, out of the edict key)
        "Foreboding Steamboat",
        # kept by a ledger row: a parked "if it's enchanted, exile target permanent"
        "Krond the Dawn-Clad",
        # kept by a ledger row: a parked "For each other player, exile up to one
        # target creature that player controls"
        "Kaya, Spirits' Justice",
        # kept by a ledger row: "Metalcraft — If you control three or more
        # artifacts, exile that creature" (an ability of its own)
        "Dispatch",
        # kept by a ledger row: "6 — Exile it" (a die row of its own)
        "Six-Sided Die",
    ],
)
def test_a_single_target_exile_is_exile_removal(name):
    assert _served(name, "exile_removal") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "Exile target creature you control, then return that card to the
        # battlefield": a blink, no removal
        "Cloudshift",
        # "exile target player's graveyard": no permanent
        "Bojuka Bog",
        # "[-6]: Exile target nonland permanent." with loyalty 4: an ultimate, out
        # of the removal keys (the coordinator's G118)
        "Gideon Blackblade",
    ],
)
def test_a_blink_a_graveyard_exile_and_an_ultimate_are_not_exile_removal(name):
    assert not _served(name, "exile_removal")


def test_exile_removal_rows_fire_on_their_pins():
    assert {pin for row in bridges_for("exile_removal") for pin in row.pins} == {
        "Krond the Dawn-Clad",
        "O-Kagachi, Vengeful Kami",
        "Stalking Leonin",
        "Time to Reflect",
        "Kaya, Spirits' Justice",
        "Dispatch",
        "Six-Sided Die",
    }


def test_the_exile_removal_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_exile_removal(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "exile_removal")), card["name"]


# ── fight_makers ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Prey Upon",
        # the copy token's "it fights up to one target creature you don't
        # control" and two choices fighting each other, links since the link gaps
        "Aggressive Biomancy",
        "Blizzard Brawl",
        "Joust",
        # kept by a ledger row: a parked "When this ability resolves for the third
        # time this turn, Gimli fights up to one target creature you don't control"
        "Gimli, Mournful Avenger",
        # kept by a ledger row: the "instead" copy's added fight
        "Mythos of Illuna",
        # kept by a ledger row: the Aftermath half phase has no record of
        "Prepare // Fight",
    ],
)
def test_a_fight_with_another_players_creature_is_fight_makers(name):
    assert _served(name, "fight_makers") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "{2}: This creature fights another target creature you control": both
        # fighters yours, no removal
        "Golden Guardian // Gold-Forge Garrison",
        # "it fights Hans Eriksson": a creature card of yours fights Hans
        "Hans Eriksson",
        # "[-8]: You get an emblem with 'Whenever a creature you control enters, you
        # may have it fight target creature.'": an ultimate (G118)
        "Kiora, Master of the Depths",
    ],
)
def test_a_fight_between_your_creatures_and_an_ultimates_are_not(name):
    assert not _served(name, "fight_makers")


def test_a_fight_between_two_blockers_keeps_its_subject():
    # "Target blocking creature fights another target blocking creature."
    assert _served("Dissension in the Ranks", "fight_makers") == {("you", "blockers")}


def test_fight_makers_rows_fire_on_their_pins():
    assert {pin for row in bridges_for("fight_makers") for pin in row.pins} == {
        "Gimli, Mournful Avenger",
        "Mythos of Illuna",
        "Prepare // Fight",
    }


def test_the_fight_lane_and_its_view_agree_on_every_snapshot_card():
    for card in snapshot_records():
        lane = any(_fight_makers(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "fight_makers")), card["name"]


# ── land_destruction: destroy / exile / bounce / tuck ─────────────────────────

_LAND_REMOVAL_SUBJECTS = frozenset({"destroy", "exile", "bounce", "tuck"})


def _land_subjects(name: str) -> set[str]:
    return {
        subject
        for scope, subject in _served(name, "land_destruction")
        if scope == "you" and subject in _LAND_REMOVAL_SUBJECTS
    }


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("Stone Rain", {"destroy"}),
        # in by the label: an Aura's "When enchanted land becomes tapped, destroy
        # it" (a land another player may control)
        ("Kudzu", {"destroy"}),
        # in by the label: "For each land, destroy that land unless any player pays
        # 1 life"
        ("Cleansing", {"destroy"}),
        # in by the label: "Whenever a land is tapped for mana, return it to its
        # owner's hand"
        ("Storm Cauldron", {"bounce"}),
        # "Whenever a player taps a land for mana, if it's not that player's turn,
        # destroy that land": the trigger's own land, a link
        ("Price of Glory", {"destroy"}),
        # the parked "Then destroy all Plains that weren't chosen this way by any
        # player", a recovered link
        ("Raiding Party", {"destroy"}),
    ],
)
def test_a_land_another_player_can_control_leaving_is_land_destruction(name, kinds):
    assert _land_subjects(name) == kinds


def test_an_ultimates_land_destruction_is_out_of_the_key():
    # Ajani Vengeant, loyalty 3: "[-7]: Destroy all lands target player
    # controls." — the card's one land link is an ultimate (the coordinator's
    # G118), so the key takes none.
    links = card_leave_links(test_card("Ajani Vengeant"))
    lands = [link for link in links if "Land" in link.types]
    assert lands
    assert all(link.ultimate for link in lands)
    assert not land_removal_kinds(links)
    assert not _land_subjects("Ajani Vengeant")


def test_a_land_sacrifice_and_a_land_loss_payoff_stay_their_own_reads():
    # "Each player sacrifices four lands of their choice" (Wildfire) is the edict
    # walk's subject; "Whenever a land is put into a graveyard from the
    # battlefield" (Dingus Egg) the punisher's
    assert ("you", "sacrifice") in _served("Wildfire", "land_destruction")
    assert ("you", "punish") in _served("Dingus Egg", "land_destruction")


def test_the_land_lane_and_its_view_agree_on_every_snapshot_card():
    """The lane's four removal subjects per face are exactly the subjects the
    card's links in the view hold."""
    for card in snapshot_records():
        lane = {
            s.subject
            for tree in trees_for(card, bulk=card)
            for s in _land_destruction(tree)
            if s.subject in _LAND_REMOVAL_SUBJECTS
        }
        view = set(land_removal_kinds(card_key_view_links(card, "land_destruction")))
        assert lane == view, card["name"]


# ── bounce_tempo ───────────────────────────────────────────────────────────────

_BOUNCE_LEDGER_PINS = frozenset(
    {
        "Barrin's Spite",
        "Run Away Together",
        "Planar Overlay",
        "Summon: Valefor",
        "Contempt",
        "Dissipation Field",
        "Decoy Gambit",
        "Raise the Palisade",
        "Consuming Tide",
        "Psychic Pickpocket",
    }
)


@pytest.mark.parametrize(
    "name",
    [
        "Unsummon",
        # mass bounces stay in the key (the coordinator's G118 and G120): "Return
        # all creatures to their owners' hands"; "Return all attacking creatures to
        # their owner's hand"; "Each player returns a creature they control to its
        # owner's hand"
        "Evacuation",
        "Aetherize",
        "Curfew",
        *sorted(_BOUNCE_LEDGER_PINS),
    ],
)
def test_a_return_to_hand_of_another_players_permanent_is_bounce_tempo(name):
    assert _served(name, "bounce_tempo") == {("you", "")}


@pytest.mark.parametrize(
    "name",
    [
        # "Whenever you attack, up to one target attacking creature can't be
        # blocked this turn. Return that creature to its owner's hand": an
        # attacking creature is yours (CR 508.1a)
        "Alora, Merry Thief",
        # "{6}, {T}: Return target permanent you both own and control to your hand"
        "Obelisk of Undoing",
        # 'All Slivers have "Pay 2 life: Return this permanent to its owner's
        # hand."': only a Sliver's own controller can activate it (CR 602.2), so
        # an opponent's Sliver leaves only by that opponent's choice (the owner's
        # ruling of 2026-12-14, "Out")
        "Hibernation Sliver",
        # "Return one or two target creatures and/or enchantments you own to your
        # hand": a permanent you own is read as yours, a rescue (the owner's
        # ruling of 2026-12-14, "Yours, everywhere")
        "Get Out",
        # "At the beginning of the next end step, if you haven't cast the card,
        # return it to its owner's hand": a card in exile, no permanent (CR 110.1)
        "Psychic Theft",
        # "When that creature dies this turn, return that card to its owner's
        # hand": a card in a graveyard
        "Together Forever",
        # the card returning itself (Blinking Spirit) and a dies trigger's recall
        # (Rancor) stay out, as before
        "Blinking Spirit",
        "Rancor",
    ],
)
def test_a_return_of_your_own_permanent_or_of_a_card_is_not(name):
    assert not _served(name, "bounce_tempo")


def test_bounce_tempo_rows_fire_on_their_pins():
    assert {
        pin for row in bridges_for("bounce_tempo") for pin in row.pins
    } == _BOUNCE_LEDGER_PINS
    for row in bridges_for("bounce_tempo"):
        for pin in row.pins:
            card = test_card(pin)
            assert not card_key_view_links(card, "bounce_tempo"), pin
            assert any(
                bridge_fires(row.bridge_id, tree) for tree in trees_for(card, bulk=card)
            ), (row.bridge_id, pin)


def test_the_bounce_lane_and_its_view_agree_on_every_snapshot_card():
    """The lane emits per face exactly where the card's links hold a link in
    the view, a mass bounce's among them."""
    for card in snapshot_records():
        lane = any(_bounce_tempo(tree) for tree in trees_for(card, bulk=card))
        assert lane == bool(card_key_view_links(card, "bounce_tempo")), card["name"]


# ── removal ────────────────────────────────────────────────────────────────────

_REMOVAL_LEDGER_PINS = frozenset(
    {
        "Argentum Masticore",
        "Chomping Mastasaur",
        "Keranos, God of Storms",
        "Magma Pummeler",
        "Ian the Reckless",
        "Morgue Burst",
        "Mount Velus Manticore",
        "Niv-Mizzet, Guildpact",
        "Porcuparrot",
        "Rumbling Aftershocks",
        "Sentinel Tower",
        "Voracious Dragon",
        "Zenith Flare",
        "Brightflame",
        "Combo Attack",
        "Shackles of Treachery",
        "Callidus Assassin",
        "Evil Twin",
        "Grim Contest",
        "Mega Flare",
        "Sonar Strike",
        "Insult // Injury",
        "Tetsuo, Imperial Champion",
    }
)
#: The ledger pins whose removal is a destroy, not damage (no ``damage`` twin).
_REMOVAL_LEDGER_DESTROYS = frozenset(
    {"Argentum Masticore", "Shackles of Treachery", "Callidus Assassin", "Evil Twin"}
)


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        # "Destroy target creature."
        ("Murder", {"", "target"}),
        # "Shock deals 2 damage to any target." (CR 115.4)
        ("Shock", {"", "target", "damage"}),
        # "Put target attacking creature on the bottom of its owner's library."
        ("Condemn", {"", "target"}),
        # in by the label, untargeted: "Whenever this creature deals combat damage
        # to a creature, destroy that creature at end of combat" (the owner's
        # decision of 2026-12-12: untargeted, combat-tied kills are in the key)
        ("Ohran Viper", {""}),
        # "Whenever a creature enters, this enchantment deals 2 damage to it."
        ("Aether Flash", {"", "damage"}),
        # an Aura's kill of the creature it enchants: the Aura spell targets it
        # as it is cast (CR 115.1b; the coordinator's G132 (1)): "If that card is
        # a land card, destroy that creature."
        ("Paroxysm", {"", "target"}),
        # in by the label, a delayed kill of a target: "Target creature gains
        # trample ... At the beginning of the next end step, destroy that creature
        # if it attacked this turn" (the coordinator's G119 (1): targeted)
        ("Berserk", {"", "target"}),
        # in by the view: "[-2]: Target creature's controller sacrifices it" (a
        # target its controller must sacrifice, the coordinator's G125 (4); CR
        # 701.21a)
        ("Sarkhan the Mad", {"", "target"}),
        ("Mercy Killing", {"", "target"}),
        *(
            (
                pin,
                {"", "target"}
                | ({""} if pin in _REMOVAL_LEDGER_DESTROYS else {"damage"}),
            )
            for pin in sorted(_REMOVAL_LEDGER_PINS)
        ),
    ],
)
def test_one_permanent_of_another_player_removed_is_removal(name, subjects):
    assert _served(name, "removal") == {("you", s) for s in subjects}


@pytest.mark.parametrize(
    "name",
    [
        # out by the owner's decision of 2026-12-12 (damage that can only hit a
        # player or planeswalker), stood by on 2026-12-14: "Lava Axe deals 5 damage
        # to target player or planeswalker."; "Boros Charm deals 4 damage to target
        # player or planeswalker."
        "Lava Axe",
        "Boros Charm",
        # out by the rules: "{B}: Destroy target artifact, creature, or land you
        # control." (only your own permanent)
        "Rats of Rath",
        # "Counter target spell. ... put that card on your choice of the top or
        # bottom of its owner's library": a spell, no permanent (CR 701.6a)
        "Hinder",
        # an edict whose player picks stays the edict key's: "Target player
        # sacrifices a creature of their choice."
        "Diabolic Edict",
        # "Its controller may sacrifice it": their choice, not a sacrifice they
        # must make
        "Star Athlete",
    ],
)
def test_planeswalker_only_damage_own_permanents_and_picked_sacrifices_are_not(name):
    assert not _served(name, "removal")


def test_removal_rows_fire_on_their_pins():
    rows = bridges_for("removal")
    assert {pin for row in rows for pin in row.pins} == _REMOVAL_LEDGER_PINS
    assert {row.subject for row in rows} == {"", "target", "damage"}
    for row in rows:
        for pin in row.pins:
            card = test_card(pin)
            assert not card_key_view_links(card, "removal"), pin
            assert any(
                bridge_fires(row.bridge_id, tree) for tree in trees_for(card, bulk=card)
            ), (row.bridge_id, pin)


def test_the_removal_lane_and_its_view_agree_on_every_snapshot_card():
    """The lane emits per face exactly where the card's links hold a link in the
    view, its ``target`` subject exactly where one of them is targeted or takes
    the object the card's own Aura spell targets, and its ``damage`` subject
    exactly where one deals damage."""
    for card in snapshot_records():
        for tree in trees_for(card, bulk=card):
            idents = {s.subject for s in _removal(tree)}
            view = key_view_links(tree, "removal")
            assert ("" in idents) == bool(view), card["name"]
            assert ("target" in idents) == any(
                link.targeted or removes_its_aura_target(tree, link) for link in view
            ), card["name"]
            assert ("damage" in idents) == any(map(damages_one, view)), card["name"]


@pytest.mark.parametrize(
    ("name", "in_count"),
    [
        ("Murder", True),
        ("Lightning Bolt", True),
        ("Condemn", True),
        ("Chaos Warp", True),
        ("Sarkhan the Mad", True),
        # in the key, not in the count (the owner's decision of 2026-12-14,
        # "targeted removal only"): "When this creature blocks a creature, destroy
        # both creatures"; 'All creatures have "At the beginning of your upkeep,
        # destroy this creature unless you pay {1}."'
        ("Ohran Viper", False),
        ("Alaborn Zealot", False),
        ("The Tabernacle at Pendrell Vale", False),
        ("Lava Axe", False),
        # an Aura spell targets the creature it enchants (CR 115.1b): "If that
        # card is a land card, destroy that creature" (the coordinator's G132 (1))
        ("Paroxysm", True),
    ],
)
def test_the_removal_preset_counts_targeted_removal(name, in_count):
    assert get_preset("removal").matches(test_card(name)) is in_count


@pytest.mark.parametrize(
    ("name", "burn"),
    [
        # damage that can hit a player (the owner's ruling of 2026-12-14, "Damage
        # that can hit a player"): "Lightning Bolt deals 3 damage to any target."
        ("Lightning Bolt", True),
        # "Whenever another creature you control enters, Purphoros deals 2 damage
        # to each opponent."
        ("Purphoros, God of the Forge", True),
        # "Earthquake deals X damage to each creature without flying and each
        # player."
        ("Earthquake", True),
        # "Lava Axe deals 5 damage to target player or planeswalker."
        ("Lava Axe", True),
        # damage that can only hit creatures is removal or a board wipe, no burn:
        # "Abrade deals 3 damage to target creature."
        ("Abrade", False),
        # "Blasphemous Act deals 13 damage to each creature."
        ("Blasphemous Act", False),
        ("Pyroclasm", False),
        # a destroy is no burn: "Destroy target creature."
        ("Murder", False),
        # a fight is no burn: "Target creature you control fights target creature
        # you don't control"
        ("Prey Upon", False),
    ],
)
def test_the_burn_preset_is_damage_that_can_hit_a_player(name, burn):
    assert get_preset("burn").matches(test_card(name)) is burn


def test_a_damage_link_is_in_the_burn_view_and_a_destroy_is_not():
    assert any(map(damages_one, card_leave_links(test_card("Shock"))))
    assert not any(map(damages_one, card_leave_links(test_card("Murder"))))


@pytest.mark.parametrize("name", ["Lava Axe", "Boros Charm"])
def test_the_2hg_scan_keeps_a_reach_that_can_take_a_planeswalker(name):
    """Out of the ``removal`` key and the no-board count, damage to a target
    player or planeswalker keeps its 2HG removal reach (the coordinator's G125
    (2): the bucket's own subject)."""
    reach = classify_card(test_card(name))["removal_reach"]
    assert reach == {"walkers": True, "mv_floor": None}


def test_an_auras_kill_of_its_creature_is_the_removal_of_its_target():
    """Paroxysm ("If that card is a land card, destroy that creature"): the
    link takes the creature the Aura enchants and is not ``targeted`` (CR
    115.1b: "An Aura permanent doesn't target anything; only the spell is
    targeted"), and the key's ``target`` subject reads it as the removal of the
    Aura spell's target (the coordinator's G132 (1))."""
    card = test_card("Paroxysm")
    (tree,) = trees_for(card, bulk=card)
    (link,) = key_view_links(tree, "removal")
    assert link.on_host
    assert not link.targeted
    assert removes_its_aura_target(tree, link)
    assert classify_card(card)["removal_reach"] == {"walkers": False, "mv_floor": None}


def test_an_ultimates_emblem_puts_no_card_in_the_2hg_reach():
    """Chandra, Spark Hunter's only damage that can take a planeswalker is her
    [-7] emblem's "deals 3 damage to any target": an ultimate (G118), out of the
    2HG removal reach (the coordinator's G132 (3))."""
    row = classify_card(test_card("Chandra, Spark Hunter"))
    assert row is None or row["removal_reach"] is None
