# Tone of voice

The verbal part of the identity. It decides whether a perfectly styled deck still sounds like the brand.

## Depths
| Depth | Needs | Manifest fields |
|---|---|---|
| 1 Defined | 3+ traits and one example line | `voice.traits[]`, `voice.examples[]` |
| 2 Systematic | 5+ words to use, 5+ to avoid, audiences | `voice.wordList.use/avoid`, `voice.audiences[]` |
| 3 Enforced | 3+ writing rules; no conflicts; an example per audience | `voice.rules[]` |

## Ask
- "Describe how the brand sounds in three words." If they're stuck, offer contrasting pairs: formal / casual, playful / serious, bold / modest, technical / plain.
- "Write one sentence the brand would actually say." Or take one from their website or brand book (ingest collects lines near "tone of voice"). Store it with a note on why it works.
- "Which words feel like you, and which make you cringe?" Typical avoids: synergy, leverage, best-in-class, revolutionary, game-changing.
- "Who do you talk to?" For example customers, investors, job candidates. Add an example line for each.

## Commands
```bash
python scripts/brand_edit.py add <pack> voice.traits "warm"
python scripts/brand_edit.py add <pack> voice.examples '{"text": "Your parcel is at 2,140 metres. So is Klaus.", "note": "The fact first, then one dry line."}'
python scripts/brand_edit.py add <pack> voice.wordList.use "fresh"
python scripts/brand_edit.py add <pack> voice.wordList.avoid "world-class"
python scripts/brand_edit.py add <pack> voice.audiences '{"name": "Customers", "notes": "Friendly, second person"}'
python scripts/brand_edit.py add <pack> voice.rules "Sentence case for headings"
```

## Watch for
- Traits must describe how the brand *writes*, not its values ("sustainable" is a value; "plain-spoken" is a voice).
- Don't paste long copyrighted text from their materials into the pack; summarise it into traits and rules.
