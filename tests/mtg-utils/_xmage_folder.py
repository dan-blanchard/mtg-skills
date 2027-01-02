"""A folder laid out like XMage's, with card and library classes of our own making, and the
committed snapshot's records as the card data beside it."""

from __future__ import annotations

import json
from pathlib import Path

from mtg_utils._xmage.ours import Records
from mtg_utils._xmage.source import (
    CARDS,
    LIBRARY,
    read_card,
)
from mtg_utils.testkit import test_phase_records as phase_records


def card_text(name: str, statements: str, *, fields: str = "", more: str = "") -> str:
    return f"""
public final class {name} extends CardImpl {{
    {fields}
    public {name}(UUID ownerId, CardSetInfo setInfo) {{
        super(ownerId, setInfo, new CardType[]{{CardType.SORCERY}}, "{{G}}");
        {statements}
    }}
    private {name}(final {name} card) {{ super(card); }}
}}
{more}
"""


def class_text(name: str, body: str, *, parent: str = "Object") -> str:
    return f"public class {name} extends {parent} {{ {body} }}"


def folder(root: Path, cards: dict[str, str], library: dict[str, str]) -> Path:
    """``cards``: class name -> its statements (or a whole text); ``library``: path under
    the library -> text."""
    for name, text in cards.items():
        path = root / CARDS / name[0].lower() / f"{name}.java"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if " class " in text else card_text(name, text))
    for where, text in library.items():
        path = root / LIBRARY / where
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (root / CARDS).mkdir(parents=True, exist_ok=True)
    return root


def records(*names: str) -> Records:
    """Our records of real cards, corrected the way production corrects them."""
    return Records(json.dumps(phase_records(name)).encode() for name in names)


def token_text(name: str, title: str, *statements: str) -> str:
    """A token's class of our own making."""
    body = f'public {name}() {{ super("{title}", "a token"); {" ".join(statements)} }}'
    return class_text(name, body, parent="TokenImpl")


#: Tokens real cards make, under class names of our own, and two filters with a name.
LIBRARY_TEXTS = {
    "game/permanent/token/GrayWolfToken.java": token_text(
        "GrayWolfToken",
        "Wolf Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.WOLF);",
        "color.setGreen(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
    ),
    "game/permanent/token/MossElfToken.java": token_text(
        "MossElfToken",
        "Elf Warrior Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.ELF);",
        "subtype.add(SubType.WARRIOR);",
        "color.setGreen(true);",
        "power = new MageInt(1);",
        "toughness = new MageInt(1);",
    ),
    "game/permanent/token/PlainCatToken.java": token_text(
        "PlainCatToken",
        "Cat Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.CAT);",
        "color.setGreen(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
    ),
    "game/permanent/token/PaleSleuthToken.java": token_text(
        "PaleSleuthToken",
        "Detective Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.DETECTIVE);",
        "color.setWhite(true);",
        "color.setBlue(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
    ),
    "game/permanent/token/NightBloodToken.java": token_text(
        "NightBloodToken",
        "Vampire Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.VAMPIRE);",
        "color.setBlack(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
        "addAbility(FlyingAbility.getInstance());",
    ),
    "game/permanent/token/PaleKnightToken.java": token_text(
        "PaleKnightToken",
        "Knight Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.KNIGHT);",
        "color.setWhite(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
        "addAbility(VigilanceAbility.getInstance());",
    ),
    "game/permanent/token/MudBoarToken.java": token_text(
        "MudBoarToken",
        "Boar Token",
        "cardType.add(CardType.CREATURE);",
        "subtype.add(SubType.BOAR);",
        "color.setGreen(true);",
        "power = new MageInt(2);",
        "toughness = new MageInt(2);",
    ),
    "game/command/emblems/SearchingEmblem.java": class_text(
        "SearchingEmblem",
        """
        public SearchingEmblem() {
            super("Emblem Searching");
            this.getAbilities().add(new BeginningOfEndStepTriggeredAbility(
                Zone.COMMAND, TargetController.YOU, new SearchLibraryPutInPlayEffect(
                    new TargetCardInLibrary(new FilterPermanentCard())), false, null));
        }
        """,
    ),
    "game/command/emblems/DrillingEmblem.java": class_text(
        "DrillingEmblem",
        """
        public DrillingEmblem() {
            super("Emblem Drilling");
            this.getAbilities().add(new SimpleStaticAbility(
                Zone.COMMAND, new BoostControlledEffect(1, 1, Duration.EndOfGame)));
        }
        """,
    ),
    "filter/StaticFilters.java": class_text(
        "StaticFilters",
        """
        public static final FilterPermanent FILTER_FLIER = new FilterCreaturePermanent();
        static { FILTER_FLIER.add(new AbilityPredicate(FlyingAbility.class)); }
        public static final FilterPermanent FILTER_TWO = new FilterPermanent("either");
        static {
            FILTER_TWO.add(Predicates.or(
                CardType.ARTIFACT.getPredicate(), CardType.CREATURE.getPredicate()));
        }
        """,
    ),
}


def ability(statements: str, *, name: str = "GlumLantern"):
    """The one ability an invented card's statements make."""
    read = read_card(card_text(name, statements), name)
    assert read.left == []
    (only,) = read.abilities
    return only


def spell(*effects: str, aim: str = ""):
    """The ability of a spell with these effects and this target."""
    lines = [f"this.getSpellAbility().addEffect(new {e});" for e in effects]
    lines += [f"this.getSpellAbility().addTarget(new {aim});"] if aim else []
    return ability("\n".join(lines))


def made(text: str, *adds: str):
    """``new <text>`` as an ability, with what is added to it (``addTarget(...)``)."""
    added = "".join(f"ability.{add};" for add in adds)
    return ability(f"Ability ability = new {text}; {added} this.addAbility(ability);")
