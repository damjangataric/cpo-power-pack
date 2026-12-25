# CPO Power Pack

**Five Claude skills for product decisions you have to defend, in one plugin.** You bring the question and what you know. You get one page with an answer, the evidence behind it and what would change it.

| Question | Skill | Ask, for example |
|---|---|---|
| Should we build it? | [build-or-not](https://github.com/damjangataric/build-or-not) | *"Should we build a customer portal?"* |
| Where should our people work? | [fund-or-not](https://github.com/damjangataric/fund-or-not) | *"We have 40 people and five products. Where should they work next year?"* |
| Is the AI feature ready? | [ship-ai-or-not](https://github.com/damjangataric/ship-ai-or-not) | *"Is our support assistant good enough to launch?"* |
| Did it work? | [worked-or-not](https://github.com/damjangataric/worked-or-not) | *"We launched the new checkout in August. Did it work? Here is the export."* |
| Does it look like us? | [brand-system](https://github.com/damjangataric/brand-system) | *"Set up our brand, so your pages look like ours."* |

See what they produce: [damjangataric.github.io/cpo-power-pack](https://damjangataric.github.io/cpo-power-pack/). Created by [Damjan Gataric](https://github.com/damjangataric).

## Install
**Claude on the web, in the desktop app and in Cowork:**
1. [Download the pack](https://damjangataric.github.io/cpo-power-pack/cpo-power-pack-v0.1.0.zip). Keep it as a ZIP file.
2. In Claude, open **Customize > Plugins > Add > Upload plugin** and choose the file.
3. Start a new chat and ask your question.

**Claude Code:**
```bash
claude plugin marketplace add damjangataric/cpo-power-pack
claude plugin install cpo-power-pack@cpo-power-pack
```

**Already using one of these skills on its own?** Remove it first, or Claude has it twice.

The skills need Python 3.8 or newer, which Claude's own code environment has.

## The look of your pages
The pages come in a plain default look. You can also choose Alpine, the look of the sample pages, with your company's initials. Or set up your own brand with brand-system, and the pages use that.

## Your data
The plugin has no server and no connector of its own, and it sends nothing to its author. The skills work in your chat with what you give them and with the tools you have connected to Claude.

## Versions
[CHANGELOG.md](CHANGELOG.md) lists which version of each skill is inside. The pack holds released versions only.

MIT licence. Every skill can also be downloaded on its own.
