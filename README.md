# Myford Lathe Tools

A Windows desktop app (Python + Tkinter) with workshop calculators for Myford lathes.
Each tool is a tab; more can be added later (see "Adding a tool").

![Spindle speeds](screenshots/spindle-speeds.png)

## Download

Newest build: [MyfordLatheTools.exe](https://github.com/mendip-defender/myford-calc/releases/download/latest/MyfordLatheTools.exe)
(rebuilt automatically on every change to `main`; also on the [Releases page](../../releases)). Download it and run it. No installation or Python needed. (Windows SmartScreen may warn
about an unsigned program the first time: choose "More info", then "Run anyway".)

### Updating

**Help > Check for updates** compares your copy with the newest build on GitHub, lists what has
changed and offers the download. Replace your old .exe with the new one; saved machines and settings
are kept. The app only contacts GitHub when you choose this. Copies built with `build.bat` do not
know which commit they came from, so they show the date of the newest build instead.

## Tools

### Spindle speeds
* Every motor belt / headstock belt / back gear combination for the selected machine, slowest first.
* **Supply frequency correction.** Type the frequency (50 Hz UK mains, 60 Hz, or any value for an
  inverter / VFD driven motor). Two methods:
  * *Slip-compensated* (default): speed = synchronous speed (120 × Hz ÷ poles) − nameplate slip.
    1425 rpm @ 50 Hz becomes 1725 rpm @ 60 Hz and 675 rpm @ 25 Hz.
  * *Proportional*: speed scales with frequency (1710 rpm @ 60 Hz).
* **Back gear (low gear) filter:** show both, direct only or back gear only. Back gear rows are shaded.
* **Belt diagram and setup steps** for the selected speed: which motor pulley step, which cone step,
  and whether back gear is in or out.
* **Find a speed** from material cutting speed and work diameter, or from a target rpm.
* **Edit / copy** a machine: motor nameplate rpm, Hz and poles; each belt position as a ratio or as
  measured driver and driven pulley diameters; back gear ratio. Your machines are saved in
  `%APPDATA%\MyfordLatheTools\machines.json`.
* Export the table to CSV.

### Screwcutting (change wheels)
* Built from the Myford chart plates, transcribed row by row (`myford_tools/core/charts.py`):
  * **8 TPI leadscrew** (standard UK machines): 33 inch pitches, 5 fine feeds and 28 metric pitches,
    with Driver, 1st stud, 2nd stud and Leadscrew gears.
  * **3 mm metric leadscrew**: 24 metric pitches and 24 inch pitches, with the fixed 25T driver and the
    A1/A2, B1/B2 and C positions.
  Every row is checked by calculation in `tests/test_charts.py`.
* Pick a Unified (UNC, UNF) or ISO metric thread, or a custom TPI / pitch. The chart setting is shown
  first; calculated alternatives from your own change wheels can be listed under it. "Whole Myford
  chart" lists every row, including the feeds.
* A gear diagram and numbered steps show which gear goes on each stud, which are idlers, and which
  compound pairs go back/front.
* No quick-change gearbox support: Jack's lathe uses change wheels only.

### 3-jaw offset
* Packing thickness to put under one jaw of a self-centring 3-jaw chuck so the bore comes out a
  wanted distance off the work's centre, or the offset a given packing produces.
* Main result: Marvin Klotz's formula, which allows for the width w of the jaw contact face:
  Packing = 1.5e - r + 0.5 sqrt(4r² - 3e² + 2ew√3 - w²) (e offset, r work radius).
  When w is at least e × 1.732 the work bears on the flat of all three jaws and the packing is
  exactly 1.5e; the app switches to that automatically (the formula gives the same value at the
  changeover).
* Shown alongside: Machinery's Handbook point-contact formula (Klotz with w = 0) and the 1.5 × offset
  rule. Example, 50 mm work, 3 mm offset: 4.365 (point), 4.493 (4 mm jaws), 4.500 mm (rule, and any
  jaw over 5.2 mm wide).
* The jaw width is remembered between runs. `tests/test_chuck.py` checks the formula against an
  independent simulation of the jaws closing on the offset work.
* Drawing of the chuck, packing, work and bore, and the dial indicator reading to check it
  (2 × offset).

### Thread wires (three-wire measurement)
* Threads: ISO metric coarse and fine, UNC, UNF, BA (47.5°), BSW, BSF, ME 32 and 40 TPI, BSP (G)
  (55° Whitworth form), or a custom thread of any of the three forms.
* Best wire size, W = P / (2 cos(half angle)), and the usable range (wire must stand proud of the
  crest and touch the straight flank; 0.505P to 1.010P for 60° threads).
* Enter the wires you own (mm or inch). They are listed best first, with where each touches the flank
  relative to the pitch line and the reading you should get over the wires.
* Type one or more readings over the wires. The app works out the pitch diameter from
  M = E + W(1 + 1/sin a) - (P/2) cot a, shows how far you are from the target (basic pitch diameter
  unless you type your own), and how much more depth to take. No rake or compression correction.

### Tapping & centre drills
* Tapping drill tables for every thread series above: the standard metric drill, how much thread it
  leaves, the nearest number, letter or fraction drill, and a larger drill (60% thread or more) for
  tough materials.
* Drill sizes are transcribed from published charts, listed in `myford_tools/core/drills.py`. ME drills
  are chosen for about 75 to 85% thread, because published figures for some 40 TPI sizes leave over 90%.
* Click a thread, or type any drill size (`6.8`, `1/4`, `No. 21`, `F`), to see which centre drill starts
  the hole, in BS 328 (BS1 to BS7) or metric DIN 333 sizes, and how wide to cut the cone.
* There is no standard for matching centre drills to twist drills. The app picks the smallest one whose
  pilot hole takes the web at the drill's tip, taken as 1/5 of the drill diameter.

![Tapping and centre drills](screenshots/tapping-centre-drills.png)

## Where the Super 7 figures come from

Myford do not publish pulley diameters, so the built-in Super 7 profile is fitted to the Myford
spindle speed plate (1425 rpm, 50 Hz motor):

| | | | | | | | | |
|---|---|---|---|---|---|---|---|---|
| Ungeared | 2150 | 1480 | 1020 | 700 | 615 | 425 | 290 | 200 |
| Geared | – | – | 130 | 90 | 80 | 55 | 40 | 25 |
| App, direct | 2158 | 1467 | 1020 | 693 | 621 | 422 | 294 | 200 |
| App, back gear | (280) | (190) | 132 | 90 | 80 | 55 | 38 | 26 |

* The plate pairs speeds about 1.47 apart: the same cone step on the High and Low motor belt range.
* 290 × 2150 ≈ 615 × 1020, so the two cone pulleys are identical and reversed.
* A least-squares fit gives countershaft speeds of 541 rpm (Low) and 796 rpm (High), and a back gear
  of 7.72:1. Direct speeds are within 1.3% of the plate; geared speeds are within the plate's rounding.
* The two "–" positions are the fastest back gear speeds, which Myford say not to use. The app hides
  them unless you tick "Include speeds Myford advise against".

[lathes.co.uk](https://www.lathes.co.uk/myford/) lists a slightly different set (27 to 2105 rpm); the
plate is preferred. If you measure your own pulleys, use **Edit / copy** and enter the diameters.

## Running from source

```
py -3 -m pip install -r requirements-dev.txt   (only needed for building the exe)
py -3 run_app.py
```

Python 3.10 or newer from python.org (Tkinter is included).

## Building the Windows .exe

Double-click `build.bat` (or run it in a Command Prompt). It creates a virtual environment, installs
PyInstaller, runs the tests and builds `dist\MyfordLatheTools.exe`, a single file you can copy anywhere.

GitHub Actions (`.github/workflows/build-windows.yml`) runs the tests and builds the exe on every
push; the exe is attached to the workflow run, and each push to `main` replaces the "Latest build"
release (tag `latest`) with the new exe. Publishing a GitHub release (Releases > Draft a new
release, tag e.g. `v0.5.0`) builds the exe again and attaches it to that release.

## Tests

```
py -3 -m unittest discover -s tests -v
```

## Adding a tool

1. Create `myford_tools/tools/my_tool.py` with a class based on `Tool` (see `tools/base.py`) whose
   `build(parent, ctx)` returns a `ttk.Frame`.
2. Put the calculations in `myford_tools/core/` (no Tkinter there) and add tests in `tests/`.
3. Add the class to `TOOLS` in `myford_tools/tools/__init__.py`. It appears as a new tab.

`ctx` (`AppContext`) gives every tool the shared machine list and the selected machine.

## Layout

```
run_app.py                    entry point
myford_tools/app.py           main window and shared AppContext
myford_tools/core/            calculations (motor, machine, profiles, belts, threads, changegears, charts)
myford_tools/ui/              shared widgets (belt diagram, machine editor)
myford_tools/tools/           one module per tab
tests/                        unit tests
MyfordLatheTools.spec         PyInstaller build settings
build.bat                     Windows build script
```
