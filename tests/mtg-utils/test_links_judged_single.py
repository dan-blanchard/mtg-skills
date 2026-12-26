"""Single cards the read-through's first judges found misread, a point a shape
(ADR-0070's amendment "a group is all of it"): real cards through the registry's entry on
limited, each inside a range around the figure worked by hand from the counted files."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import how_often
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._card_ir.trees import trees_for


def figures(name: str, family: str) -> dict[str, f.Figure]:
    card = testkit.test_card(name)
    return {
        one.part: one for one in f.figures_of(f.by_name(family), card, im.LIMITED, None)
    }


def value(name: str, family: str, part: str) -> float:
    one = figures(name, family).get(part)
    return one.value if one else 0.0


def near(got: float, by_hand: float, *, by: float = 0.03) -> bool:
    return abs(got - by_hand) <= by * abs(by_hand) + 0.001


def test_flying_and_double_strike_for_all_are_a_pump_of_all():
    """Flying Crane Technique, "They gain flying and double strike": each attacker deals
    its own power once more, so the counted instants that give all of them two or three
    power: .207 creatures and 1.672 life a seen copy, your own kept as those spells keep
    them (.025). It read Double Cleave's one creature: 1.492 life, .139 kept."""
    name = "Flying Crane Technique"
    assert near(value(name, "boost", "theirs, a trick's damage"), 1.672)
    assert near(value(name, "boost", "theirs, killed by a trick"), 0.207)
    assert near(value(name, "boost", "yours, kept by a trick"), 0.025, by=0.05)
    one = value("Double Cleave", "boost", "theirs, a trick's damage")
    assert near(one, 1.492)
    assert near(value("Double Cleave", "boost", "yours, kept by a trick"), 0.139)


def test_a_mode_that_gives_all_of_them_lifelink_gains_each_attackers_life():
    """Azorius Charm's first mode: .744 casts of such an instant a seen copy, .7 of whose
    creatures deal their damage, 2.2 power: 1.156 life for one creature; on a turn with
    an attack 1.6 creatures make it together: 1.87."""
    got = value("Azorius Charm", "boost", "yours, a trick's lifelink")
    assert near(got, 1.156 * 1.62)


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # .66 casts of a five-mana instant, on a turn whose attack is 1.8 creatures
        ("Flying Crane Technique", 0.66 * 1.82),
        # both extra combats untap the 1.8 that attacked
        ("Full Throttle", 0.66 * 1.82 * 2),
        # "untap those creatures" at 1.47 of your end steps, an attack or none: the
        # 1.02 that attacked on such a turn
        ("Virtue of Loyalty // Ardenvale Fealty", 1.47 * 1.02),
    ],
)
def test_an_untap_of_all_untaps_the_creatures_that_attacked(name, by_hand):
    assert near(value(name, "effect_events", "Untap: yours"), by_hand)


@pytest.mark.parametrize(
    ("name", "part", "by_hand"),
    [
        # 1.42 creatures of yours a seen copy, as a sweep of five or six mana meets
        # them, each away for .55 of the turns it would have stayed
        ("Crush of Tentacles", "yours", 1.42 * 0.55),
        # 1.17 of them, on the .747 of such casts that take the mode
        ("Season of Weaving", "yours", 1.17 * 0.55 * 0.747),
        # one of yours and one of theirs, a two-mana spell's: .51 of its turns
        ("Run Away Together", "yours", 0.789 * 0.51),
    ],
)
def test_your_own_creatures_returned_to_hand_are_away_not_dead(name, part, by_hand):
    assert near(value(name, "leave", part), by_hand)


# invariant: what you give up as a price was whole before
def test_a_price_and_a_death_of_your_own_stay_whole():
    """Damnation's own creatures are dead: 1.41 of them; only what comes back is read at
    its turns away."""
    assert near(value("Damnation", "leave", "yours"), 1.41)


def test_endure_is_counters_or_a_body_each_at_its_full_number():
    """Dusyut Earthcarver, "it endures 3" (CR 701.63a): three counters on a 4/4, all
    past size 6 (2.45 points), the 3/3 Spirit is a body beside its own 4/4 (8.03 points): 6.06. The two
    are options of one choice, never added."""
    card = testkit.test_card("Dusyut Earthcarver")
    whole, counters, token = vr.option_readouts(card, im.LIMITED)
    assert (counters.option.option, token.option.option) == (0, 1)
    assert counters.option.choice == token.option.choice
    held = {
        one.family: one.figures[0].value
        for each in (whole, counters, token)
        for one in each.families
        if one.figures
    }
    assert near(held["creature body"], 8.03)
    assert near(held["bodies made (no token)"], 6.06)
    assert near(held["boosts"], 2.45)


def test_an_endures_counters_keep_their_number_beside_the_token():
    """Fortress Kin-Guard endures 1: the counter on its own body (1.51), or a
    1/1 token from turn two or three (6.96)."""
    name = "Fortress Kin-Guard"
    assert near(value(name, "boost", "yours"), 1.514)
    assert near(value(name, "made body", "yours"), 6.96)


def test_what_an_opponent_alone_may_give_up_is_no_removal():
    """Compulsory Rest, "Enchanted creature has '{2}, Sacrifice this creature: You gain
    2 life'": only its controller can activate it (CR 602.2). The lock stands (.83
    casts), no creature is removed, and their 2 life is seldom gained: a tenth of the
    1.58 it would be at each cast."""
    name = "Compulsory Rest"
    assert value(name, "leave", "theirs") == 0
    assert near(value(name, "life", "theirs"), -0.158)
    assert near(value(name, "locks", "theirs: kept from attacking"), 0.83)


# invariant: an Aura's own retype read so before
def test_a_permanent_made_a_treasure_is_still_removed():
    """Minimus Containment: "it's no longer a creature" is the removal, whoever may
    sacrifice the Treasure."""
    assert near(value("Minimus Containment", "leave", "theirs"), 0.737)


def test_every_kind_an_event_names_brings_it():
    """Kíli, "Whenever another Dwarf or Equipment you control enters": a Dwarf on .135
    of your turns in the set that prints it, an Equipment no file counts at the ladder's
    tenth: .222 of them bring one, once a turn; it was the Dwarfs' alone, .248 cards."""
    got = value("Kíli the Resourceful", "draw", "yours")
    assert near(got, 0.248 * 0.222 / 0.135, by=0.05)


def events(name: str) -> list[how_often.Event]:
    """The events the card's triggers wait for."""
    (tree,) = trees_for(testkit.test_card(name))
    return [e for unit in tree.units if (e := how_often.event_of(tree, unit))]


def test_a_kind_beside_a_card_type_is_an_arm_of_its_own():
    """HYDRA Assault Robot, "another Villain and/or artifact you control enters": an
    artifact alone brought .78 damage; a Villain enters .7 times as often in the set
    that prints it: 1.32, a Villain that is an artifact in both counts (HIGH, said).
    Era of Innovation says the same the other way round."""
    name = "HYDRA Assault Robot"
    assert near(value(name, "life", "theirs"), 0.78 * 1.7)
    assert [e.row for e in events(name)] == ["enters:Subtype:Villain+enters_artifact"]
    (era,) = events("Era of Innovation")
    assert era.row == "enters_artifact+enters:Subtype:Artificer"


def test_an_untap_of_the_others_leaves_the_attacking_card_out():
    """Tori D'Avenant, "Untap each other white attacking creature you control": from own
    turn five on 1.6 to 1.9 creatures attack together, Tori among them, so .46 of what
    all of them would bring (.171), a fifth of your creatures white: .078. "Untap all
    attacking creatures" (Hellkite Charger) leaves nobody out."""
    name = "Tori D'Avenant, Fury Rider"
    assert near(value(name, "effect_events", "Untap: yours"), 0.171 * 0.46)
    scout = value("Copperhorn Scout", "effect_events", "Untap: yours")
    assert 0.5 < scout < 0.75  # 1.4 attacks a seen copy, .45 others on each
    (link,) = [
        lk
        for lk in card_effect_event_links(testkit.test_card("Hellkite Charger"))
        if lk.verb == "Untap"
    ]
    assert link.group == ("Attacking",)


def test_a_face_down_creature_enters_as_often_as_a_face_down_permanent():
    """Trail of Mystery, "a face-down creature you control enters": the ladder's seldom
    a turn, as Cryptid Inspector's "face-down permanent", over the 2.3 turns it is out
    after the one it comes on, .95 of them delivered: .222 cards. It read a tenth of
    every creature that enters: .186."""
    assert near(value("Trail of Mystery", "draw", "yours"), 0.1 * 2.33 * 0.95)
    first, _turned = events("Trail of Mystery")
    inspector, _turned = events("Cryptid Inspector")
    assert (first.row, first.of) == (inspector.row, inspector.of)


def test_an_untap_of_a_chosen_players_creatures_is_of_your_own():
    """Rustler Rampage, "Untap all creatures target player controls": you choose
    yourself. .77 casts, 1.64 attackers; nothing on their side."""
    held = figures("Rustler Rampage", "effect_events")
    assert near(held["Untap: yours"].value, 1.267)
    assert "Untap: theirs" not in held


def test_an_artifact_or_creature_of_yours_is_aimed_at_as_a_creature_is():
    """Vesuvan Duplimancy, "targets only a single artifact or creature you control":
    the counted spells aimed at your own creature, .07 a round, where it read .7 of all
    you cast. An artifact alone is no such row."""
    (event,) = events("Vesuvan Duplimancy")
    (leyline,) = events("Leyline of Resonance")
    assert (event.row, event.narrowed) == (leyline.row, False) == ("aimed:yours", False)
    assert 0.05 < sum(how_often.on_turn(event, im.LIMITED, 5)) < 0.1


def test_a_spell_that_targets_only_yours_is_the_count_of_those():
    """Leyline of Resonance, "targets only a single creature you control": the spells
    aimed at your own creature, .099 copies a seen copy; as every spell with a target of
    yours among others it would read .335."""
    got = value("Leyline of Resonance", "effect_events", "CopySpell: yours")
    assert near(got, 0.099)


def test_an_auras_own_creature_dies_whole_beside_the_others_share():
    """One with the Kami, "enchanted creature or another modified creature you control
    dies": .95 of your creatures die while it is out, a fifth of them modified (.19);
    the enchanted one on .31 of the seen copies, .06 of it in that fifth already (.25):
    .44 deaths of 2.13 power each. It read 1.34 with every creature, .38 with none of
    its own."""
    got = value("One with the Kami", "body", "yours")
    assert near(got, (0.19 + 0.25) * 2.13)


def test_a_row_of_several_creature_types_counts_each():
    """An outlaw is an Assassin, Mercenary, Pirate, Rogue or Warlock: five counted
    kinds, not the first of them."""
    (event,) = events("Vial Smasher, Gleeful Grenadier")
    kinds = ("Assassin", "Mercenary", "Pirate", "Rogue", "Warlock")
    assert event.row == "+".join(f"enters:Subtype:{kind}" for kind in kinds)


@pytest.mark.parametrize("name", ["Aang, Swift Savior", "Venser, Shaper Savant"])
def test_a_removal_that_may_take_a_spell_says_what_it_leaves_out(name):
    assert f.OR_A_SPELL in figures(name, "leave")["theirs"].words
    assert f.OR_A_SPELL not in figures("Run Away Together", "leave")["theirs"].words


def test_a_spell_any_player_aims_at_it_is_yours_and_theirs():
    """Speedball, "Whenever a player casts a spell that targets Speedball": .35 instants
    and sorceries of yours a round, .19 of them aimed at a creature of yours and the
    Auras beside them, and an opponent's on a tenth of the rounds (the ladder's
    seldom): about .17 a round, 2.1 rounds a seen copy. It read .7 of every spell cast,
    2.97 of them."""
    name = "Speedball, New Warrior"
    aimed_at_it = value(name, "effect_events", "ChangeTargets: yours")
    assert near(aimed_at_it, 0.17 * 2.1, by=0.1)
    # +2/+2 on each, half a round: .53 points
    assert near(value(name, "boost", "yours"), aimed_at_it * 0.533, by=0.05)


def test_an_attack_on_a_battle_is_seldom():
    """Thrashing Frontliner, "Whenever this creature attacks a battle, it gets +1/+1":
    .35 points were each attack one on a battle, and a battle is seldom there to be
    attacked: a tenth, never .7 of them."""
    assert near(value("Thrashing Frontliner", "boost", "yours"), 0.0346)


def test_a_face_down_creature_is_seldom_the_one_that_dies_or_hits():
    """Yarus, "Whenever a face-down creature you control dies" and "one or more
    face-down creatures you control deal combat damage to a player": .5 of your
    creatures die and .49 turns bring a hit while it is out, a tenth of them face down.
    It read a returned creature at .53 and .35 cards."""
    name = "Yarus, Roar of the Old Gods"
    assert near(value(name, "enters", "yours creature"), 0.05, by=0.1)
    assert near(value(name, "draw", "yours"), 0.049, by=0.1)


def test_a_creature_made_a_treasure_by_an_effect_is_removed_too():
    """Vraska, Betrayal's Sting, "Target creature becomes a Treasure artifact with '{T},
    Sacrifice this artifact: ...' and loses all other card types": gone whoever uses the
    ability, where "Other creatures are Food artifacts in addition" (Ygra) is their
    controllers' to use."""
    vraska = testkit.test_card("Vraska, Betrayal's Sting")
    assert im.impact(vraska, im.LIMITED, "theirs")[0] > 0.4
    ygra = testkit.test_card("Ygra, Eater of All")
    assert im.impact(ygra, im.LIMITED, "theirs")[0] == 0
