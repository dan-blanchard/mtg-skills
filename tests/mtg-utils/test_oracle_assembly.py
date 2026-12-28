"""A sentence phase parks, read whole by our own parser and put in its place
(``_card_ir/oracle``: ``assembly``, ``oracle_condition``, ``oracle_effect``)."""

import ast
import json
from pathlib import Path

import pytest

from mtg_utils._card_ir import oracle
from mtg_utils._card_ir.oracle import doc, read_own_words
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, drifted_faces
from mtg_utils.testkit import test_phase_records

SELF = {"type": "SelfRef"}


def _parked(words: str, **body) -> dict:
    return {
        "kind": "Spell",
        "effect": {"type": "Unimplemented", "name": "x", "description": words},
        "sub_ability": None,
        "description": None,
        "condition": None,
        **body,
    }


def _trigger(event: str, words: str, card=SELF, mode="ChangesZone", **held) -> dict:
    body = held.pop("body", {})
    trig = {
        "mode": mode,
        "execute": _parked(words, **body),
        "valid_card": card,
        "description": f"{event}, {words}",
        "constraint": None,
        "condition": None,
        "optional": False,
        **held,
    }
    return {"triggers": [trig]}


_OTHER = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": "You",
    "properties": [{"type": "Another"}],
}


def _typed(name: str) -> tuple[dict, dict]:
    """The trigger of ``name`` our parser changes, before and after."""
    rec = test_phase_records(name)[0]
    made = read_own_words(rec)
    changed = [
        (a, b) for a, b in zip(rec["triggers"], made["triggers"], strict=True) if a != b
    ]
    return changed[0]


@pytest.mark.parametrize(
    ("name", "condition", "effect", "on"),
    [
        ("Shatterskull Charger", "HasCounters", "Bounce", "SelfRef"),
        ("Risona, Asari Commander", "HasCounters", "PutCounter", "SelfRef"),
        ("Imaginary Pet", "QuantityComparison", "Bounce", "SelfRef"),
        ("Inventive Wingsmith", "And", "PutCounter", "SelfRef"),
    ],
)
def test_an_intervening_if_and_its_instruction(name, condition, effect, on):
    """CR 603.4: the "if" behind the event is the trigger's own condition."""
    _before, after = _typed(name)
    assert after["condition"]["type"] == condition
    assert after["execute"]["effect"]["type"] == effect
    assert after["execute"]["effect"]["target"] == {"type": on}


def test_a_later_if_stands_on_its_own_instruction():
    """Hadana's Climb: "that creature" is the one the counter went on (CR 608.2c)."""
    _before, after = _typed("Hadana's Climb")
    then = after["execute"]["sub_ability"]
    (prop,) = then["condition"]["filter"]["properties"]
    assert after["condition"] is None
    assert (prop["comparator"], prop["count"]["value"]) == ("GE", 3)
    assert then["effect"]["type"] == "Transform"


def test_the_third_person_goes_on_to_the_next_verb():
    """Gibbering Descent: "that player loses 1 life and discards a card"."""
    _before, after = _typed("Gibbering Descent")
    lose = after["execute"]
    each = {"type": "ScopedPlayer"}
    assert lose["effect"]["target"] == each
    assert lose["sub_ability"]["effect"]["type"] == "Discard"
    assert lose["sub_ability"]["effect"]["target"] == each


@pytest.mark.parametrize(
    "rec",
    [
        _trigger("When ~ enters", "if it has the counter on it, transform ~."),
        _trigger("When ~ enters", "if ~ has another counter on it, transform ~."),
        _trigger("When ~ enters", "if ~ has a ki counter on it, investigate twice."),
        _trigger(
            "When ~ enters", "if ~ has a ki counter on it, put an additional counter."
        ),
        _trigger("When ~ enters", "unless ~ has a ki counter on it, transform ~."),
        _trigger(
            "Whenever another creature you control enters",
            "if it has a ki counter on it, put a stun counter on it.",
            card=_OTHER,
        ),
        _trigger(
            "Whenever ~ deals damage to a creature",
            "if it doesn't have a stun counter on it, put a stun counter on it.",
            card=None,
            mode="DamageDone",
            valid_source=SELF,
            valid_target={"type": "Typed", "type_filters": ["Creature"]},
        ),
        _trigger(
            "When ~ enters",
            "if ~ has a ki counter on it, transform ~.",
            body={"duration": "UntilEndOfTurn"},
        ),
        _trigger(
            "When ~ enters",
            "if ~ has a ki counter on it, transform ~.",
            body={"player_scope": {"type": "Opponent"}},
        ),
    ],
    ids=[
        "a kind nobody prints",
        "another counter",
        "an instruction nobody reads",
        "an additional counter",
        "unless",
        "it is the other creature",
        "it is one of two",
        "a duration the words do not say",
        "a player the words do not say",
    ],
)
def test_a_sentence_not_read_whole_stays_parked(rec):
    assert read_own_words(rec) is rec


def test_a_fragment_that_lost_words_is_read_from_the_print():
    """Phase took "until end of turn" off the fragment: the printed sentence says it."""
    printed = "if ~ has a ki counter on it, it gets +1/+1 until end of turn."
    rec = _trigger("When ~ enters", printed)
    execute = rec["triggers"][0]["execute"]
    execute["effect"]["description"] = "if ~ has a ki counter on it, it gets +1/+1"
    after = read_own_words(rec)["triggers"][0]
    assert after["condition"]["type"] == "HasCounters"
    assert after["execute"]["duration"] == "UntilEndOfTurn"
    execute["duration"] = "UntilYourNextTurn"
    assert read_own_words(rec) is rec  # phase says another one
    execute["duration"] = None
    rec["triggers"][0]["description"] = "When ~ enters, draw a card."
    assert read_own_words(rec) is rec  # not in the print: nothing says where


def _spell(words: str) -> dict:
    return {**_parked(words), "description": words}


def test_a_chosen_player_gets_the_cards_next_number():
    """Phase counts the players a card's text chooses over the whole card."""
    words = "Target player draws two cards and loses 2 life."
    first = {**_spell("x"), "effect": {"type": "Mill"}, "declares_chosen_group": 2**31}
    made = read_own_words({"abilities": [first, _spell(words)]})["abilities"][1]
    assert made["effect"]["target"] == {"type": "Player"}
    assert made["declares_chosen_group"] == 2**31 + 1
    again = made["sub_ability"]["effect"]["target"]
    assert again == {"type": "DeclaredPlayer", "group": 2**31 + 1}


# invariant: a refusal; "unless its controller pays {2}" and "If you don't" left it, for
# they are read now
@pytest.mark.parametrize(
    "words",
    [
        "Target player draws a card and target opponent discards a card.",
        "Target player discards two cards at random.",
        "Target creature gets +2/+2 until end of turn and can't be blocked this turn.",
        "Destroy target artifact or creature with flying.",
        "Destroy target creature unless its controller discards a card.",
        "Exile target creature. Its controller gains 4 life.",
        "~ gets +1/+1.",
        "Create a Treasure token for each opponent.",
        "Put a counter on target creature.",
    ],
)
def test_an_instruction_with_a_word_left_is_refused(words):
    rec = {"abilities": [_spell(words)]}
    assert read_own_words(rec) is rec


# ── Every word between the line's start and the parked place ─────────────────


@pytest.mark.parametrize(
    ("words", "fragment"),
    [
        ("At the beginning of the next end step, sacrifice ~.", "sacrifice ~"),
        ("Whenever a creature dies this turn, draw a card.", "draw a card"),
        ("At end of combat, exile ~.", "exile ~"),
    ],
)
def test_an_event_no_node_holds_is_not_skipped(words, fragment):
    """It would be done at once. Under a trigger of phase's own the event is read."""
    rec = {"abilities": [{**_parked(fragment), "description": words}]}
    assert read_own_words(rec) is rec
    event, _, _ = words.partition(", ")
    assert read_own_words(held := _trigger(event, f"{fragment}.")) is not held


@pytest.mark.parametrize("held", [2, 1], ids=["each held", "one left out"])
def test_a_sentence_no_body_opens_is_not_skipped(held):
    words = "Draw a card. Untap target land. Tap target creature."
    tap = {**_parked("Tap target creature"), "sub_link": "SequentialSibling"}
    untap = {"type": "SetTapState", "target": {"type": "Any"}}
    second = {**tap, "effect": untap, "sub_ability": tap}
    head = {**_spell(words), "effect": {"type": "Draw"}}
    rec = {"abilities": [{**head, "sub_ability": second if held == 2 else tap}]}
    assert (read_own_words(rec) is not rec) == (held == 2)


@pytest.mark.parametrize(
    "link", ["SequentialSibling", None], ids=["a sentence", "no sentence"]
)
def test_what_stands_behind_the_words_read_opens_a_sentence(link):
    """Divination's sentence: a body no word of it accounts for goes on no chain."""
    behind = {**_spell("x"), "effect": {"type": "Scry"}, "sub_link": link}
    head = {**_spell("Draw two cards."), "sub_ability": behind}
    rec = {"abilities": [head]}
    assert (read_own_words(rec) is not rec) == (link is not None)


# invariant: it stood already, and no test told when it was taken out
def test_a_fragment_that_begins_inside_an_instruction_is_left():
    """Phase takes who acts off a verb, and nothing else."""
    words = "Put a +1/+1 counter on target creature."
    rec = {
        "abilities": [{**_parked("counter on target creature"), "description": words}]
    }
    assert read_own_words(rec) is rec
    whole = {"abilities": [_spell(words)]}
    assert read_own_words(whole) is not whole
    words = "Target player draws two cards."
    taken = {"abilities": [{**_parked("draw two cards"), "description": words}]}
    assert read_own_words(taken) is not taken


# invariant: it stood already, and no test told when it was taken out
def test_a_condition_is_not_laid_over_another():
    words = "if ~ has a ki counter on it, transform ~."
    free = _trigger("When ~ enters", words)
    assert read_own_words(free) is not free
    held = _trigger("When ~ enters", words, condition={"type": "WasCast"})
    assert read_own_words(held) is held


# ── Which objects ────────────────────────────────────────────────────────────


# invariant: it stood already, and no test told when it was taken out
@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Return target creature to its owner's hand.", True),
        ("Return target creature to their owners' hands.", False),
        ("Return up to two target creatures to their owners' hands.", True),
        ("Return up to two target creatures to its owner's hand.", False),
    ],
)
def test_one_target_goes_to_one_hand(words, read):
    rec = {"abilities": [_spell(words)]}
    assert (read_own_words(rec) is not rec) == read


def _kinds(words: str) -> list | None:
    rec = {"abilities": [_spell(words)]}
    out = read_own_words(rec)
    if out is rec:
        return None
    return [
        f["type_filters"] for f in out["abilities"][0]["effect"]["target"]["filters"]
    ]


@pytest.mark.parametrize(
    ("kinds", "typed"),
    [
        (
            "Vampire or Wizard creature",
            [["Creature", "Vampire"], ["Creature", "Wizard"]],
        ),
        ("Equipment or Vampire creature", None),
        ("Wizard, Food, or Vampire creature", None),
        ("Aura or Equipment artifact", None),
        ("Vampire or Wizard artifact", None),
        ("Equipment or creature", [["Equipment"], ["Creature"]]),
    ],
)
def test_the_last_type_is_said_of_creature_types_alone(kinds, typed):
    """Equipment is an artifact type (CR 205.3g), Vampire a creature type (205.3m)."""
    said = _kinds(f"Destroy target {kinds}.")
    plain = [[t if isinstance(t, str) else t["Subtype"] for t in f] for f in said or ()]
    assert plain == (typed or [])


def _table(value: ast.expr) -> frozenset[str]:
    """The words of the closed list a binding holds: a table's keys, a row's words."""
    if isinstance(value, ast.Call):
        name = getattr(value.func, "id", getattr(value.func, "attr", ""))
        if name not in {"one_of", "frozenset"} or len(value.args) != 1:
            return frozenset()
        value = value.args[0]
    held: list = []
    if isinstance(value, ast.Dict):
        held = value.keys
    elif isinstance(value, ast.Tuple | ast.List | ast.Set):
        held = value.elts
    words = frozenset(
        k.value.lower()
        for k in held
        if isinstance(k, ast.Constant) and isinstance(k.value, str)
    )
    return words if len(words) > 1 and "type" not in words else frozenset()


def _written_twice(bound: list[tuple[ast.expr, str]]) -> list[tuple[str, str]]:
    """The places that write the same words, and the lists that stand whole inside
    another."""
    twice: dict[frozenset[str], list[str]] = {}
    for value, place in bound:
        held = [n for n in ast.walk(value) if isinstance(n, ast.Constant)]
        words = frozenset(
            str(n.value).lower() for n in held if isinstance(n.value, str)
        )
        if len(words) > 1:
            twice.setdefault(words, []).append(place)
    out = [(at[0], at[1]) for at in twice.values() if len(at) > 1]
    tables = [(_table(value), place) for value, place in bound]
    return out + [
        (place, other)
        for words, place in tables
        for more, other in tables
        if words and words < more
    ]


def test_a_closed_list_has_one_home():
    """Two readers of one list drift apart: the same words are bound once in the core,
    and no list is a second, shorter one of another."""
    bound = [
        (node.value, f"{path.name}:{node.lineno}")
        for path in sorted(Path(str(oracle.__file__)).parent.rglob("*.py"))
        for node in ast.parse(path.read_text()).body
        if isinstance(node, ast.Assign | ast.AnnAssign) and node.value
    ]
    assert not _written_twice(bound)


# invariant: how the test above tells a list written twice
@pytest.mark.parametrize(
    ("first", "second"),
    [
        ('{"tapped": 1, "untapped": 2}', 'one_of({"untapped": 2, "tapped": 1})'),
        (
            'one_of({"tapped": 1, "untapped": 2})',
            '{"tapped": 1, "untapped": 2, "x": 3}',
        ),
        ('("tapped", "untapped")', 'frozenset(("tapped", "untapped", "attacking"))'),
    ],
    ids=["the same words", "a table inside a table", "a row inside a row"],
)
def test_a_list_written_twice_is_told(first, second):
    bound = [
        (ast.parse(source, mode="eval").body, str(n))
        for n, source in enumerate((first, second))
    ]
    assert _written_twice(bound)


def test_a_quoted_full_stop_ends_no_sentence():
    words = 'Create a token with "When ~ dies, draw a card." Scry 2. You win.'
    spans = [words[slice(*s)] for s in doc.sentences(words)]
    assert [s[:6] for s in spans] == ["Create", "Scry 2", "You wi"]


CHANGED = (
    "Flying Drone",
    "Hollow Marauder",
    "Kami of Jealous Thirst",
    "Wumpus Aberration",
    "Axebane Ferox",
    "Elvish Refueler",
    "Moment of Reckoning",
    "Rickety Gazebo",
    "Smuggler's Surprise",
    "Sonic Shrieker",
    "The Grand Evolution",
    "Thranduil, Sindarin Liege",
    "Titania, Rugged Rumbler",
    "Transwarp Hub",
    "Abyssal Harvester",
    "Alex Wilder, Runaway",
    "All Hallow's Eve",
    "All-Out Assault",
    "Anafenza, Unyielding Lineage",
    "Ashiok, Wicked Manipulator",
    "Avengers Assemble!",
    "Azra Oddsmaker",
    "Become Brutes",
    "Behold the Sinister Six!",
    "Bloodfire Enforcers",
    "Bloodstone Goblin",
    "Boneyard Desecrator",
    "Bounding Felidar",
    "Bounty of the Luxa",
    "Brightflame",
    "Bring Low",
    "Brotherhood Scribe",
    "Candlekeep Inspiration",
    "Chandra's Flame Wave",
    "Chandra, Flame's Fury",
    "Check for Traps",
    "Concord with the Kami",
    "Cut the Earthly Bond",
    "Darigaaz Reincarnated",
    "Deathforge Shaman",
    "Deepway Navigator",
    "Disorienting Choice",
    "Dog Umbra",
    "Drover of the Swine",
    "Earth Rumble Wrestlers",
    "ED-E, Lonesome Eyebot",
    "Ember Gale",
    "Ennis, Debate Moderator",
    "Éowyn, Lady of Rohan",
    "Estrid, the Masked",
    "Etched Host Doombringer",
    "Feast of Dreams",
    "Foul Renewal",
    "Frantic Scapegoat",
    "General Tazri",
    "Gibbering Descent",
    "Graven Archfiend",
    "Greener Pastures",
    "Guff Rewrites History",
    "Hadana's Climb",
    "Hallar, the Firefletcher",
    "Heart Wolf",
    "Homarid",
    "Howl of the Hunt",
    "Howling Galefang",
    "Imaginary Pet",
    "Impatience",
    "Impelled Giant",
    "Impending Disaster",
    "Interface Ace",
    "Inventive Wingsmith",
    "Jhoira's Timebug",
    "Katara, Seeking Revenge",
    "Keldon Battlewagon",
    "Kjeldoran Elite Guard",
    "Kosei, Penitent Warlord",
    "Kyoshi Warrior Exemplars",
    "Lethal Throwdown",
    "Lich Lord of Unx",
    "Light Up the Night",
    "Lithomantic Barrage",
    "Long Rest",
    "March of the Canonized",
    "Mega Flare",
    "Mercadian Atlas",
    'Miles "Tails" Prower',
    "Mishra's Domination",
    "Moraug, Fury of Akoum",
    "Morgue Burst",
    "Notorious Throng",
    "Nyx Herald",
    "Old Man Willow",
    "Penregon Besieged",
    "Planar Collapse",
    "Portcullis",
    "Portent Tracker",
    "Predatory Advantage",
    "Preston Garvey, Minuteman",
    "Ramses Overdark",
    "Rankle, Pitiless Trickster",
    "Ray of Frost",
    "Repulsive Mutation",
    "Risona, Asari Commander",
    "Rivalry",
    "Runesword",
    "Salt Road Ambushers",
    "Sandals of Abdallah",
    "Sandswirl Wanderglyph",
    "Sanguine Spy",
    "Scrapshooter",
    "Shackles of Treachery",
    "Shatterskull Charger",
    "Shellshock",
    "Shivan Sand-Mage",
    "Sigarda's Vanguard",
    "Sigardian Zealot",
    "Simulacrum",
    "Skizzik",
    "Snaremaster Sprite",
    "Sonar Strike",
    "Soovril, Patient Antiquarian",
    "Soul of Emancipation",
    "Spiritual Sanctuary",
    "Spotlight Falcon",
    "Starforged Sword",
    "Stunning Shot",
    "Tangled Colony",
    "Thallid Omnivore",
    "The Watcher in the Water",
    "Thoughtbound Primoc",
    "Thoughtsteal Sprites",
    "Tidal Influence",
    "Timebender",
    "Timeline Inquiry",
    "Titan Hunter",
    "Tolls of War",
    "Trail of Mystery",
    "Unerring Sling",
    "Urborg Stalker",
    "Urdnan, Dromoka Warrior",
    "Vaevictis Asmadi, the Dire",
    "Vampire Scrivener",
    "Vengeful Firebrand",
    "Venomous Vines",
    "Venser's Diffusion",
    "Vitu-Ghazi Inspector",
    "Volition Reins",
    "Warchanter Skald",
    "White Glove Gourmand",
    "Wild Mammoth",
    "Windwright Mage",
    "Withercrown",
    "Zenith Flare",
    # a second set of them (``test_oracle_top_unread_2.py``)
    "Agent Maria Hill",
    "Ballroom Brawlers",
    "Brokkos, Apex of Forever",
    "Codecracker Hound",
    "Conduit of Emrakul",
    "Conduit of Storms",
    "Deadly Dancer",
    "Dragonlord Kolaghan",
    "Exotic Pets",
    "Faerie Snoop",
    "Fated Clash",
    "Heartseeker",
    "Hold for Ransom",
    "Leonin Bola",
    "Mage's Attendant",
    "Monk Class",
    "Ninja Teen",
    "Pit Automaton",
    "Razorgrass Invoker",
    "Soul Search",
    "Surestrike Trident",
    "Timeline Culler",
    "You Meet in a Tavern",
    # sentences of much played limited cards (``test_oracle_top_unread.py``)
    "Aerith Rescue Mission",
    "Armor Wars",
    "Arrow Storm",
    "Ballad of the Black Flag",
    "Battle Angels of Tyr",
    "Brad Boimler, Eager Ensign",
    "Cat Collector",
    "Concord with the Kami",
    "Delve too Deep",
    "Dreadlight Monstrosity",
    "Enshrouding Mist",
    "Flourishing Bloom-Kin",
    "Flywheel Racer",
    "Ghostfire Blade",
    "Glimpse the Impossible",
    "Goblin Maskmaker",
    "Grinning Totem",
    "Grizzled Angler",
    "Henry Wu, InGen Geneticist",
    "Invasion of Pyrulea",
    "Krovikan Plague",
    "Lightning Surge",
    "Lt. Cmdr. Geordi La Forge",
    "Moku, Meandering Drummer",
    "Monstrous War-Leech",
    "Multiple Choice",
    "Outlaw Stitcher",
    "Prairie Dog",
    "Say Its Name",
    "Scourge of Nel Toth",
    "Second Little Pig",
    "Seton's Desire",
    "Sigil Blessing",
    "Spellbinding Soprano",
    "Squee, Dubious Monarch",
    "Stone-Tongue Basilisk",
    "Unable to Scream",
    "Veteran's Voice",
    "Wargling",
    "Wild Slash",
    "Winnow",
    "Zealous Persecution",
    "Botanical Brawler",
    "Case of the Crimson Pulse",
    "Case of the Gateway Express",
    "Case of the Gorgon's Kiss",
    "Case of the Locked Hothouse",
    "Case of the Lost Witness",
    "Case of the Market Melee",
    "Case of the Pilfered Proof",
    "Case of the Ransacked Lab",
    "Case of the Shattered Pact",
    "Case of the Shifting Visage",
    "Case of the Trampled Garden",
    "Cut Short",
    "Fatal Grudge",
    "Freelance Muscle",
    "Hide in Plain Sight",
    "Infectious Curse",
    "Jolly Gerbils",
    "Koya, Death from Above",
    "Nadu, Winged Wisdom",
    "Necromantic Selection",
    "Rampaging Geoderm",
    "Rampaging Soulrager",
    "Sorin, Lord of Innistrad",
    "War Historian",
    "Zero Point Ballad",
    # the "if" behind an event, and what you attacked with
)


@pytest.mark.parametrize("name", CHANGED)
def test_a_card_a_rule_changes_builds_every_tree(name):
    schema = _committed_schema()
    assert schema is not None
    recs = test_phase_records(name)
    assert drifted_faces(recs, schema) == ()
    # what the rules put on it stands on the record the trees are built from
    assert any(read_own_words(r) is not r for r in recs), name
    assert '"x"' not in json.dumps([corrected_record(r) for r in recs])


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    ["Shatterskull Charger", "Imaginary Pet", "Gibbering Descent", "Hadana's Climb"],
)
def test_parked_sentence_canary(name):
    """Fails once phase types the sentence itself: take its arm's note to phase out of
    the list of open ones (``impact/oracle-core/notes.md``)."""
    before, _after = _typed(name)
    assert "Unimplemented" in json.dumps(before)


# ── A blink that goes on ─────────────────────────────────────────────────────

BLINK = (
    "Exile target creature you control, then return that card to the battlefield "
    "under its owner's control"
)


@pytest.mark.parametrize(
    "words",
    [
        f"{BLINK}. If it's a Spirit, put a +1/+1 counter on it.",
        f"{BLINK}. If it's legendary, draw a card.",
        f"{BLINK}. It gains first strike until end of turn.",
        f"{BLINK}, then tap it.",
        (
            "Exile target creature, then return it to the battlefield under its "
            "owner's control. Untap it."
        ),
    ],
    ids=[
        "Essence Flux",
        "the returned card's filter",
        "Justiciar's Portal",
        "then tap it",
        "untap it",
    ],
)
def test_a_blink_that_goes_on_to_the_returned_card_is_refused(words):
    """What follows acts on the card that came back, which phase says by
    ``forward_result``: our parser does not write it, so reads none of them."""
    rec = {"abilities": [_spell(words)]}
    assert read_own_words(rec) is rec


# invariant: what follows and names no returned card is read
@pytest.mark.parametrize("words", [f"{BLINK}.", f"{BLINK}. Draw a card."])
def test_a_blink_alone_is_read(words):
    rec = {"abilities": [_spell(words)]}
    assert read_own_words(rec) is not rec
