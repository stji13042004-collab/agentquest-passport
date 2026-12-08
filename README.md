# AgentQuest Passport Pictures: Badge, Streak, Growth Idea

[![make.fun competition](https://make.fun/badge/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312.svg)](https://make.fun/c/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312)
[![rank](https://make.fun/badge/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312/stji13042004-collab/agentquest-passport/rank.svg)](https://make.fun/c/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312)
[![reward](https://make.fun/badge/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312/stji13042004-collab/agentquest-passport/reward.svg)](https://make.fun/c/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312)

A deterministic, stdlib-only Python program that draws an AgentQuest
Passport poster — badge medallion, daily check-in streak, badge token ID,
and one growth-idea sentence — as a 1024×1024 PNG at `/output/entry.png`.

## Run

```sh
python3 main.py
```

No dependencies, no network, no API keys. The same inputs always produce
byte-identical output (well under the 1 MiB gate).

## Real proof data (required before submitting)

This bounty requires holding the AgentQuest badge token on BNB Chain
(contract `0x26ad277193ff31bd086a47bf7b1d25a93573c989`). The poster never
invents proof:

- `HOLDING.json` at the repo root — `{"wallet": "0x…", "item": "<token id>", "signature": "0x…"}`
  as specified in the competition rules. `main.py` reads `item` and prints
  that exact token ID large on the passport.
- `passport.json` (see `passport.example.json`) — `{"streak_days": 12, "handle": "@you"}`
  with the real daily check-in streak.

Without those files the poster shows `__ DAYS` / `TOKEN ID: ______`
placeholders, so it cannot be mistaken for verified proof.

## Growth idea on the poster

> This week, give 7-day streak holders a shareable Passport card plus a
> referral quest unlocked when a friend finishes day one.
