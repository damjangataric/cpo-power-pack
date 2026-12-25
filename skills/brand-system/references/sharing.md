# Packaging and sharing the brand

The working folder (brand.json, tokens, assets) is turned into a **brand pack skill** named `<slug>-brand`. That pack is what makes outputs on-brand: once it's installed, Claude loads it whenever someone creates something for that brand, in any chat.

## First ask: just you, or a team?

Ask before packaging. The answer decides what goes in the pack and which steps you give.
- **Just me:** package with the default, give the individual steps below.
- **A team:** ask who owns the brand (their name goes in the team guide), then package with `--audience team --owner "Name"`. The pack then includes **`TEAM.md`**, a one-page guide for colleagues: how to check the skill is on, what to ask for, where the logos and backgrounds are, who owns the brand, and how updates arrive.

## Build it
```bash
python scripts/package_brand.py <pack> -o dist/ --audience team --owner "Maya Novak"
```
This writes `dist/<slug>-brand/` and `dist/<slug>-brand-v<version>.skill` (a zip of that folder), and records the version and date in the source pack, so the dashboard's Share card can say when the team's copy is out of date. If the brand changed since it was last packaged and the version didn't, the patch number goes up first, so two different packs never share a version. The version is in the file name only: the skill inside is always `<slug>-brand`, so a new version is the same skill, not a second one. The pack contains:

| File | Purpose |
|---|---|
| `SKILL.md` | Trigger description and a one-screen brand summary (colours with hex, fonts, logo rules, voice) |
| `TEAM.md` | Team packs only: the one-page guide for colleagues |
| `brand.json`, `tokens*.json` | The full system (DTCG tokens open in Figma Tokens Studio, Style Dictionary and others) |
| `assets/` | Logos, favicons, backgrounds, icons, example imagery |
| `css/brand.css` | CSS variables for every theme, ready to paste into web outputs |
| `apply/*.md` | Short notes on applying the system to web pages, slides, documents, spreadsheets, charts, images/SVG, and GIF/video |

The `.skill` file and folder contain only what the brand owner put in. Fonts with `commercial` or `adobe-fonts` sources are never bundled.

## Who builds, who uses

One person, the brand owner, builds and changes the brand with brand-system. Everyone else only installs `<slug>-brand`. Keep one working copy: two people building separately end up with two different brands. Changes flow one way: colleagues report problems to the owner, the owner fixes them, packages a new version and shares it again.

## Set it up once: add, keep several, set a default

Give the owner these three steps with every pack. People often think they have to attach the pack to each chat. They don't: a pack is a skill, so it's added once and works in every new chat.

1. **Add it once.** In the Claude app: **Plugins** in the sidebar (claude.ai/plugins) > **Add** > **Upload plugin**, and choose the `.skill` file. If the sidebar still says **Customize**: Customize > Skills > **+** > Create skill > **Upload a skill**. If the upload only takes a `.zip`, rename the ending from `.skill` to `.zip`; it's the same file. This needs code execution switched on.
2. **Keep several.** Each brand is its own skill (`vertigoat-brand`, `hive-brand`), so a company, a side business and clients can sit side by side. Say "use the Hive brand" to pick one. Packs not needed for a while can be switched off in the skills list.
3. **Set a default.** Only needed with two or more brands. In Settings > Your Claude > **Instructions** (in the older layout, Account > Instructions for Claude), add: "Use the <Brand> brand unless I name another." For client work, put "Use the <Client> brand" in that project's instructions instead, so it applies there only.

In Claude Code, the default goes in `CLAUDE.md`: the user's own (`~/.claude/CLAUDE.md`) or the project's.

The person sets the default, not the pack: a pack can't know which other brands someone has. Offer the sentence ready to paste, with the brand's name filled in.

## Share it: simplest first

Give only the steps that fit. Ask about their plan if you don't know it; you can't see their settings, so present these as options, not promises.

1. **Team or Enterprise plan, for everyone: an organisation owner adds it once.** Organization settings > Plugins & skills > Add > Upload a skill, with the `.skill` file (renamed to `.zip` if needed). In newer layouts this sits in the Plugins group of Organization settings. It's then on for everyone, and each person can still switch it off. This needs "Cloud code execution and file creation" and "Skills" switched on in the Policy tab.
2. **Share it with specific colleagues.** In their skills list, the owner shares the skill with named people. Colleagues find it under "Shared with you" and switch it on once. When the owner saves a new version, everyone it's shared with gets it at next use. Skill sharing is on by default for Team plans; an admin can turn it off.
3. **Publish it to the organisation's library,** where anyone in the organisation can find and install it, if the organisation allows publishing (it may need an owner's approval). Approved new versions reach everyone who uses it.
4. **Individual plans: each person uploads the `.skill` file** as in "Set it up once" above. Updates mean uploading the new file again.
5. **Claude Code:** commit the `<slug>-brand/` folder to the repository's `.claude/skills/`, and everyone who pulls the repository has it. For personal use, copy it to `~/.claude/skills/`.

After sharing, the best test is one colleague with nothing but `TEAM.md`: the first deck they make shows whether the pack works without help.

## Updating

Change the source pack with brand-system, log it with `--bump`, and package again. The version in `brand.json` shows in the file name and in the pack's SKILL.md and TEAM.md, so people can tell which version they have. How the new version reaches people depends on how it was shared:
- **Shared with colleagues or published to the library:** save or approve the new version; people get it automatically.
- **Added by an organisation owner:** the owner uploads the new version in Organization settings. Claude's help pages don't describe replacing an owner-added skill in place, so if there's no update option, remove the old one from the library and upload the new one.
- **Uploaded by each person, or copied into Claude Code:** everyone replaces their copy.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Outputs ignore the brand | The skill is switched off, or the request doesn't mention the brand. Ask for "a deck for <brand>". |
| Two brands mixed in one output | Two brand packs are on and the request named neither. Name the brand, or set a default ("Set it up once"). Packs made before v0.3.3 don't know about each other: package them again, or switch one off. |
| The wrong brand is used | The default names another brand, or there is none. Name the brand in the request, and check the instructions in Settings and in the project. |
| No "Upload a skill" or sharing option | The organisation turned skills, code execution or sharing off. Ask an owner. |
| A colleague has old colours | They have an older version. Compare the version in their TEAM.md or SKILL.md with the latest. |
| Fonts look wrong in Word or PowerPoint | The brand font isn't installed. The pack names Office substitutes; install the font or accept the substitute. |

## Claude's built-in Design System type
If the user's Claude has a Design System artifact type, mention that it's a good place to browse the system visually. The brand pack is what carries the system into every chat and into Claude Code. Exporting to that type is on the roadmap.
