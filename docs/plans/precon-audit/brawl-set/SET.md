# Brawl scoring set

Date: 2026-12-18 (fetched 2026-12-18 via `arena-meta`'s client, one fetch per format).

- historic_brawl: queue `Play_Brawl_Historic`. This queue is UNRANKED in Untapped's data (only an `all` bucket): the Platinum-and-up floor could not be applied. Commander games = summed matches of the archetypes of that commander's published lists; the list kept is the published list with most matches.
- competitive_brawl: queue `Brawl_Ladder`, ranks platinum+ (default), same games definition.

| file | commander | games | list's own games | cards |
|---|---|---|---|---|
| lists/historic_brawl/01-the-borg-queen.json | The Borg Queen | 33141 | 4066 | 100 |
| lists/historic_brawl/02-aerid-konstrari.json | Aerid Konstrari | 14225 | 951 | 100 |
| lists/historic_brawl/03-tam-the-possibility.json | Tam, the Possibility | 13591 | 554 | 100 |
| lists/historic_brawl/04-hei-bai-forest-guardian.json | Hei Bai, Forest Guardian | 11922 | 1045 | 100 |
| lists/historic_brawl/05-commander-spock.json | Commander Spock | 11413 | 869 | 100 |
| lists/historic_brawl/06-jace-multiverse-architect.json | Jace, Multiverse Architect | 10156 | 514 | 100 |
| lists/historic_brawl/07-raph-mikey-troublemakers.json | Raph & Mikey, Troublemakers | 8585 | 682 | 100 |
| lists/historic_brawl/08-captain-jean-luc-picard.json | Captain Jean-Luc Picard | 7967 | 1359 | 100 |
| lists/historic_brawl/09-quintorius-fate-splitter.json | Quintorius, Fate Splitter | 7264 | 767 | 100 |
| lists/historic_brawl/10-etali-primal-conqueror.json | Etali, Primal Conqueror | 6964 | 235 | 100 |
| lists/historic_brawl/11-rofellos-llanowar-emissary.json | Rofellos, Llanowar Emissary | 6778 | 141 | 100 |
| lists/historic_brawl/12-sephiroth-fabled-soldier.json | Sephiroth, Fabled SOLDIER | 6750 | 218 | 100 |
| lists/historic_brawl/13-nissa-leyline-tamer.json | Nissa, Leyline Tamer | 6585 | 878 | 100 |
| lists/historic_brawl/14-jadzia-dax-living-legacy.json | Jadzia Dax, Living Legacy | 6425 | 980 | 100 |
| lists/historic_brawl/15-ragavan-nimble-pilferer.json | Ragavan, Nimble Pilferer | 5992 | 3086 | 100 |
| lists/historic_brawl/16-baral-chief-of-compliance.json | Baral, Chief of Compliance | 5713 | 232 | 100 |
| lists/historic_brawl/17-ajani-resolute.json | Ajani Resolute | 5687 | 141 | 100 |
| lists/historic_brawl/18-kotis-the-fangkeeper.json | Kotis, the Fangkeeper | 5585 | 175 | 100 |
| lists/historic_brawl/19-jean-luc-picard-luminary.json | Jean-Luc Picard, Luminary | 5526 | 451 | 100 |
| lists/historic_brawl/20-vraska-soul-of-stone.json | Vraska, Soul of Stone | 5168 | 133 | 100 |
| lists/competitive_brawl/01-leonardo-the-balance-michelangelo-the-he.json | Leonardo, the Balance + Michelangelo, the Heart | 10861 | 666 | 100 |
| lists/competitive_brawl/02-emry-lurker-of-the-loch.json | Emry, Lurker of the Loch | 5758 | 438 | 100 |
| lists/competitive_brawl/03-raph-mikey-troublemakers.json | Raph & Mikey, Troublemakers | 3612 | 151 | 100 |
| lists/competitive_brawl/04-rofellos-llanowar-emissary.json | Rofellos, Llanowar Emissary | 3356 | 207 | 100 |
| lists/competitive_brawl/05-hei-bai-forest-guardian.json | Hei Bai, Forest Guardian | 3177 | 145 | 100 |
| lists/competitive_brawl/06-esika-god-of-the-tree.json | Esika, God of the Tree | 3135 | 183 | 100 |
| lists/competitive_brawl/07-golos-tireless-pilgrim.json | Golos, Tireless Pilgrim | 2892 | 64 | 100 |
| lists/competitive_brawl/08-winota-joiner-of-forces.json | Winota, Joiner of Forces | 2716 | 41 | 100 |
| lists/competitive_brawl/09-the-borg-queen.json | The Borg Queen | 2555 | 104 | 100 |
| lists/competitive_brawl/10-katara-waterbending-master.json | Katara, Waterbending Master | 2517 | 123 | 100 |

Skipped (competitive_brawl): Teferi, Time Raveler and Glarb, Calamity's Augur: their top lists fail `legality-audit` (Minamo, School at Water's Edge: not_legal); next commanders taken. No historic_brawl list failed. No commander lacked a published list among those ranked; no banned commander appeared in the ranked range read.

## Owner's own lists (own/, `owned_cards` removed)

| file | commander | format |
|---|---|---|
| own/competitive-brawl__elspeth1.json | Elspeth, Storm Slayer | historic_brawl |
| own/competitive-brawl__fynn3.json | Fynn, the Fangbearer | historic_brawl |
| own/competitive-brawl__fynn36.json | Fynn, the Fangbearer | historic_brawl |
| own/competitive-brawl__lp5.json | Light-Paws, Emperor's Voice | historic_brawl |
| own/competitive-brawl__namor-dan.json | Namor the Sub-Mariner | historic_brawl |
| own/competitive-brawl__namor72.json | Namor the Sub-Mariner | historic_brawl |
| own/competitive-brawl__tifa4.json | Tifa Lockhart | historic_brawl |
| own/competitive-brawl__eagles__deck-v2.json | The Lord of the Eagles | competitive_brawl |
| own/competitive-brawl__final-v4__new-deck.json | Fynn, the Fangbearer | historic_brawl |
| own/radagast-brawl__new-deck.json | Radagast of Rhosgobel | historic_brawl |

## 2026-12-18: three of the owner's lists re-labelled

`namor-dan`, `namor72` and the Radagast list said `historic_brawl` in their files but hold a card banned there (Wash Away, Chrome Mox, Disruptor Flute): they are Competitive Brawl decks whose files predate that format in the tool. Their copies here now say `competitive_brawl` (the coordinator; the originals are untouched). The other six lists from the competitive-brawl folder keep the `historic_brawl` their files state (legal there), which gives the role-row swaps the set is for.

Committed to the repo on 2026-12-18: the owner's own lists and the top published lists of the most-played commanders, fetched from Untapped.gg's public meta pages on that date; refreshed only when the owner asks or a set changes the format.
