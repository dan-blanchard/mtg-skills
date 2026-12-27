"""The counts of a card's lines are shares of the same copies (``links.shares``): they
add, what nobody counted gets at most the rest, and one permanent never does more than
it can. Hand figures of 2026-12-26 on ``BOARDS["limited"]``, from the counts file's own
shares (its casts and uses a copy seen) and the printed text."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links import shares as sh
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.taps import card_tap_links

COUNTED = BOARDS["limited"]
#: Of what there is, what the counts of one permanent may take on top: the log's casts,
#: uses and last turns are three counts.
SLACK = 1.03


def _figure(name, family, part="yours", board=COUNTED):
    card = testkit.test_card(name)
    return sum(
        one.value
        for one in fm.figures_of(fm.by_name(family), card, board, None)
        if one.part == part
    )


def _accounts(name, board=COUNTED):
    return {
        (one.of, one.name): one for one in sh.accounts(testkit.test_card(name), board)
    }


# ── Two counted lines add ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # cast .433 times it draws three (1.233 with the few that come late), cycled for
        # an Island .329 times: one or the other, 1.561 cards a copy
        ("Lórien Revealed", "draw", "yours", 1.561),
        # cycled .304 times, cast .479 times for a search that finds something .24 times
        ("A.I.M. Scientists", "draw", "yours", 0.418),
        # one damage for each card thrown away while it is out (.062), and one for its
        # own cycling (.266 times, .251 where it deals it)
        ("Magmakin Artillerist", "life", "theirs", 0.313),
        # -2/-2 on every other creature as it enters (.688 removed over .457 casts), or
        # on one for the card itself, thrown away .347 times (.236)
        ("Harvester of Misery", "leave", "theirs", 0.924),
        # its bearer's attacks surveil two (1.29 times, .595 cards), and at most .354 of
        # it are given up for a card: cast .878, .597 of them still out at the end
        ("Candlestick", "draw", "yours", 0.949),
        # what asks for others at the average deck's share: a Saproling for +2/+2 .168 x
        # .901 times, two for a card .076 x .924 times
        ("Nemata, Primeval Warden", "leave", "yours: paid", 0.292),
        # a card for a land played and one for a spell cast, .512 of each
        ("The Endstone", "draw", "yours", 1.024),
        # its cycling, at most .498 by its casts, is no "or" to its return from the
        # graveyard: .289 + .184 (.285 where its players have 1.58 pairs of Eldrazi, the
        # average deck 1.02)
        ("Eldrazi Ravager", "draw", "yours", 0.473),
    ],
)
def test_what_two_lines_did_adds_up(name, family, part, figure):
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.01)


def test_two_faces_that_were_both_counted_add():
    """Twists and Turns explores as it enters (.715 cards) and, turned over, was paid for
    a look at four cards .633 times a copy (.574 cards): the copy did both."""
    card = testkit.test_card("Twists and Turns // Mycoid Maze")
    assert di.draw_impact(card, COUNTED)[0] == pytest.approx(0.715 + 0.574, abs=0.01)
    assert di.draw_impact(card, LIMITED)[0] < 1.0


# invariant: what a line hands to another creature is a second reading of the line
def test_an_ability_and_what_backup_hands_over_of_it_stay_compared():
    """Scorn-Blade Berserker is given up for a card .807 times a copy; the creature its
    backup counter goes on has the same ability (CR 702.165a), and the count holds the
    uses of both. One card, not two: .807 at the delivered share of .95."""
    assert _figure("Scorn-Blade Berserker", "draw") == pytest.approx(0.767, abs=0.01)


# invariant: what a line hands to a token is no line beside its own count
def test_what_a_counted_line_hands_over_does_not_get_the_rest_of_itself():
    """Jaxis, the Troublemaker made a token .942 times a copy, and each draws a card as
    it dies: .895, though its tap leaves few turns for another."""
    assert _figure("Jaxis, the Troublemaker", "draw") == pytest.approx(0.895, abs=0.01)


# ── What nobody counted gets the rest ────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # G804: .3125 x (1 - casts) / (1 - .479), .6 of what the casts leave
        ("Scrounging Skyray", 0.100, 0.107),  # cast .828
        ("Marauding Mako", 0.118, 0.124),  # cast .798
        ("Gallant Strike", 0.204, 0.211),  # cast .654
        ("Trip Up", 0.305, 0.311),  # cast .486
    ],
)
def test_a_cycling_nobody_counted_is_used_as_often_as_its_kind_was(name, low, high):
    card = testkit.test_card(name)
    assert low < _figure(name, "draw") < high
    assert low < di.cycled_share(card, COUNTED) < high
    # no count of the card's own casts is read on Brawl
    assert di.cycled_share(card, BOARDS["brawl"]) == pytest.approx(0.3125)
    [link] = [one for one in card_draw_links(card) if one.cycling]
    read = oc.on(card, link, COUNTED).own_use
    assert read is not None
    assert read.mark == oc.REST
    assert not read.holds
    assert sum(read.uses) + sum(oc.of(card).casts) == pytest.approx(1, abs=0.001)


def test_a_counted_cycling_is_its_count():
    """Webstrike Elite was cast .529 times and cycled .312: the pooled figure is what
    stands behind its count, not .6 of what its casts leave."""
    card = testkit.test_card("Webstrike Elite")
    assert di.cycled_share(card, COUNTED) == pytest.approx(0.3125)
    assert 0.308 < _figure("Webstrike Elite", "draw") < 0.316


def test_the_rest_of_a_copy_was_never_seen_to_have_its_target():
    """A use the log lists had its target, one that is only left over may not have:
    Dazzling Ramparts taps "target creature"."""
    card = testkit.test_card("Dazzling Ramparts")
    [link] = [one for one in card_tap_links(card) if one.delivery == "activated"]
    read = oc.on(card, link, COUNTED)
    assert oc.aimed(card, read)
    rest = replace(read, own_use=read.own_use._replace(mark=oc.REST))
    assert not oc.aimed(card, rest)


@pytest.mark.parametrize(
    ("name", "life"),
    [
        # cast .866 times, .391 of them still out as the game ends: .528 at most were
        # eaten, for three life each, .95 of them delivered
        ("Omni-Cheese Pizza", 1.503),
        # cast .822, still out .363 of them, .240 given up to take three life off the
        # opponent: .284 at most for the three life
        ("Dubious Delicacy", 0.809),
    ],
)
def test_an_end_nobody_counted_gets_what_the_others_leave(name, life):
    assert _figure(name, "life") == pytest.approx(life, abs=0.01)
    assert _figure(name, "life", board=LIMITED) > 2.2


def test_the_other_face_leaves_no_rest():
    """Bloodline Keeper makes Vampires by a tap nobody counted; the 1.12 taps of Lord of
    Lineage were made by a card that had turned over, and say nothing of the front's."""
    card = testkit.test_card("Bloodline Keeper // Lord of Lineage")
    front = next(one for one in sh.lines_of(card) if one.counted is None)
    assert sh.rest(card, COUNTED, front.tree, front.index) is None


def test_a_card_that_is_cast_later_was_not_thrown_away():
    """Loan Shark is plotted: exiled from the hand and cast on a later turn (CR
    702.170a). Its plot takes no copy from its casts, so nothing is left over of it."""
    card = testkit.test_card("Loan Shark")
    assert sh.lines_of(card) == ()


def test_a_card_that_returns_to_the_hand_is_not_ended():
    """Cryptic Coat goes back to its owner's hand and is cast again: .89 returns and .39
    still out are more than its .91 casts, and no mistake."""
    assert _accounts("Cryptic Coat") == {}


# ── Prices ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "part", "paid", "kinds"),
    [
        # nobody sizes what a Vehicle gains without its crew: .311 Treasures, not .7; its
        # players have .603 of them, the average deck .244
        ("Capenna Express", "yours: paid token", 0.311 * 0.404, 0.69),
    ],
)
# invariant: one row left the table, now sized (test_links_known_top_b)
def test_a_price_that_buys_nothing_sized_is_paid_as_often_as_logged(
    name, part, paid, kinds
):
    assert _figure(name, "leave", part) == pytest.approx(paid, abs=0.005)
    assert _figure(name, "leave", part, LIMITED) == pytest.approx(kinds, abs=0.1)


def test_a_count_that_is_a_lower_bound_holds_no_price_down(monkeypatch):
    """Were the log known to list Dauntless Dismantler's sweep short, its .255 would say
    nothing of how often it was at most given up."""
    card = testkit.test_card("Dauntless Dismantler")
    link = next(one for one in card_death_links(card) if one.whose == "self")

    def logged() -> float | None:
        return paid._logged(card, link, link.ability, COUNTED, read=False)

    assert logged() == pytest.approx(0.255, abs=0.005)
    real = oc.where_read

    def short(*asked):
        read = real(*asked)
        return replace(read, own_use=read.own_use._replace(mark=oc.AT_LEAST))

    monkeypatch.setattr(oc, "where_read", short)
    assert logged() is None


# ── One account a permanent ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "said"),
    [
        (
            "Ominous Parcel",
            (
                "one copy: cast 0.88 = {2} search library 0.34 + {5} deal damage 0.39"
                " + still out 0.15"
            ),
        ),
        ("Howler's Heavy", "one copy: seen 1.00 = {2} draw 0.60 + cast 0.19"),
        (
            "Troll of Khazad-dûm",
            "one copy: seen 1.00 = {1} search library 0.45 + cast 0.36",
        ),
        (
            "Courier's Briefcase",
            "one copy: cast 0.85 = {5} draw 0.15 + still out 0.23 + mana at most 0.47",
        ),
        # 447 copies: under the least that is answered, so the better one alone
        ("Soul-Guide Lantern", "one copy: not counted: best of 2"),
        (
            "Omni-Cheese Pizza",
            (
                "one copy: cast 0.87 = still out 0.34 + mana or {2} gain life at most 0.53"
                " (not counted: best of 2)"
            ),
        ),
        (
            "Llanowar Loamspeaker",
            (
                "one tap: turns it could tap 2.77 = generic effect 0.75"
                " + mana at most 2.02"
            ),
        ),
    ],
)
def test_the_account_is_on_the_readout(name, said):
    read = vr.card_readout(testkit.test_card(name), COUNTED)
    assert read.accounts == (said,)
    assert vr.readout_json(read)["accounts"] == [said]


def test_the_last_tap_is_in_the_account_of_the_taps():
    """Qiqirn Merchant draws by a tap (.49 times a copy), or by its last (.18)."""
    account = _accounts("Qiqirn Merchant")[sh.ONE_TAP, "turns it could tap"]
    taken = [share for _name, share in account.counted]
    assert taken == pytest.approx([0.49, 0.18], abs=0.006)


def test_no_account_where_faces_or_one_line_alone_would_make_it_up():
    """Of a card of two faces no count tells the casts and the turns of either; and a
    line nobody counted that shares with nobody (Mind Stone's card for itself) has
    nothing to be told of it."""
    assert _accounts("Treasure Map // Treasure Cove") == {}
    assert _accounts("Mind Stone") == {}


def test_no_account_without_own_counts():
    for name in ("Ominous Parcel", "Soul-Guide Lantern", "Llanowar Loamspeaker"):
        read = vr.card_readout(testkit.test_card(name), LIMITED)
        assert read.accounts == ()
        assert "accounts" not in vr.readout_json(read)


def test_the_mana_of_a_creature_gets_the_turns_its_other_tap_leaves():
    """Llanowar Loamspeaker could tap on 2.77 of its turns and made a land a creature on
    .75 of them: 2.02 to 2.04 are left for mana, never the 2.8 it has in all."""
    made = _figure("Llanowar Loamspeaker", "mana", "made")
    assert 1.95 < made < 2.05


# invariant: holds on the base, and fails where ``shares._turns_left`` takes nothing off
def test_the_mana_ability_nobody_counted_gets_the_turns_the_counted_tap_leaves():
    """Twitching Doll's counted tap (given up for Spiders) takes turns its mana
    cannot be made on: 2.68 mana a copy, 2.86 with nothing taken off."""
    assert 2.64 < _figure("Twitching Doll", "mana", "made") < 2.72


def test_mana_nobody_counted_gets_no_ceiling_of_uses():
    """What Shire Terrace's last tap leaves its mana is taken off turn by turn: a count
    would be read as the log's, which hardly ever lists mana."""
    card = testkit.test_card("Shire Terrace")
    [mana] = [one for one in card_mana_links(card) if one.kind == "mana"]
    [line] = [one for one in sh.lines_of(card) if one.counted is None]
    assert sum(sh.rest(card, COUNTED, line.tree, line.index)) > 1
    assert oc.on(card, mana, COUNTED) == mana


def test_the_taps_of_the_other_face_leave_the_mana_alone():
    """Treasure Cove could be tapped on 1.21 turns a copy, and was for a card on .73 of
    them; the 2.10 taps of Treasure Map were made before it turned over."""
    made = _figure("Treasure Map // Treasure Cove", "mana", "turned over: made")
    assert made == pytest.approx(1.21 - 0.73, abs=0.01)
    card = testkit.test_card("Treasure Map // Treasure Cove")
    of_the_cove = sum(sh.taps_beside_mana(card, "Treasure Cove").values())
    assert of_the_cove == pytest.approx(0.73, abs=0.006)


def test_a_second_cast_is_one_more_of_the_same_copy(monkeypatch):
    """Ominous Parcel, were .10 of its copies cast a second time: .98 casts to be given
    up from, no share beside the ends."""
    card = testkit.test_card("Ominous Parcel")
    own = oc.of(card)
    monkeypatch.setattr(oc, "of", lambda _card: own._replace(again=(0.0, 0.1)))
    [account] = sh.accounts(card, COUNTED)
    assert account.has == pytest.approx(sum(own.casts) + 0.1)


def test_a_second_way_out_of_the_hand_gets_what_casts_and_the_first_leave(monkeypatch):
    """Were Howler's Heavy to have another cycling, that nobody counted: cast .19 times
    and cycled .60 times, .21 of a copy is left for it."""
    card = testkit.test_card("Howler's Heavy")
    [first] = sh.lines_of(card)
    second = first._replace(counted=None)
    monkeypatch.setattr(sh, "lines_of", lambda _card: (first, second))
    left = sh._rest(card, sh.HAND, COUNTED, second.tree, second.index)
    assert sum(left) == pytest.approx(0.21, abs=0.01)


@pytest.mark.parametrize(
    ("name", "cast", "thrown"),
    [
        ("Borough Backup", 0.52, 0.29),
        ("Jennika, Bad Apple Big Sister", 0.59, 0.25),
        ("Roxxon Brutes", 0.42, 0.34),
        ("Kree Sentinel", 0.48, 0.34),
        ("Spinewoods Armadillo", 0.52, 0.31),
        ("Webstrike Elite", 0.53, 0.31),
        ("Zog, Triceraton Castaway", 0.54, 0.26),
        ("Rabaroo Troop", 0.46, 0.32),
        ("Herd Migration", 0.58, 0.18),
        ("Ozolith, the Shattered Spire", 0.91, 0.06),
        ("Limits of Solidarity", 0.49, 0.30),
    ],
)
def test_a_card_is_cast_or_cycled_never_both(name, cast, thrown):
    """The judges asked .479 cast and .313 cycled of each: the kind's. Its own counts
    stand in their place, and the two of a card are at most the one copy."""
    account = _accounts(name)[sh.ONE_COPY, "seen"]
    counted = dict(account.counted)
    assert counted.pop("cast") == pytest.approx(cast, abs=0.006)
    assert sum(counted.values()) == pytest.approx(thrown, abs=0.006)
    assert account.taken <= account.has


#: The permanents of the snapshot whose counts take more than there is, and why.
OVER = {
    # each spell of its player untaps it: it taps more than once a turn
    "Thermo-Alchemist": sh.ONE_TAP,
    "Unruly Catapult": sh.ONE_TAP,
    "Kindlespark Duo": sh.ONE_TAP,
    # a wall outstays the creatures of its cost, whose stay is read
    "Rune-Sealed Wall": sh.ONE_TAP,
    "Sparring Dummy": sh.ONE_TAP,
    "Dazzling Ramparts": sh.ONE_TAP,
    # given up at the fourth use of a turn, and by one of three modes alone
    "Dragon Whelp": sh.ONE_COPY,
    "Three Bowls of Porridge": sh.ONE_COPY,
    # the three counts of its logs disagree by .05 of a copy
    "Phoenix Down": sh.ONE_COPY,
}


def test_no_permanent_does_more_than_it_can():
    """Every card of the snapshot with counts: its ends and what is still out are at most
    what came (casts, or arrivals where the log lists more of them), its cyclings and
    casts one copy, its taps the turns it could tap."""
    over, looked, known = {}, 0, {}
    for record in testkit.snapshot_records():
        if record["name"] in OVER:
            known[record["name"]] = OVER[record["name"]]
        for one in sh.accounts(record, COUNTED):
            looked += bool(one.counted)
            came = (oc.arrivals(record) or 0) if one.name == "cast" else 0
            if one.taken > SLACK * max(one.has, came):
                over[record["name"]] = one.of
    assert looked > 300
    assert "Thermo-Alchemist" in known
    assert over == known
