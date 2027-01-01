# Amiga Board View

An open explorer for Amiga motherboards and expansion cards, for people who repair them and people who make new ones. Pick a board, find a part, follow a signal from pin to pin, and see where it goes. Use it at **[amigainfo.com](https://amigainfo.com)**, or [offline](#use-it-offline).

[![Six signals followed at once on the A4000 Rev B, each in its own colour](docs/pictures/traces.webp)](https://amigainfo.com/#board=a4000&signal=_AS&signal=R_W&signal=_CDAC&signal=_RESET&signal=A_21&signal=D_24)

**It never guesses a connection.** People cut and bridge traces based on what it shows, so anything not known from the sources is shown as unknown.

## What it does

### Find a part and see what it talks to

Open a part and lines go to every other part it shares a signal with (the star view), so you can see at a glance which chips are involved. The panel lists each pin, its signal and where it goes.

[![U152 on the A4000 Rev B with star lines to the parts it shares signals with, and _KBRST followed in yellow](docs/pictures/follow.webp)](https://amigainfo.com/#board=a4000&part=U152&signal=_KBRST)

### Turn the board in 3D

The 3D switch shows the board as a slab you can turn, tilt and flip to match one on the bench, with the same part, signals and star lines as the flat view. Part heights are estimated from the package type, not measured. The flat 2D view stays the tool for close tracing.

| Several signals round U890 | One part and its connections |
|---|---|
| [![Followed traces in colour round U890 in 3D](docs/pictures/3d-traces.webp)](https://amigainfo.com/#board=a4000&signal=_AS&signal=R_W&signal=_CDAC&signal=_RESET&signal=A_21&signal=D_24&view=3d) | [![U152 in 3D with its star lines](docs/pictures/3d.webp)](https://amigainfo.com/#board=a4000&part=U152&signal=_KBRST&view=3d) |

**Layers apart** pulls the copper layers away from each other, so inner layers and the vias of a followed signal can be seen.

[![The A4000 Rev B's copper layers pulled apart, with six followed signals running between them](docs/pictures/layers.webp)](https://amigainfo.com/#board=a4000&signal=_AS&signal=R_W&signal=_CDAC&signal=_RESET&signal=A_21&signal=D_24&view=3d)

### Check a port's pinout

Opening a port (serial, parallel, video, floppy, game ports, keyboard, internal floppy, IDE, power) shows its pinout: a drawing of the connector with each pin's signal, and a switch between looking into the port and looking from behind at the solder side. The drawing always says which way it is seen. Next to each pin is the net the board has on it, and any difference from the pinout is marked and explained. Pins whose signal no source confirms say "not confirmed". Search finds ports by name.

[![The A1200 Rev 2B's RGB video port with its pinout](docs/pictures/port.webp)](https://amigainfo.com/#board=a1200-r2b&part=CN9)

### Know what voltage to expect

Hover a pin, or follow a signal, to see the voltage a working board should have there, with the reason: a supply, or what the resistors on the signal set (the A2000's audio reference is 2.5 V, by R209 and R210). "When nothing else drives it" is the resting level of a signal that chips or a connector can change, and those pins are named. They are worked out from the board's parts, not measured, and a signal the parts do not settle shows none.

### Read the schematic beside the board

The Schematic button shows the board's Commodore schematic from amigawiki.org beside it: opening a part finds its reference on the sheets, followed signals are marked in their colours, and a click on a marked name goes to it on the board. A dashed mark is only a possible match (a similar name, a bus label, or another revision). Machines with a schematic but no open board yet can be opened on their own and searched.

### Keep bench notes

Write down what you measured, tried or replaced, on a pin, a part or anywhere on the board. Notes stay in your browser, and a set of notes (an overlay, for example one repair) can be exported to a file, sent with a board to someone else, added to and sent back.

## Where the boards come from

amigapcb.org, which many of us relied on for this, was retired in December 2026. Amiga Board View is built only from openly licensed board data, so anyone may use, copy, fix and host it. That now includes Chris's own boards from amigapcb.org, published under CC BY-SA 4.0 (see below).

## Boards

[![The start page with every board, by machine](docs/pictures/start.webp)](https://amigainfo.com/)

| Board | What it is | Source | Licence |
|---|---|---|---|
| A4000 Rev B | Replica of the original board | [Acill/A4000RevB](https://github.com/Acill/A4000RevB), pad sizes and sides from [scratje/a4000](https://github.com/scratje/a4000) | GPL-3.0 (scratje: GPL-3.0-or-later) |
| A500+ (Rämixx500) | Open remake of Rev 8A.1; some parts and traces differ | [SukkoPera/Raemixx500](https://github.com/SukkoPera/Raemixx500) | CC BY-NC-SA 4.0 |
| A2000 Rev 6.2 | Open remake; some parts differ | [rhaamo/kicad-amiga2000](https://github.com/rhaamo/kicad-amiga2000) | CC0 |
| ReAmiga 1200 Rev 1.0, 1.1, 1.2, 1.4, 1.4.1, 1.5 and 1.7 | Open remakes of the A1200 Rev 1D.4 with fixes and additions, each revision on its own | John Hertell, [reamiga.info](https://www.reamiga.info/) | The author's terms, per revision (below) |
| A1200 Rev 1D.4 clone | Clone of the Commodore board; the author says it is untested | John Hertell, reamiga.info | The author's terms |
| A3000 Rev 9.4 (ReAmiga) | Open remake of the A3000 | John Hertell, reamiga.info | The author's terms |
| ReAmiga 3000TH Rev 1.0 | Open remake of the A3000 with SIMM sockets and other changes, through-hole parts | John Hertell, reamiga.info | The author's terms |
| ReAmiga 3000 Rev 1.0, 1.3 and 1.4 | The same with surface mount parts and more additions, each revision on its own | John Hertell, reamiga.info | The author's terms, per revision |
| ReAmiga 3000 Rev 1.4e | The newest revision; nobody has built it yet, says the author | John Hertell, [ChuckyGang/ReAmiga3000](https://github.com/ChuckyGang/ReAmiga3000) | The author's terms |
| A3000 daughterboard Rev 9 | Open remake of the A3000's slot board (not a motherboard); no build report found | [iansbremner/Amiga-3000-Daughterboard](https://github.com/iansbremner/Amiga-3000-Daughterboard) | GPL-3.0 |
| ReAmiga 4000CR | Open remake of the A4000 CR Rev D | John Hertell and Róbert Tihanyi, reamiga.info | The author's terms |
| ReAmiga 4000CR Rev 1.4c | The newest revision | John Hertell and Róbert Tihanyi, [ChuckyGang/ReAmiga4000CR](https://github.com/ChuckyGang/ReAmiga4000CR) | The authors' terms |
| ReCD32 | Open remake of the CD32 | John Hertell and Róbert Tihanyi, reamiga.info | The author's terms |
| A500 Rev 8A | Original Commodore board | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A600 Rev 2A | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A1200 Rev 1D.1 | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A1200 Rev 2B | Original Commodore board | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A4000D Rev 2 | Original Commodore board | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A4000D Rev B | Original Commodore board | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A4000T Rev 4 | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| CD32 Rev 3 | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| CD32 Rev 4.1 | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| A2386SX Rev 1.0 | Original Commodore board (beta) | Chris (Scrat), Amiga PCB Explorer, [amigapcb-data](https://github.com/stefanskotte/amigapcb-data) | CC BY-SA 4.0 |
| ReA4091 Rev 4, ReA4091 Rev 3 and ReA4091 Mini | Open remakes of the Commodore A4091 SCSI-2 card, made with the blessing of its designer, Dave Haynie | [a4091/a4091-hardware](https://github.com/a4091/a4091-hardware) | CC BY-SA 4.0 |
| A4092 Rev C | Open design: a modern re-implementation of the A4091 | [a4091/A4092](https://github.com/a4091/A4092) | CC BY-SA 4.0 |
| A4770 Cheetah (prototype) | Open design, work in progress: an Ultra-Wide SCSI card; its author says do not build it yet | [a4091/cheetah](https://github.com/a4091/cheetah) | Author's permission |
| Blizzard 1240/1260 | The phase5 accelerator for the A1200, reverse engineered. For tracing and repair of broken original cards: the firmware of its seven MACH111 chips was never released | John Hertell, [ChuckyGang/Blizzard1260](https://github.com/ChuckyGang/Blizzard1260) | The files state no terms; shown under the author's terms for his other boards |

The ReAmiga boards are read from their Sprint-Layout files and Gerbers. The Gerbers are the copper the boards were made from, so connections come from copper that touches. Sprint files have no pin numbers and few signal names; on the ReAmiga 1200, 3000 and 4000CR boards those come from the designer's own KiCad versions, and pins shown as `?1`, `?2` are on parts that changed since. The ReCD32 has no KiCad version: its pads are numbered in the order the file lists them, never called pins, its nets have generated names such as `Net-(U8-Pad1)`, and it carries a banner: a missing line is not proof that there is no connection. Its star view leaves out the nets that fill an inner plane layer unless asked. Each board quotes the terms in its own files. The ReAmiga 1200 Rev 1.0 to 1.4.1 files say "Free for you to do what you like with. please do not evolve and close."; the later ReAmiga files say "Feel free to use it. BUT if you change it let it be open. It is ok to sell it at a hobby-basis." and ask companies to contact the authors first. The A1200 clone's files state no terms of their own.

About the A4000 pad data: scratje's board file started out on amigapcb.org, and its author later released it under GPL-3.0-or-later. That release is what makes it usable here.

The ten original Commodore boards credited to Chris (A500 Rev 8A, A600 Rev 2A, A1200 Rev 1D.1 and Rev 2B, A4000D Rev 2 and Rev B, A4000T Rev 4, CD32 Rev 3 and Rev 4.1, A2386SX) are Chris's own Amiga PCB Explorer data, published with the holder's agreement under CC BY-SA 4.0 at [stefanskotte/amigapcb-data](https://github.com/stefanskotte/amigapcb-data). Thank you, Chris. Several were marked beta by Chris, and his notes are shown with each board. Pins whose netlist name the copper contradicts are shown as unknown.

Each board is described in `boards/<id>/board.yaml`: its sources pinned to an exact version, its licence, how it differs from the original, and which nets are power and ground (the star view leaves those out unless asked). The viewer shows the same details for every board. Schematic links point to [amigawiki.org](https://www.amigawiki.org/doku.php?id=en:service:schematics) (CC BY-NC-ND 3.0).

## Port pinouts

Each port type is one file in `pinouts/`, with every pin's signal and the sources it comes from (`pinouts/_sources.yaml`: the Amiga Hardware Reference Manual and the Commodore schematics). `boards/<id>/pinouts.yaml` says which connector is which port. The build compares every pin with the net the board has on it. A difference stops the build until it is explained in that file's `known` list, and the explanation is shown with the pin. A pin no source confirms is written `signal: null` with the reason. Not covered yet: the audio and composite jacks, Zorro, CPU and video slots, and the A500's expansion edge connector.

## Licences

- **Code** (everything in `tools/`, `web/` and `tests/`): GPL-3.0-or-later, see `LICENSE`. The licences of the packages inside the chat are in `chat.LICENSES.txt` on the site.
- **Chip pins** (`chips/logic.yaml`) are read from the [KiCad symbol library](https://gitlab.com/kicad/libraries/kicad-symbols), CC BY-SA 4.0, and stay under that licence. `chips/custom.yaml` names its sources per chip; the Super DMAC's pins are from [ReSDMAC](https://github.com/mbtaylor1982/ReSDMAC) (CC BY-SA 4.0). `chips/pals.yaml` has facts per pin, worked out from the equations in [Amiga-GALs](https://github.com/reinauer/Amiga-GALs); none of its files are here.
- **Board data** keeps the licence of the source it comes from, listed per board above and in each `board.yaml`. The site and the offline file combine boards side by side. No board's data is relicensed.
- **The pictures** in `docs/pictures/` show board data and keep its licence: the A4000 Rev B ones are GPL-3.0 (Acill, scratje), the A1200 Rev 2B one and the A500 Rev 8A on the start page are CC BY-SA 4.0 (Chris (Scrat), Amiga PCB Explorer). `tools/readme_shots.py` takes them again.
- The site is free and non-commercial, as some of the sources require.

Thanks to Acill, scratje, SukkoPera, rhaamo, John Hertell, Róbert Tihanyi and amigawiki.org for opening up their work.

## Ask your own agent

`https://amigainfo.com/mcp` is an MCP server for Claude, ChatGPT, Codex, VS Code, Cursor and others: read-only, no account. Ask "no video on RGB, but composite works" and the agent traces both paths on your board and suggests what to check. The connections come from the board data; the causes are the agent's reasoning. **Connect your agent** on the site has the steps for each client.

Or chat in the viewer itself: the Agent tab on amigainfo.com takes your own model, by signing in with OpenRouter or with your own API key for Claude, OpenAI or Gemini. What you write and your key go straight from your browser to that provider; this site gets neither. It can show you the part, signal or schematic sheet it means. Tick **Send my notes on this board too** and it starts from what you have already measured; that is off until you tick it. What it says about causes is its own reasoning, so measure first.

## Use it offline

The site loads one board at a time. For the bench there is also one HTML file with every board inside: build it yourself (below) and use `dist/Amiga-Board-View.html`. It works from your disk with no network.

Links can point at a board, a part and signals, for example `#board=a4000&part=U152&signal=_KBRST`. The address updates as you click, so you can copy it to share what you see.

## Build it yourself

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once
npm --prefix web ci                        # once; needs Node 24
.venv/bin/python tools/fetch_sources.py    # board sources at their pinned versions
.venv/bin/python tools/convert.py          # -> build/boards.json, checks tracks against nets
.venv/bin/python tools/build.py            # -> dist/ (the site, data/, and the offline file)
.venv/bin/pytest tests && npm --prefix web test
.venv/bin/python tools/test_viewer.py      # offline file; add --serve for the site. Needs Google Chrome
```

## Add a board

Boards come in through pull requests. Every pull request is converted and checked automatically. Pull requests from branches of this repo also get a preview link. The steps are in [`CONTRIBUTING.md`](CONTRIBUTING.md), and for coding agents in [`AGENTS.md`](AGENTS.md).

Board data must come from openly licensed designs, schematics, scans or your own measurements. Please don't submit data taken from other PCB Explorer sites: it was never released openly.
