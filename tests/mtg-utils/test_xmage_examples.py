"""``xmage-kit examples`` and XMage's own small classes (``_xmage.declared``), on a folder
of our own making and real cards' records."""

from __future__ import annotations

import json

import pytest
from _xmage_folder import card_text, class_text, folder, records

from mtg_utils import xmage_kit
from mtg_utils._xmage import examples, ours
from mtg_utils._xmage.declared import EMBLEMS, TOKENS, Library, title_of
from mtg_utils._xmage.java import (
    Node,
    show,
)
from mtg_utils._xmage.source import (
    Ability,
    NothingReadError,
    read_card,
)
from mtg_utils.testkit import test_phase_records as phase_records

CARDS = {
    "SacredNectar": """
        // You gain 4 life.
        this.getSpellAbility().addEffect(new PourEffect(4));
    """,
    "BurningInquiry": """
        // Each player draws three cards, then discards three cards at random.
        this.getSpellAbility().addEffect(new PourEffect(3).setText("each player draws"));
    """,
    "TrialError": """
        // Return all creatures blocking or blocked by target creature to their hand.
        this.getLeftHalfCard().getSpellAbility().addEffect(new SendEffect());
        // Counter target multicolored spell.
        this.getRightHalfCard().getSpellAbility().addEffect(new StopEffect());
    """,
    "GlumLantern": "this.addAbility(new StopEffect());",
    "KillShot": """
        // Something else altogether, by our own hand
        this.getSpellAbility().addEffect(new StopEffect());
    """,
}
NAMES = ("Sacred Nectar", "Burning Inquiry", "Trial // Error", "Kill Shot")


@pytest.fixture
def xmage(tmp_path):
    return folder(
        tmp_path, CARDS, {"abilities/PourEffect.java": class_text("PourEffect", "")}
    )


def told(root, piece, **options) -> list[str]:
    how = {"limit": 10, "unread": False, "shapes": False, "width": 0} | options
    return list(examples.report(root, records(*NAMES), piece, **how))


def test_a_paragraph_xmages_tree_and_our_record_side_by_side(xmage):
    lines = told(xmage, "PourEffect")
    assert lines[3:6] == [
        "Sacred Nectar [1.00] You gain 4 life.",
        "   XMage  SPELL +addEffect:PourEffect(4)",
        "   ours   {effect=GainLife{amount=Fixed{value=4}}, kind=Spell}",
    ]
    assert lines[-1].startswith("2 cards use PourEffect, in 2 abilities: 0 we leave")


def test_the_second_half_of_a_split_card_is_its_own_record(xmage):
    (example,) = [
        e for e in examples.examples(xmage, records(*NAMES), "StopEffect") if e.found
    ]
    assert example.card == "Error"
    assert example.entries[0]["effect"]["type"] == "Counter"


def test_a_comment_about_no_paragraph_is_said_and_never_paired(xmage):
    said = [line for line in told(xmage, "StopEffect") if "NO PARAGRAPH" in line]
    assert said == [
        (
            "Kill Shot [0.00] NO PARAGRAPH FOUND for XMage's words: "
            "Something else altogether, by our own hand"
        )
    ]


def test_forms_of_ours_by_number(xmage):
    lines = told(xmage, "PourEffect", shapes=True)
    assert lines[-2] == "2 forms of ours"
    assert sum(line.startswith("   1 ") for line in lines) == 2
    assert any("GainLife{amount=Fixed{value=#}" in line for line in lines)


def test_only_where_ours_is_unread(xmage):
    unread = {"name": "Sacred Nectar", "oracle_text": "You gain 4 life."}
    unread["abilities"] = [
        {
            "kind": "Spell",
            "description": "You gain 4 life.",
            "effect": {"type": "Unimplemented", "description": "You gain 4 life."},
        }
    ]
    ours_of = ours.Records([json.dumps([unread]).encode()], correct=lambda r: r)
    how = {"limit": 10, "unread": True, "shapes": False, "width": 0}
    lines = list(examples.report(xmage, ours_of, "PourEffect", **how))
    assert lines[0] == "Sacred Nectar [1.00] You gain 4 life."
    assert "1 we leave unread" in lines[-1]
    assert len(told(xmage, "PourEffect", unread=True)) == 1  # the count alone


def test_a_clause_of_a_permanent_parked_among_a_spells_is_found(tmp_path):
    """The clause belongs to the one paragraph nearest to it, and not to its like."""
    less, draw = (
        "Each creature spell you cast costs {1} less to cast if it has mutate.",
        "Whenever you cast a creature spell, if it has mutate, draw a card.",
    )
    record = {
        "name": "Glum Symbiote",
        "oracle_text": f"{less}\n{draw}",
        "triggers": [{"mode": "SpellCast", "description": draw}],
        "abilities": [
            {"kind": "Spell", "effect": {"type": "Unimplemented", "description": less}}
        ],
    }
    statements = f"""
        // {less}
        this.addAbility(new PourAbility(1));
        // {draw}
        this.addAbility(new PourAbility(2));
    """
    root = folder(tmp_path, {"GlumSymbiote": statements}, {})
    ours_of = ours.Records([json.dumps([record]).encode()], correct=lambda r: r)
    one, other = examples.examples(root, ours_of, "PourAbility")
    assert (one.unread, other.unread) == (True, False)
    assert one.entries == record["abilities"]
    assert other.entries == record["triggers"]


def test_the_words_of_a_clause_left_unread():
    parser = "Static pattern matched but line failed static parser: "
    unread = {"type": "Unimplemented", "description": f"{parser}It hums."}
    other = {"type": "Unrecognized", "text": "if it sings"}
    nested = {"effect": unread, "sub_ability": {"condition": other, "effect": {}}}
    assert ours.clauses(nested) == ["It hums.", "if it sings"]
    assert ours.clauses({"effect": {"type": "Draw", "description": "Draw."}}) == []


def test_a_piece_no_card_uses_is_no_empty_answer(xmage):
    with pytest.raises(NothingReadError, match=r"NOTHING found.*\(PourEffect"):
        told(xmage, "PoureEffect")


@pytest.mark.parametrize("there", [True, False])
def test_the_command_ends_2_where_it_could_not_look(
    xmage, monkeypatch, tmp_path, capsys, there
):
    """With XMage's folder and no card data, and without the folder."""
    monkeypatch.setenv("MTG_SKILLS_XMAGE", str(xmage if there else tmp_path / "no"))
    monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "cache"))
    with pytest.raises(SystemExit) as ended:
        xmage_kit.main(["examples", "PourEffect"])
    assert ended.value.code == 2
    said = capsys.readouterr().err
    assert ("no card data" if there else "no XMage text") in said
    assert "NOTHING was compared" in said


def test_bullets_belong_to_the_line_over_them():
    record = {"oracle_text": "Choose one —\n• Draw.\n• Weep.\nGlow"}
    assert ours.paragraphs(record) == ["Choose one —\n• Draw.\n• Weep.", "Glow"]


def test_a_chapter_a_choice_and_a_spell_find_their_records():
    """A chapter's record says "Chapter 2", a mode of a spell nothing at all: each is
    found by what is printed."""
    ours_of = records("The Legend of Yangchen // Avatar Yangchen", "Dimir Charm")
    saga = ours_of.face("thelegendofyangchen", 1)
    (second,) = [p for p in ours.paragraphs(saga) if p.startswith("II —")]
    chapter = Ability(1, Node("ChapterAbility"), [second])
    likeness, paragraph = ours.paragraph_of(chapter, saga)
    (entry,) = ours.entries_of(chapter, paragraph, saga)
    assert (likeness, entry["description"]) == (1.0, "Chapter 2")
    charm = ours_of.face("dimircharm", 1)
    spell = Ability(1, None, ours.paragraphs(charm)[0].split("\n"))
    likeness, paragraph = ours.paragraph_of(spell, charm)
    assert (likeness, paragraph) == (1.0, ours.paragraphs(charm)[0])
    assert len(ours.entries_of(spell, paragraph, charm)) == 3


def test_a_spells_paragraphs_are_one_ability():
    (record,) = phase_records("Defiant Strike")
    spell = Ability(1, None, record["oracle_text"].split("\n"))
    assert ours.paragraph_of(spell, record) == (1.0, record["oracle_text"])


def test_the_records_of_a_name_two_cards_share():
    """A face of a two-faced card and a card of that name: the card is the file's."""
    both = records("Emeritus of Ideation // Ancestral Recall", "Ancestral Recall")
    alone = both.raw("ancestralrecall", 1)
    assert alone == phase_records("Ancestral Recall")[0]
    assert both.raw("emeritusofideation", 2)["name"] == "Ancestral Recall"
    assert both.raw("glumlantern", 1) is None


# -- XMage's own small classes -----------------------------------------------------------

LIBRARY = {
    f"{TOKENS}/WeedToken.java": class_text(
        "WeedToken",
        """
        public WeedToken() { this(1); }
        public WeedToken(int size) {
            super("Weed Token", "a weed");
            cardType.add(CardType.CREATURE);
            this.subtype.add(SubType.PLANT, SubType.WEED);
            this.supertype.add(SuperType.SNOW);
            color.setGreen(true);
            this.power = new MageInt(size);
            toughness = new MageInt(3);
            addAbility(GlowAbility.getInstance());
            availableImageSetCodes = Arrays.asList("ONE");
        }
        private WeedToken(final WeedToken token) { super(token); }
        """,
    ),
    f"{TOKENS}/OddToken.java": class_text(
        "OddToken",
        """
        public OddToken() {
            super("Odd Token", "odd");
            manaCost = new ManaCost("{3}");
            cardType.add(CardType.CREATURE);
            this.grow(2);
        }
        """,
    ),
    f"{EMBLEMS}/GlumEmblem.java": class_text(
        "GlumEmblem",
        """
        public GlumEmblem() {
            super("Emblem Glum");
            Ability ability = new StepAbility(new DrawEffect(1));
            ability.addTarget(new WeedTarget());
            this.getAbilities().add(ability);
        }
        """,
    ),
    "filter/StaticFilters.java": class_text(
        "StaticFilters",
        """
        public static final Filter FILTER_WEED = new Filter("weed");
        static { FILTER_WEED.add(SubType.WEED.getPredicate()); }
        """,
    ),
}


@pytest.fixture
def library(tmp_path):
    return Library(folder(tmp_path, {}, LIBRARY))


def test_a_token_is_read_from_its_class(library):
    made = library.declaration(Node("WeedToken", new=True), TOKENS)
    assert (title_of(made), made.types, made.subtypes, made.supertypes) == (
        "Weed",
        ["CREATURE"],
        ["PLANT", "WEED"],
        ["SNOW"],
    )
    assert (made.colors, made.power, made.toughness, made.left) == (["Green"], 1, 3, [])
    assert list(map(show, made.abilities)) == ["GlowAbility"]
    assert library.declaration(Node("WeedToken", [5], new=True), TOKENS).power == 5


def test_a_statement_about_a_token_it_does_not_know_is_left(library):
    made = library.declaration(Node("OddToken", new=True), TOKENS)
    assert [line.split()[0] for line in made.left] == ["manaCost", "this"]


def test_arguments_no_constructor_takes_are_left(library):
    made = library.declaration(Node("WeedToken", [1, 2], new=True), TOKENS)
    assert made.left == ["0 constructors with 2 arguments"]


def test_only_a_class_of_that_folder_is_a_token(library):
    assert library.declaration(Node("GlumEmblem", new=True), TOKENS) is None
    assert library.declaration(Node("PourEffect", new=True), TOKENS) is None


def test_an_emblem_is_its_abilities(library):
    made = library.declaration(Node("GlumEmblem", new=True), EMBLEMS)
    assert list(map(show, made.abilities)) == [
        "StepAbility(DrawEffect(1)).addTarget(WeedTarget())"
    ]
    assert made.left == []


def test_a_filter_with_a_name_holds_what_was_added(library):
    assert show(library.static_filters["StaticFilters.FILTER_WEED"]) == (
        "Filter('weed').add(SubType.WEED.getPredicate())"
    )


def test_how_a_piece_is_made(library):
    assert library.constructors("WeedToken") == ["WeedToken()", "WeedToken(int size)"]
    assert library.constructors("NoSuchThing") == []


def test_the_fake_cards_read_whole():
    """invariant: a mistake in this file's own texts would look like a refusal."""
    for name, statements in CARDS.items():
        assert read_card(card_text(name, statements), name).left == []
