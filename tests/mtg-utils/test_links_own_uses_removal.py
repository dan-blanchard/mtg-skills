"""The removal numbers read a card's own counts in limited (ADR-0070's amendment "a
counted kill had its target"): creatures and noncreature permanents removed, what is
given up for them, creatures taken, spells countered. Real cards against the file
(``data/own_counts.json``); each range is worked by hand from the card's uses a copy
there: a kill keeps .915 of itself by the turn it comes (``Board.kill_level``), a
counterspell .866 (the share of a hard counter's casts that stops a spell)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED

COUNTED = BOARDS["limited"]
REMOVAL = "removal"


def _parts(name, board=COUNTED, family=REMOVAL):
    """part -> value of one family of a card's readout, a part's units added."""
    out = {}
    for read in value_readout.card_readout(testkit.test_card(name), board).families:
        for one in read.figures if read.family == family else ():
            out[one.part] = out.get(one.part, 0) + one.value
    return out


def _use(name, unit):
    card = testkit.test_card(name)
    return oc.use(card, f"{name}|{unit}")


# ── a counted use had its target ─────────────────────────────────────────────


def test_a_kill_with_a_target_is_worth_its_level_and_no_wait():
    """Elektra, "When Elektra enters, destroy target creature an opponent controls with
    power 3 or less": put on the stack only with such a creature (CR 603.3d), .887 a
    copy."""
    name = "Elektra, Daughter of the Hand"
    assert _parts(name)["theirs"] == pytest.approx(0.887 * 0.915, abs=0.003)
    assert _parts(name, LIMITED)["theirs"] < 0.75


def test_a_trigger_that_names_its_creature_kills_each_time():
    """East-Mark Cavalier destroys the Goblin or Orc it dealt damage to: .142 a copy,
    each on a creature that is there."""
    assert _parts("East-Mark Cavalier")["theirs"] == pytest.approx(0.142, abs=0.002)


def test_damage_keeps_the_share_of_creatures_it_kills():
    """Blazing Bomb's own size as damage, .329 a copy: the creature given up each time,
    the target killed less often than that. Its power is 1 and the counters it got, .4 to
    .5 a stay: damage of 1 kills .27 of creatures, of 2 .54, so 1.4 to 1.5 times the .14
    of a power read as 1."""
    parts = _parts("Blazing Bomb")
    assert parts["yours: paid"] == pytest.approx(0.329, abs=0.002)
    assert 0.29 < parts["theirs"] < 0.33  # .329 uses, .94 creatures killed at each


def test_the_kinds_of_one_use_add_to_one_permanent():
    """Cathar Commando, "{1}, Sacrifice this creature: Destroy target artifact or
    enchantment": .197 a copy, what is given up and what is destroyed alike."""
    parts = _parts("Cathar Commando")
    assert parts["yours: paid"] == pytest.approx(0.197, abs=0.002)
    theirs = sum(v for part, v in parts.items() if part.startswith("theirs"))
    assert theirs == pytest.approx(0.197, abs=0.003)
    assert _parts("Cathar Commando", LIMITED)["yours: paid"] > 0.4


def test_an_offer_taken_pays_and_kills_at_one_number():
    """Ruthless Lawbringer, "you may sacrifice another creature. When you do, destroy
    target nonland permanent": .857 a copy, .679 of them taken."""
    parts = _parts("Ruthless Lawbringer")
    assert parts["yours: paid"] == pytest.approx(0.857 * 0.679, abs=0.003)
    assert parts["theirs"] == pytest.approx(0.857 * 0.679 * 0.915, abs=0.003)


# ── a line whose key stands for several abilities ────────────────────────────


@pytest.mark.parametrize(
    ("name", "uses", "each"),
    [
        ("Cooped Up", 0.293, 0.915),  # "{2}{W}: Exile enchanted creature."
        ("Utter Insignificance", 0.229, 0.915),
        # shuffled into its owner's library: .943 of a creature gone for good
        ("Watery Grasp", 0.373, 0.915 * 0.943),
        ("Dramatic Accusation", 0.129, 0.915 * 0.943),
        ("Stay Hidden, Stay Silent", 0.181, 0.915 * 0.943),
    ],
)
def test_what_an_aura_does_to_its_creature_reads_its_own_line(name, uses, each):
    """An Aura's abilities on the creature it enchants share one key; the link's own
    unit says which of them was logged."""
    assert sum(_use(name, 0).uses) == pytest.approx(uses, abs=0.001)
    assert _parts(name)["theirs"] == pytest.approx(uses * each, abs=0.003)
    assert _parts(name, LIMITED)["theirs"] > uses + 0.05


def test_two_abilities_that_give_up_the_card_each_read_their_line():
    """Scrap Compactor, "{3}, {T}, Sacrifice this artifact: It deals 3 damage to target
    creature", .542 a copy (three damage kills .92 of them), and "{6}, {T}, Sacrifice
    this artifact: Destroy target creature or Vehicle", .226: both happened, each in
    copies of its own."""
    hit, destroyed = (sum(_use("Scrap Compactor", n).uses) for n in (0, 1))
    assert (hit, destroyed) == pytest.approx((0.542, 0.226), abs=0.001)
    got = _parts("Scrap Compactor")["theirs"]
    assert got == pytest.approx((0.542 * 0.92 + 0.226) * 0.915, abs=0.01)


def test_two_events_of_one_line_are_all_of_its_count():
    """Cryoshatter, "When enchanted creature becomes tapped or is dealt damage, destroy
    it": .449 a copy, by the one event or the other, never one half of them."""
    halves = [sum(_use("Cryoshatter", n).uses) for n in (0, 1)]
    assert halves == pytest.approx([0.449 / 2] * 2, abs=0.001)
    assert _parts("Cryoshatter")["theirs"] == pytest.approx(0.449 * 0.915, abs=0.003)


def test_a_death_and_an_exile_are_one_lines_two_events():
    """Syr Vondam, "When Syr Vondam dies or is put into exile while its power is 4 or
    greater, destroy up to one target nonland permanent": .170 a copy, some of them on
    no creature."""
    theirs = _parts("Syr Vondam, Sunstar Exemplar")["theirs"]
    assert 0.13 < theirs < 0.170 * 0.915 + 0.001


# ── a delayed trigger reads what its line's arrivals leave ───────────────────


def test_a_delayed_trigger_on_its_own_event_reads_what_the_arrivals_leave():
    """Long River Lurker, "When this creature enters, target creature you control can't
    be blocked this turn. Whenever that creature deals combat damage this turn, you may
    exile it. If you do, return it": 1.056 a copy for the two, .828 casts, so .228
    blinks (CR 603.7a)."""
    name = "Long River Lurker"
    assert sum(_use(name, 0).uses) == pytest.approx(1.056, abs=0.001)
    assert _parts(name)["yours: re-entered"] == pytest.approx(1.056 - 0.828, abs=0.003)
    arrived = _parts(name, family="effect events")
    assert arrived["GenericEffect/AddStaticMode: yours"] == pytest.approx(
        0.828, abs=0.003
    )


# invariant: at "the next end step" the trigger comes each time: the line's whole count
@pytest.mark.parametrize(
    ("name", "uses", "casts"),
    [("Swift Warkite", 0.612, 0.582), ("Coalstoke Gearhulk", 0.802, 0.731)],
)
def test_a_delayed_trigger_at_a_step_keeps_the_count(name, uses, casts):
    """ "When this creature enters, you may put a creature card ... onto the battlefield.
    ... Return that creature to your hand at the beginning of the next end step.":
    never what is left past the casts."""
    card = testkit.test_card(name)
    assert sum(oc.of(card).casts) == pytest.approx(casts, abs=0.001)
    (later,) = {
        oc.on(card, link, COUNTED).own_use.uses
        for link in card_leave_links(card)
        if link.delivery == "delayed"
    }
    assert sum(later) == pytest.approx(uses, abs=0.001)


# ── a price goes with what it buys ───────────────────────────────────────────


def test_a_land_given_up_for_a_card_moves_with_the_card():
    """Haunted Fengraf, "{3}, {T}, Sacrifice this land: Return a creature card at random
    from your graveyard to your hand": .433 a copy, each paid for (CR 602.2b)."""
    assert _parts("Haunted Fengraf")["yours: paid land"] == pytest.approx(
        0.433, abs=0.002
    )
    assert _parts("Haunted Fengraf", LIMITED)["yours: paid land"] < 0.25


def test_a_price_is_paid_whatever_the_use_did():
    """Diversion Unit, "{U}, Sacrifice this creature: Counter target instant or sorcery
    spell unless its controller pays {3}": .085 a copy given up, fewer spells stopped."""
    parts = _parts("Diversion Unit", family="counterspells")
    assert _parts("Diversion Unit")["yours: paid"] == pytest.approx(0.085, abs=0.001)
    assert sum(parts.values()) == pytest.approx(0.085 * 0.85, abs=0.002)


# invariant: an Egg given up for a Dinosaur is off the tokens made, no creature's loss
def test_a_token_given_up_for_a_token_is_no_removal():
    assert "yours" not in _parts("Palani's Hatcher")


# invariant: a price whose purchase reads no count stays with it (G793): a Wolf token
def test_a_discard_for_a_token_comes_as_often_as_the_token():
    """Pack Guardian, "you may discard a land card. If you do, create a 2/2 green Wolf":
    .740 a copy, .716 of them taken, for the Wolf and for the land alike (the card
    number's own .95 beside it)."""
    cards = _parts("Pack Guardian", family="card draw")["yours: cards given up"]
    assert cards == pytest.approx(0.740 * 0.716 * 0.95, abs=0.002)
    wolves = _parts("Pack Guardian", family="tokens")["yours"]
    assert wolves == pytest.approx(0.740 * 0.716, abs=0.002)


def test_an_aura_that_exiles_what_it_holds_does_so_as_often_as_it_was_paid():
    """Path to Redemption, "{5}, Sacrifice this Aura: Exile enchanted creature": .259 a
    copy; until then its creature is locked."""
    assert _parts("Path to Redemption")["theirs"] == pytest.approx(
        0.259 * 0.915, abs=0.003
    )
    locks = _parts("Path to Redemption", family="locks")
    before = _parts("Path to Redemption", LIMITED, "locks")
    assert (
        locks["theirs: kept from attacking"] > 3 * before["theirs: kept from attacking"]
    )


# ── what the log cannot say stays asked ──────────────────────────────────────


def test_any_target_may_have_been_a_player():
    """Everything Pizza, "3 damage to any target" (CR 115.4), .526 a copy: fewer
    creatures than uses times the share three damage kills, .921, by the chance that
    none is there, about a tenth."""
    got = _parts("Everything Pizza")["theirs"]
    assert 0.42 < got < 0.526 * 0.921 - 0.02


# invariant: the count does not say a player was meant: the chance of a creature stays
def test_two_damage_to_any_target_may_have_been_a_players():
    """Longhorn Sharpshooter, "When this card becomes plotted, it deals 2 damage to any
    target": .766 a copy. Two damage kills .826 of what it hits, .915 by its turn:
    .579 if each were a creature's, and about one in seven finds none."""
    plotted = _use("Longhorn Sharpshooter", 1)
    assert sum(plotted.uses) == pytest.approx(0.766, abs=0.001)
    assert 0.45 < _parts("Longhorn Sharpshooter")["theirs"] < 0.54


# invariant: the count is the line's, and its other option may have been the one
def test_one_option_of_a_choice_may_not_have_been_the_one():
    """Downwind Ambusher, "choose one: Target creature an opponent controls gets -1/-1;
    or Destroy target creature an opponent controls that was dealt damage this turn":
    .812 a copy whichever was chosen, .743 if each destroyed a creature; a damaged one
    is there on about two turns of three."""
    name = "Downwind Ambusher"
    assert sum(_use(name, 0).uses) == pytest.approx(0.812, abs=0.001)
    assert 0.45 < _parts(name)["theirs"] < 0.56


# invariant: which of the two it took nobody counted
def test_a_line_that_takes_a_creature_too_keeps_its_chance_of_an_artifact():
    """Mystical Tether, "exile target artifact or creature an opponent controls": .824
    a copy, a target there each time, but an artifact on three boards of ten."""
    parts = _parts("Mystical Tether")
    assert 0.2 < parts["theirs: artifact, alternative to its creature"] < 0.3
    assert 0.68 < parts["theirs"] < 0.824 * 0.915


# invariant: the share that took the offer had the token to give
def test_a_token_given_up_for_an_offer_taken_was_there():
    """Shire Shirriff, "you may sacrifice a token. When you do, exile target creature":
    .834 a copy, .621 of them taken, each with a token to give up: .518, nine in ten of
    them a creature."""
    parts = _parts("Shire Shirriff")
    tokens = parts["yours: paid"] + parts["yours: paid token"]
    assert tokens == pytest.approx(0.834 * 0.621, abs=0.003)
    assert 0.44 < parts["yours: paid"] < 0.49


def test_two_prices_of_a_card_are_each_paid_as_often_as_counted():
    """Greta, Sweettooth Scourge gives a Food up for a +1/+1 counter, .305 a copy, and
    for a card, .362 (G793); the average deck has .728 Foods with her own out where her
    players have 1.279, so .569 and .556 of them."""
    parts = _parts("Greta, Sweettooth Scourge")
    counters = _parts("Greta, Sweettooth Scourge", family="boosts")["counters placed"]
    assert counters == pytest.approx(0.305 * 0.569 * 0.95, abs=0.002)
    paid = 0.305 * 0.569 + 0.362 * 0.556
    assert parts["yours: paid token"] == pytest.approx(paid, abs=0.002)


# invariant: the count holds the refusals too
def test_an_offered_loss_nobody_counted_is_a_ceiling():
    """Rotisserie Elemental, "Whenever this creature deals combat damage to a player,
    put a skewer counter on it. Then you may sacrifice it": offered 1.574 times a copy,
    and nobody counted how often it was taken, so it is not given up in each of its .957
    casts."""
    name = "Rotisserie Elemental"
    use = _use(name, 0)
    assert use.accepted is None
    assert sum(use.uses) == pytest.approx(1.574, abs=0.001)
    assert 0.65 < _parts(name)["yours: paid"] < 0.82


def test_a_ceiling_on_the_cards_own_end_is_all_of_it():
    """Servant of the Stinger, "Whenever this creature deals combat damage to a player,
    if you've committed a crime this turn, you may sacrifice this creature": offered .300
    times a copy at most, .815 of them taken (a card searched for), and the crime was committed by then."""
    name = "Servant of the Stinger"
    use = _use(name, 0)
    assert use.mark == oc.CEILING
    assert (sum(use.uses), use.accepted) == pytest.approx((0.300, 0.815), abs=0.001)
    assert _parts(name)["yours: paid"] == pytest.approx(0.300 * 0.815, abs=0.002)


def test_a_ceiling_holds_that_the_price_was_there():
    """High Market, "{T}, Sacrifice a creature: You gain 1 life", .883 a copy, and Susur
    Secundi, Void Altar, "Sacrifice a creature: Draw cards", .294: each use with a
    creature to give up (CR 602.2b), so none is taken off. The first one's players have
    no more creatures than anyone; the second one's, who give theirs up, 2.52 where the
    average deck has 2.82."""
    assert _use("High Market", 1).set_off == oc.CEILING
    assert _use("Susur Secundi, Void Altar", 1).average == pytest.approx(1.118)
    given = [
        _parts(n)["yours: paid"] for n in ("High Market", "Susur Secundi, Void Altar")
    ]
    assert given == pytest.approx([0.883, 0.294 * 1.118], abs=0.002)


# invariant: our reading, 1.11 creatures given up, is under the ceiling, 2.67 uses a copy
def test_a_ceiling_brings_no_price_up():
    """Chthonian Nightmare's price asks for energy too, which no log shows: 1.709 a copy
    at most, and ours stays under it."""
    name = "Chthonian Nightmare"
    use = _use(name, 0)
    assert use.mark == oc.CEILING
    assert 0.2 < _parts(name)["yours: paid"] < 0.5 < sum(use.uses)


# red before: 1.33, once a turn it is out at the condition value
def test_a_creature_is_given_up_as_often_as_the_average_deck_has_one():
    """Goblin Bombardment, "Sacrifice a creature: This enchantment deals 1 damage to any
    target": 2.673 a copy where its players have 2.95 creatures out, the average deck
    2.62."""
    paid = _parts("Goblin Bombardment")["yours: paid"]
    assert paid == pytest.approx(2.673 * 0.886, abs=0.005)


def test_a_ceiling_brings_a_reading_down():
    """Infernal Captor takes a creature when it exploits one: .461 a copy at most."""
    name = "Infernal Captor"
    assert _use(name, 0).mark == oc.CEILING
    got = _parts(name, family="creatures taken")["theirs: taken"]
    assert got <= 0.461 * 0.915 + 0.001
    assert got < _parts(name, LIMITED, "creatures taken")["theirs: taken"]


# ── creatures taken, spells countered ────────────────────────────────────────


def test_a_creature_is_taken_as_often_as_the_line_was_logged():
    """Possession Engine's arrival, .818 a copy, each with its target (CR 603.3d)."""
    got = _parts("Possession Engine", family="creatures taken")["theirs: taken"]
    assert got == pytest.approx(0.818 * 0.915, abs=0.002)
    assert (
        got > _parts("Possession Engine", LIMITED, "creatures taken")["theirs: taken"]
    )


def test_a_counted_counterspell_was_aimed_at_a_spell():
    """Hope-Ender Coatl, "When you cast this spell, counter target spell an opponent
    controls unless they pay {1}": .459 a copy, read as a hard counter with the share
    of its payers off."""
    parts = _parts("Hope-Ender Coatl", family="counterspells")
    stopped = parts["measured"] + parts["inferred"]
    assert stopped == pytest.approx(0.459 * 0.85, abs=0.01)
    before = _parts("Hope-Ender Coatl", LIMITED, "counterspells")
    assert sum(before.values()) < stopped - 0.03


def test_a_counter_when_turned_up_is_sized_by_its_count():
    """Kheru Spellsnatcher, "When this creature is turned face up, counter target
    spell": .324 a copy; no reading of ours tells when it is turned up."""
    parts = _parts("Kheru Spellsnatcher", family="counterspells")
    assert sum(parts.values()) == pytest.approx(0.324 * 0.84, abs=0.02)
    assert not _parts("Kheru Spellsnatcher", LIMITED, "counterspells")


# invariant: a board without the counts reads none of them
@pytest.mark.parametrize("name", ["Cathar Commando", "Elektra, Daughter of the Hand"])
def test_no_other_board_moves(name):
    assert LIMITED.own_counts is False
    assert _parts(name, LIMITED) != _parts(name)
