## Amendment, 2026-12-15: the job read's "unconditional": a fight is none

The interaction job read (`job_quality/removal.py`, the read that gates removal upgrades)
has a feature `unconditional` (weight 0.15) and with it `cheap_instant_unconditional`
(0.07). When the read moved onto the links ("the interaction job read reads the links"),
an answer became conditional only where its link is `conditional`, `cast_elsewhere`, or
`narrowed` by a token that is not `Non:`, `Subtype:` or `Type:`. On the old walk it was
conditional where its target filter carried any predicate (`filter_predicates` less
`Another`), a mana-value floor or a unit condition. 91 legal cards gained the feature.
Among them, Warbriar Blessing went 0.42 to 0.57, 0.01 above Sheltered by Ghosts (0.56),
and the upgrade gate then refused Sheltered by Ghosts as a same-cost upgrade for it
(Virtue and Valor, scoring runs N183 and N185). This slice builds the coordinator's
readings (G144) and nothing else; no weight is changed. Outputs are in
`~/mtg/tuner-work/cause-graph/impact/job-read-unconditional/`:
- card texts come from `proof-kit card` (`text-*.txt`, compacted by `oracle.py`), and rule
  texts from `rules-lookup` on the 2026-06-19 rules file;
- the 91: `class_diff.py` over the two dumps → `unconditional-moved.tsv`;
  `probe_old.py` (the old walk's reasons, on f1ebf68e) and `probe_new.py` (the links'
  facts) → `probe-*.json`; `classed-91.md`; `losses-classed.txt` for the 187 that went the
  other way;
- the census: `jobread_dump.py` and `legal_names.py`, copied unchanged, →
  `jobread-96a2ec75.json.gz`, then `census.py` → `census-96a2ec75.tsv`, `attribute.py` →
  `census-classed.tsv`, `decks.py` → `precons-holding.txt`;
- `mutations.txt`, the two whole suites (`pytest-*.txt`) and the quick comparison
  (`quick/`, `quick-verdict.txt`).
Each script was run on scratch archives of f1ebf68e, main 185ed2dc and 96a2ec75.

### The rules

- CR 701.14a: "A spell or ability may instruct a creature to fight another creature or it
  may instruct two creatures to fight each other. Each of those creatures deals damage
  equal to its power to the other creature."
- CR 205.2a lists the card types (artifact, battle, creature, enchantment, land,
  planeswalker among them), and CR 205.3a: "A card can have one or more subtypes printed
  on its type line." A subtype is no card type.
- CR 303.4a: "An Aura spell requires a target, which is defined by its enchant ability."

### The readings (G144)

1. A fight or a bite is no unconditional answer. It kills only where a creature of yours
   is there and big enough, and the removal number already reads a fight below a kill.
   Built by structure: `_needs_your_creature(link)` is the link's route `fight` or
   `DeathLink.bite`. On the old walk 174 of these 192 were unconditional: 172 now score
   below the old walk (Prey Upon 0.41 to 0.26, Bite Down 0.67 to 0.45). This is a new
   reading of fights, not a return to the old one, and it is THE OWNER'S (by picker,
   2026-12-15, shown the three values and the scoring run): "I do feel like every fight
   or bite is conditional in that you need a big enough creature or one with
   deathtouch." About 27 bring their own fighter (Affectionate Indrik 0.37 to 0.22), and
   Blood Feud, Clash of Titans and Deadshot need no creature of yours. The size of the
   drop (the `unconditional` weight, 0.15, and 0.07 on a cheap instant) is STATED, not
   measured: the weights were fitted while fights carried the feature; the measurement
   stage refits them. A bite under a deathtouch commander is close to a sure kill: the
   read is of a card alone, so that belongs with the commander's needs.
2. A restriction on WHAT can be taken that is not a card type is a condition. Today's test,
   `any(not t.startswith(_TYPE_WORDS) for t in link.narrowed)` with `_TYPE_WORDS = ("Non:",
   "Subtype:", "Type:")`, already reads a colour, a keyword or quality, a mana-value or power
   bound and a supertype as conditions. It misses a subtype: `Subtype:` was read as a type
   word, so only as breadth. Rashida Scalebane's "target attacking or blocking Dragon"
   narrows to `Subtype:Dragon` alone, so it read as unconditional. Built:
   `_names_a_condition(token)` is any token not beginning `Non:` or `Type:`
   (`_NO_CONDITION_WORDS`). A subtype still counts its type as breadth through
   `link.types`.
3. Whose it is is no condition ("you don't control", "an opponent controls", "another").
   No code: whose the permanent is is the filter's controller, never a narrowing token
   (`deaths._NOT_NARROWING` holds `Another`). None of the 91 was held down by whose it is
   alone, since the old walk dropped `Another` and `filter_predicates` never reads the
   controller. Cards with whose-words that keep their gain: Boseiju, Who Endures ("an
   opponent controls"), Summon: Yojimbo ("an opponent controls"), Volcanic Offering ("you
   don't control"), Stalking Yeti ("an opponent controls"), Angel of Serenity ("other
   target creatures"). Murder and Ravenous Chupacabra are unconditional on both trees.

### The 91, classed (`classed-91.md`)

| class | n | three cards | why the old walk held it down | here |
|---|---|---|---|---|
| fight or bite (1) | 14 | Warbriar Blessing, Ancient Animus, Wolf Strike | the fighter's own filter (EnchantedBy, EquippedBy, Counters) or a pump's condition on the unit | conditional again |
| a subtype (2) | 6 | Rashida Scalebane, Takeno's Cavalry, Soul Nova | Attacking / Blocking, WithKeyword, HasColor | conditional again |
| whose it is (3) | 0 | none | | no code |
| STOP 1: an Aura's or Equipment's own object | 32 | Dreadful Apathy, Yoke of the Damned, Oathkeeper, Takeno's Daisho | EnchantedBy / EquippedBy as a predicate | kept |
| STOP 2: an "or" whose restricted arm `narrowed` drops | 24 | Airship Crash, Thraben Exorcism, Display of Dominance | a predicate on one arm, or a different colour on each | kept |
| settled by earlier rulings | 12 | Baleful Mastery, Outpost Siege, Tyrant's Scorn | a cost or a mode chosen as it enters read as a condition (A3, C8), the zone word InZone, the old best-answer order (G140 (1)) | kept |
| link misreads | 3 | Mythos of Nethroi, Floodpits Drowner, Stalking Yeti | a condition, a counter or a fight in words the link does not carry | kept, known wrong |

Exactly 20 of the 91 lose the gain again (the first two rows). For symmetry, 187 legal
cards went 1 to 0 in the move (`losses-classed.txt`). 117 carry a condition on the link,
13 an `Either` token, 12 are counterspells, and the rest are single predicates the links
read and the old walk missed. None of them changes here.

### The census, every legal card (32,566; `census-96a2ec75.tsv`, `census-classed.tsv`)

Against main 185ed2dc, 246 legal cards change their score, features or modes. None goes
up and all 246 go down. Reading 1 moves 192 of them (2 of them carry a subtype as well) and
reading 2 moves 54. 179 lose `unconditional` (-0.15), 58 lose both features (-0.22), and
nine change their best answer (`features` takes the answer that scores best, G140 (1)).
Those nine are Brokers Charm, Giantfall, HULK SMASH!, Hulk's Thunderclap and Temur Charm,
whose bite or fight is no longer their best answer; Chaos Charm and Eye Gouge, now read at
a small damage or shrink where they read their destroy of one subtype (Chaos Charm's
"Destroy target Wall"); and Active Volcano
and Flash Flood, whose basic-land bounce is now conditional. The ten largest movers (all down, read
from their text): Bite Down, Compel Brutality and Master's Rebuke (0.67 to 0.45) and
Piercing Exhale (0.63 to 0.41), all bites; Fever Charm (3 damage to target Wizard) and
Nine-Ringed Bo (1 damage to target Spirit), 0.39 to 0.17; Blaster Mage and Goblin Digging
Team ("Destroy target Wall"), Haazda Exonerator ("Destroy target Aura") and Nezumi
Shadow-Watcher ("Destroy target Ninja"), 0.20 to -0.02. There are no movers up.

The named cards, before and after (score; `unconditional`):

| card | main | here |
|---|---|---|
| Warbriar Blessing | 0.57; 1 | 0.42; 0 |
| Sheltered by Ghosts | 0.56; 1 | 0.56; 1 |
| Berserk | 0.35; 0 | 0.35; 0 |
| Ancient Animus | 0.57; 1 | 0.35; 0 |
| Prey Upon | 0.41; 1 | 0.26; 0 |
| Rabid Bite | 0.45; 1 | 0.30; 0 |
| Thraben Exorcism | 0.70; 1 | 0.70; 1 (STOP 2) |
| Display of Dominance | 0.75; 1 | 0.75; 1 (STOP 2) |
| Tyrant's Scorn | 0.57; 1 | 0.57; 1 (its bounce) |
| Rashida Scalebane | 0.57; 1 | 0.35; 0 |
| Murder | 0.43; 1 | 0.43; 1 |
| Swords to Plowshares | 0.64; 1 | 0.64; 1 |
| Beast Within | 0.61; 1 | 0.61; 1 |

Warbriar Blessing is back at 0.42, under Sheltered by Ghosts. Precons holding a changed
card (`precons-holding.txt`): AnimatedArmy_BLC, BlameGame_MKC, DeathToll_DSC,
EndlessPunishment_DSC, VelociRampTor_LCC, VirtueAndValor_WOC (Warbriar Blessing),
DeadlyDisguise_MKC, QuandrixUnlimited_SOC, TemurRoar_TDC (Frontier Siege),
CallForBackup_MOC, TrickyTerrain_M3C, TyranidSwarm_40K. What scoring makes of it is the
scoring run's.

### The proof

- Tests on real cards (`test_job_quality_removal.py`; Warbriar Blessing, Rashida
  Scalebane, Aim for the Head and Werefox Bodyguard added to the snapshot): Prey Upon,
  Warbriar Blessing and Bite Down are not unconditional; Rashida Scalebane and Aim for the
  Head ("Exile target Zombie") are not; Murder and Ravenous Chupacabra are; Sheltered by
  Ghosts's "nonland" is breadth (4) and no condition; Werefox Bodyguard's "non-Fox" stays
  no condition. `mutations.txt` lists what each mutation failed. Dropping the fight/bite
  term failed the three fight and bite cases, and making `Subtype:` a type word again failed
  the two subtype cases. Making `whose == "theirs"` a condition failed Ravenous Chupacabra
  and Sheltered by Ghosts, and making `Non:` a condition failed Werefox Bodyguard and
  Sheltered by Ghosts.
- Lint, format, `uvx ty check src/`, and the whole mtg-utils and deck-forge suites under an
  empty HOME and cache: mtg-utils 16,111 passed and 973 skipped,
  deck-forge 3,023 passed.
- The quick comparison against the baseline of main 185ed2dc: "nothing the tuner reads moved, as far as a quick dump
  can see" (no number, link fact, lane or need page; a quick dump is no merge proof). The kit dumps no job
  read, so the census above is the proof.

### What stays known wrong

- STOP 2: `DeathLink.narrowed` keeps only what every arm of an "or" asks
  (`deaths._narrowing`). "Target artifact, enchantment, or creature with flying" narrows
  to nothing, so its flying restriction reaches no read. The same holds for "blue or black
  noncreature permanent" (Display of Dominance: `Non:Creature` only), for "attacking or
  blocking Dragon" (Rashida Scalebane keeps `Subtype:Dragon` and loses the combat words),
  and for 24 of the 91.
- Mythos of Nethroi's "if it's a creature or if {G}{W} was spent" is carried by no link,
  and neither is Floodpits Drowner's "with a stun counter on it". Stalking Yeti's fight in
  words (two damage instructions) has no fight route and no bite.
- Eaten by Spiders's and Soul Nova's "and all Equipment attached to it" rider is read as an
  answer of its own (`Subtype:Equipment`). It is now conditional, which is right here only
  by accident.

### Odd offers (both readings; settled after the review by the coordinator's G146: 1 (b) as built; 2 (a) as built, with Oathkeeper's side and two missing conditions known wrong; 3 a later slice; 4 as built)

1. STOP: a "non-" word naming a subtype (`Non:Fox`, `Non:Zombie`, `Non:Outlaw`; 31 legal
   cards would change, `stop-non-subtype.txt`). (a) A condition, by G144 (2)'s wording: it
   restricts what can be taken by no card type. Victim of Night's
   non-Vampire/Werewolf/Zombie, Eyeblight's Ending's non-Elf, Power Word Kill's and Shoot
   the Sheriff's would drop 0.15 to 0.22. (b) No condition, as built and as both trees
   read it. Most such words leave out the card itself or its own kind, which is near
   "another", G144 (3): Werefox Bodyguard's non-Fox, Battle at the Helvault's non-Saga,
   Amphin Mutineer's non-Salamander. Neither the old walk (`filter_predicates` never reads
   type words) nor reading 2's examples place it.
2. STOP 1: an Aura's or Equipment's own object ("exile enchanted creature"; 32 of the 91).
   (a) No condition, as built: the Aura targets as it is cast (CR 303.4a); a condition in
   its text is NOT on the link for Weight of Conscience's tap cost or Yoke of the Damned's
   "When a creature dies": both gained `unconditional` (0.05 to 0.27, 0.26 to 0.41); and
   Equipment attaches only to your own creature (CR 702.6a), so Oathkeeper's exile is no
   answer to an opponent's creature. (b) A condition, as the old walk read `EnchantedBy` and `EquippedBy`:
   the removal waits on the Aura staying attached (Parallax Dementia, at its fading;
   Oathkeeper, Takeno's Daisho, which exiles its own equipped creature).
3. STOP 2, above: (a) a condition, by reading 2 on the restricted arm, as the old walk read
   it; (b) breadth, since the other arms take every artifact or enchantment. Building (a)
   needs a link fact per arm, which `narrowed` (also read by the impact number) is not.
4. A subtype of a noncreature type (`Subtype:Aura`, `Equipment`, `Vehicle`, `Island`,
   `Mountain`, `Attraction`; Haazda Exonerator, Turn to Dust, Active Volcano). Built as a
   condition by reading 2's wording ("not a card type"); the alternative is a breadth fact
   of one type.

### The independent review, the scoring run, the owner's decision and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-job-read-unconditional.md`, a
  fresh agent): MERGE AFTER TEXT FIXES (applied above), with one thing for the owner
  first: reading 1 is a new reading of every fight and bite, not an undo (above). Both
  conditions are on link facts; the number grep finds only a CR number; all 54 subtype
  restrictions are real; the recount agrees (246 changed, all down: 192 by reading 1, 54
  by reading 2); both mutations fail named tests. A gap older than the slice, logged:
  `Type:` and `Non:` hold real restrictions that do not count (Go for the Throat 0.57 is
  unconditional where Doom Blade and Terror, 0.35, are not).
- Scoring run N186 against N183 (the 55 precons), on the head rebased onto main 68d83bf4:
  14 changed pairs on 4 decks. Virtue and Valor takes Sheltered by Ghosts again where it
  took Berserk (the cut Warbriar Blessing reads 0.42 again); Death Toll takes Go for the
  Throat where it took Accursed Marauder; Call for Backup takes Abrade where it took
  Lightning Bolt; Quandrix Unlimited changes 9 pairs (Counterspell, Negate and Scourge of
  Fleets in; Pongify, Wan Shi Tong, Librarian and Wave Goodbye out, two of them guide
  adds; Rapid Hybridization newly cut).
- The owner, by picker (2026-12-15), shown the three values and N186: every fight or bite
  is conditional (quoted under reading 1). The stops and the noncreature-subtype offer:
  the coordinator's G146.
- The coordinator's run on the frozen head 2c615ab1: lint, format and types clean; the
  whole mtg-utils suite 16,124 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: ONE full dump of the head from main's checkout against main's baseline
  `e67085f9…` (`~/mtg/tuner-work/cause-graph/impact/job-read-unconditional/dump-42d4beb5/`,
  `verdict-mine-42d4beb5.txt`): "VERDICT: nothing the tuner reads moved": the kit dumps no
  job read; the census is the proof.

