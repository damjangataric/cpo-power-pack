# CPO Power Pack

**Five Claude skills for product decisions you have to defend, in one plugin.** You bring the question and what you know. You get one page with an answer, the evidence behind it and what would change it.

For CPOs, product leaders and anyone else who has to defend a product decision.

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
1. [Download the pack](https://damjangataric.github.io/cpo-power-pack/cpo-power-pack-v0.1.1.zip). Keep it as a ZIP file.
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
**The skills work inside Claude. Nothing you type or upload is sent to their author.**

- **No server, no account, no tracking.** The pack has no connector of its own either. The skills run Python scripts where Claude works, to read your files and write the pages. The scripts send nothing anywhere. For the PDF they use a Chrome, Chromium or Edge browser that is already there.
- **Your Claude plan and settings apply.** Claude processes what you share. On Team and Enterprise plans, Anthropic [doesn't train its models on it by default](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training). On Free, Pro and Max, [you choose in your privacy settings](https://privacy.claude.com/en/articles/12109829-how-do-i-change-my-model-improvement-privacy-settings). Anthropic also explains [how long it stores data](https://privacy.claude.com/en/articles/10023548-how-long-do-you-store-my-data).
- **Connected tools are only read.** If you have connected Jira, Confluence, email or other tools to Claude, the skills tell Claude to look up what the decision needs and never to change, send or comment anything.
- **You decide what goes on the page.** Before a page is final, the four decision skills look for names, customer details and confidential figures, and ask you what may stay. Pages that Claude shows as artifacts [are private until you share them](https://support.claude.com/en/articles/9547008-share-artifacts). The `.json` files hold the same information as the pages.
- **Web search:** the skills don't need it. If it is turned on in your Claude, Claude can still use it, as in any chat. To be sure that no company name ends up in a search, turn it off.
- **Fonts:** the default looks bring their own. If your brand uses another Google font, a page can load it from Google Fonts or the jsDelivr font library when it is opened. Those services then see the visitor's internet address, as with any web font, but not what is on the page.

The code is open, so your security team can check all of this. The [website](https://sandoworks.com/cpo-power-pack/) is separate from the skills: it counts visits and downloads with [GoatCounter](https://goatcounter.com/privacy), without cookies.

## If something doesn't work
- **Claude answers without using a skill:** start a new chat and name the skill, for example *"Use build-or-not: should we build a customer portal?"*
- **A skill shows up twice:** remove the copy you installed on its own.
- **There is no PDF:** download the page, open it in your browser and choose **Save as PDF** there.

## Help
Found a problem or missing something? [Open an issue](https://github.com/damjangataric/cpo-power-pack/issues). Issues are public, so leave out company details.

For a security problem, [report it privately](https://github.com/damjangataric/cpo-power-pack/security/advisories/new) instead.

## Versions
[CHANGELOG.md](CHANGELOG.md) lists which version of each skill is inside. The pack holds released versions only.

MIT licence. Every skill can also be downloaded on its own.
