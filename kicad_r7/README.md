# AmigaHID r7 — hardware prototype

Copied from `kicad_r6`. **Prepared for a factory quotation and prototype CAM
review; not released for manufacture.** The r6 project is unchanged.

## Current design

- **70 × 66 mm**, four copper layers, nominal 1 mm PCB. The bounding rectangle is
  2.9% smaller than r6's 70 × 68 mm board. All assembled components are on top.
  The DB9 edge extends 6 mm under the housings; KiCad Y now spans -6..60 mm,
  retaining all component and route coordinates.
- Bare RP2350A, 4 MB Winbond QSPI flash, and left-facing RMC20452T / RM2 radio.
- Centered 35.5 × 33.7 mm OLED, two DE9 ports, mini-DIN keyboard and two stacked
  USB-A ports. The CH334P hub uses two of its four downstream channels.
- USB-C and a side-actuated RECOVERY switch at the bottom right.
- H1–H4 are shared OLED/base/main-PCB mounts. H5/H6, the A500 header, extra power
  header and selector jumper are removed. UART/SWD use bare pads.
- Hierarchical schematic: a block-diagram root page plus five functional sheets
  (Amiga I/O, Controller, Power, USB, Reset & Recovery).

Open [the KiCad project](amigahid.kicad_pro). The normal editable design is
[the schematic](amigahid.kicad_sch) and [the PCB](amigahid.kicad_pcb).
The matching enclosure is in [`../case_r7`](../case_r7/README.md).

## Power and recovery

Mini-DIN pin 4 remains a 5 V power input. The TPS2116 automatically gives
USB-C priority and falls back to the keyboard supply when USB-C is removed.
It has reverse-current blocking, so the two supplies are not directly joined.
See the [TPS2116 datasheet](https://www.ti.com/lit/ds/symlink/tps2116.pdf).
DE9 pin 7 (+5 V) on each joystick port also feeds `AMIGA_5V` through a B5819W
Schottky (D7/D8), so a setup with only joystick cables still powers the board and
enables the Amiga signal switches. The diodes block back-feed into the DE9 pins;
with the keyboard cable connected, mini-DIN pin 4 remains the direct source.
Joystick-only `AMIGA_5V` sits one Schottky drop lower (about 4.6 V). The same
current caution applies: measure before relying on any Amiga port for the radio
or USB peripherals. No power-selection jumper is needed.

The [A4000 user guide, appendix B-8](https://device.report/m/e9fdb1a480863f0ee437f3aaf1a4cf073445989ed93d380fc9f8956629044f95.pdf#page=85)
rates keyboard power at **100 mA**. The user's current revision operates from
this port; r7 preserves that option, but its new MCU, hub, radio, display and
peripherals require a fresh current measurement. The 500 mA hold PTC is shared
by both USB-A ports and does not establish available Amiga current.

USB-C can also power normal operation from an adequately rated 5 V supply.
Use a supply rated for at least 1 A for prototype testing. This board does not
negotiate USB PD or read Type-C current advertisements. A PC's unconfigured
USB port is not a guaranteed normal-operation power source: hold RECOVERY
before connecting a PC for service. Keyboard-only operation must stay within
the actual Amiga/cable budget; adding USB-C power does not raise that rating.

| State | Action and result |
|---|---|
| Amiga off, PC recovery | Hold RECOVERY, connect USB-C, wait at least 0.1 s, release. |
| USB-C already connected | Press/release RECOVERY to enter ROM recovery. |
| Normal operation from USB-C supply | Connect power without holding RECOVERY. |
| Return to keyboard-powered operation | Remove USB-C, then press/release RECOVERY to reboot normally. |
| Return to USB-C-only normal operation | Unplug/reconnect USB-C without holding RECOVERY. |

Recovery is implemented in hardware. RECOVERY_N low presets the SN74HCS74 latch;
Q2 pulls QSPI-CS low through R6, U7 selects the PC data path, and U11 removes
USB-A power. The Amiga signal switches are disabled whenever `AMIGA_5V` (keyboard
or joystick power) is absent or recovery is selected. Thus invalid application flash does not
prevent button-based ROM recovery. This assumes normal RP2350 OTP settings;
permanently disabling ROM USB boot in OTP is outside this prototype design.

U13 (TPS3808G33) monitors the shared 3.3 V rail and holds RUN low
until the rail exceeds its nominal 3.07 V threshold and the reset-release
delay expires. CT is intentionally unconnected for a nominal 20 ms delay.
C41 provides local 100 nF bypassing; R12 remains the 10 kΩ RUN pull-up.
This allows the external flash to power up before the MCU starts its boot ROM.

The switch grounds RECOVERY_N, pulled up by R26 (10 kΩ). This net drives
both U13's manual-reset input and U9's preset input. U13's automatic reset
output drives RUN only, so cold-start and brownout resets do not themselves
request BOOTSEL. Button release also receives the supervisor's reset delay.
The recovery latch still retains the requested USB mode after release.

The latch uses Schmitt inputs and a separate 100 kΩ/100 nF clear delay. U12 translates
USB VBUS to 3.3 V with power-off protection. At power-up with the button held,
both asynchronous latch inputs can be asserted: the documented state has
both outputs high, while U13 holds RUN low to keep the MCU reset and D2 keeps USB-A power off.
Hold the button until the clear delay has expired, then release. The same
button without USB-C performs a normal reset. There is no firmware timing or
double-tap dependency.

U11 ramps the 220 µF host reservoir with 10 nF on CT (about 26.6 ms typical
10–90% rise at 5 V). Reservoir charging is about 33 mA over that interval,
before peripheral load and tolerances. Recovery leaves this branch off.
Direct USB-C bypass is 4.7 µF + 100 nF; the mux soft-starts the main board
supply. U6, an AP63200 buck, makes +3V3; R30/R31 (75k / 24k) set
0.8 V × (1 + 75k / 24k) = 3.30 V and C42 is its feed-forward capacitor. Check actual inrush, recovery current and USB suspend behavior on the
first assembled board. No USB compliance certification is implied.

## Placement and capacitor review — 2026-10-14

The required connectors and OLED stay fixed. U2 moved toward the first DE9
connector; U3 now occupies the MCU's right side. U8 was moved and rotated toward
the stacked USB-A connector. Pull-up arrays and local bypass parts were moved
with the signal groups. The signal-net minimum-spanning-tree estimate fell
from 1904 to 1607 mm (15.6%); this is a placement metric, not measured routed
length, timing or signal-integrity proof.

Most resistors and local bypass capacitors are already **0402**. The OLED
pull-ups and several inherited bypass capacitors use **0603**. The 10 µF supply
capacitors remain **0805**. Replacing all 0805 parts with 0603 would save little
board area and can reduce effective capacitance at operating voltage.

For C10/C11, Samsung's typical 25°C DC-bias curves give:

| Part | Package / rating | Effective pair capacitance at 3.3 V |
|---|---|---|
| Former C59461, CL10A226MQ8NRNC | 0603, 22 µF / 6.3 V | about 19.5 µF |
| Selected C45783, CL21A226MAQNNNE | 0805, 22 µF / 25 V | about 29.8 µF |

These typical values exclude initial tolerance, temperature and aging; they
are not guaranteed minima. The larger parts provide more transient margin.
Sources: [Samsung 0603 curves](https://product.samsungsem.com/mlcc/CL10A226MQ8NRN.do),
[Samsung 0805 curves](https://product.samsungsem.com/mlcc/CL21A226MAQNNN.do), and
[AP6320x application guidance](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf).
C3's displayed voltage was also corrected to 25 V to match its existing C15850
part number.

### USB-A bulk capacitor

150 µF is a sensible nominal value: at −20% initial tolerance it gives 120 µF.
The USB hub guidance calls for at least 120 µF of low-ESR reservoir capacitance
per hub; that can be shared by these two adjacent ports on the same power rail.
See [Microchip AN17](https://www.microchip.com/content/dam/mchp/documents/OTH/ApplicationNotes/ApplicationNotes/AN17-APID.pdf).

The former RVT standard electrolytic's supplier table leaves the ESR limit
blank. C4 is upgraded to **220 µF / 10 V polymer, C19270700**, with
specified **35 mΩ at 100 kHz**, in approximately the same 6.6 mm square body
area. Its initial minimum capacitance is 176 µF. It is listed at $0.1657 each
at quantity 5 ($0.1302 at 50), before shipping/taxes, checked 2026-10-14.
[Supplier part](https://www.lcsc.com/product-detail/C19270700.html),
[manufacturer family datasheet](https://datasheet.lcsc.com/datasheet/pdf/25cd8a66a5cec751f287aca4fb3a3d5c.pdf?productCode=C19270700).

C4 remains between the keyboard and stacked USB connectors: their spacing
leaves room for it, and its supply connection can run beside the USB connector.
It does not obstruct the OLED. Rotating the original capacitor into the narrow
gap caused courtyard conflicts; the horizontal orientation is retained.
The supplier lists 5.8 mm height, while the family table shows a 7 mm variant;
confirm the exact ordered part. The case clearance model uses 8 mm, also
covering the 7.72 mm height of the supplier's STEP model.

### Two 12 MHz crystals

Y1 is the RP2350A clock reference and Y2 is the CH334P USB hub reference.
Each passive crystal belongs to a separate on-chip oscillator. Connecting one
crystal to both oscillators is not a valid replacement. A common active clock
would need a clock distribution and startup design; using an MCU-generated
clock would also couple hub operation to firmware/reset behavior.

The WCH datasheet section 6.2 describes a crystal-free mode, but says some
parameters may depart from USB requirements and availability depends on the
ordered variant. Both crystals are retained by the 2026-10-14 design decision.
WCH's v2.91 datasheet specifies approximately 16 pF internally on each XI/XO
pin and recommends no external load capacitors. Matching the selected
10 pF-load crystal still requires allowance for board and pin capacitance.
Sources: [WCH datasheet](https://www.wch.cn/downloads/CH334DS1_PDF.html)
and [RP2350 reference design](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf).
C5 provides local 3.3 V ceramic bypass near the USB service circuitry.

A lower-ESR capacitor helps hot-plug droop, but also changes charging inrush.
Measure both USB hot-plug behavior and startup through the actual Amiga cable.
The larger reservoir is behind U11, which disconnects it during recovery.

### Smaller flash option

A 4 × 3 mm USON flash, **W25Q32JVUUIQ / C2999380**, could replace the current
SOIC-8 flash without reducing the 4 MB capacity. Current LCSC listings put it
at about $2.53 versus $1.65 for the selected C5355146 at quantity 1, or $1.91
versus $1.17 at quantity 100. It saves package area but increases BOM cost and
requires a new footprint and routing. The SOIC part is retained because it fits.
Sources: [SOIC flash](https://www.lcsc.com/product-detail/C5355146.html) and
[USON flash](https://www.lcsc.com/product-detail/C2999380.html), checked 2026-10-14.

## Library and sourcing

Everything the board uses is in one project library: symbols in
`amigahid.kicad_sym`, footprints in `amigahid.pretty` and 3D models in
`amigahid.3dshapes` (referenced as `${KIPRJMOD}/amigahid.3dshapes/...`). The
library holds only parts that are on this board.

The schematic has **115 assembled parts** (49 unique LCSC codes). Every one has
`LCSC Part #`, `MPN` and `Manufacturer` fields and a 3D model; Fabrication
Toolkit exports the BOM from these fields. H1–H4 (bare M3 holes) and J2 (UART/SWD
copper pads) are board features, excluded from the BOM, with no part number or
model. The OLED module and its mounting hardware are separate assemblies (see
below); the PCB BOM includes their J3 header.

Most footprints and models are LCSC/EasyEDA imports. The DE9 footprint was
reconstructed from its LCSC supplier drawing, and its model is KiCad's DSUB-9
socket: it matches the contact pitch and mounting centres but has longer pins
than the purchased part, so use the supplier drawing for mechanical decisions.
The RM2 model is Raspberry Pi's official one; the TPS3808 uses KiCad's
generic SOT-23-6 body. The original, uncorrected imports are in git history.

The library footprints carry these corrections to the supplier imports: RM2 pad geometry
and antenna keepout, connector shield pin numbers, USB-C combined power lands,
NPTH locating pegs, stacked USB shield row pitch, and four paste apertures on
the RP2350 exposed land. The MCU's local regulator/decoupling topology follows
the official [RP2350 hardware design reference](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf)
(see [Third-party notices](#third-party-notices)).

### OLED and mounting hardware

The display is the retained r6 **SH1106 I2C module**, 3.3 V, 35.5 × 33.7 mm
board with 3.1 mm holes on a 30.5 × 28.6 mm pitch. Pin order is **3V3, GND,
SCL, SDA**; do not substitute a GND-first module. r6 recorded its drawing and
pin table ([dimensions](../case_r7/reference/oled-dimensions-r6.png),
[pinout](../case_r7/reference/oled-pinout-r6.png)) but no manufacturer or LCSC
code, so those drawings are the purchasing specification.

Mounting, per board: 4 × M3 female/female nylon hex spacer, 12 mm long,
≤ 6.35 mm across flats; 4 × M3 × 12 mm nylon countersunk screw (head
≤ 6.4 mm) from the base into the spacers; 4 × M3 × 5 mm nylon screw, OLED
into spacers. The factory fits the display and hardware as an extra assembly
operation; no user soldering is planned.

Factory assembly was selected on 2026-10-14. The stock figures below are from
that day's public JLC listings; they are not reserved material or an accepted
assembly quote. Check live JLC stock for every part when ordering.

| Item | Selected LCSC part | JLC public stock on 2026-10-14 |
|---|---|---:|
| Stacked USB-A | C2341 | 3,310 |
| Mini-DIN | C77848 | 2,060 |
| Two female DE9 connectors | C50380980 | 1,711 |
| RM2 radio | C49451547 | 117 |
| RP2350 regulator inductor | C42411119 | 75 |
| Recovery latch | C2866652 | 619 |

The r6 HOOYA DIN-603 / C7428703 really was stocked in the earlier snapshot.
It now has zero direct LCSC stock and only one in public JLC stock, below the
listed placement minimum. J7 uses **CONNFLY DS1093-01-PN60 / C77848** instead.
Its drawing specifies 1.1 mm signal holes, 2.3 mm shield holes and 13.7 mm shield
spacing. The front face stays at the existing case opening. The supplier
footprint needed corrections to shield-hole size and central-tab position;
the corrected footprint is in `amigahid.pretty`. C54573054 is a larger
full-size DIN connector, so it is not a substitute for this mini-DIN socket.

Keep the exact Abracon L1: winding polarity is part of the RP2350 regulator
reference layout. The factory's small stock count needs reconfirmation before
ordering. Do not substitute an arbitrary 3.3 µH inductor.

R9's LCSC number was corrected from C25118 (47 Ω) to **C25117 (470 Ω)** to
match the RM2 DOUT-combining circuit. The other selected resistor/capacitor
values were compared with supplier descriptions. D4–D6 add ground-referenced
TPD2EUSB30 ESD protection at both USB-A channels and the USB-C service channel;
these add about $2.05 in initial-tier parts cost. U2/U3 remain cost-review
candidates, but a substitute must retain 5 V signal handling, 3.3 V translation
and specified power-off isolation.

### Stacked USB-A availability and fit

The selected J4 **907-111A1012D10200 / C2341** is available: the direct LCSC
page checked on 2026-10-14 lists **3,310 immediately shippable units**, minimum
and order multiple five, at **$0.1855 each for five** before discounts,
shipping and taxes. The earlier out-of-stock sourcing note has been corrected.
[LCSC listing](https://www.lcsc.com/product-detail/C2341.html).

The board has the drawing's 13.10 mm shield-column pitch, 5.80 mm shield-row
pitch and 2.60 mm contact-row pitch. Shield holes are 2.30 mm; all eight contact holes now use the drawing's
0.92 mm recommendation. The 14.60 mm body width excludes the wider 15.50 +/- 0.20 mm
features. The case opening is now 16.90 mm wide, allowing 0.60 mm per side around
the 15.70 mm maximum envelope. Check retention on the 1 mm PCB too.
[Supplier drawing](https://datasheet.lcsc.com/datasheet/pdf/a0b416dc2d0ad40e281371fbd00e5e99.pdf?productCode=C2341).

The supplier drawing calls the housing high-temperature thermoplastic, while
the LCSC Chinese product description says it is not high-temperature rated.
Neither establishes a soldering temperature/time profile. Plan separate
through-hole assembly after SMT reflow unless the supplier confirms a suitable
profile. [LCSC Chinese listing](https://item.szlcsc.com/2717.html).

## Review results and remaining order gates

The configured KiCad checks report **zero ERC violations, zero DRC errors and
zero unconnected items**; DRC lists two silkscreen-clipping warnings (L1's
pin-1 dot and the REC label).
The October 2026 layout audit also confirmed that all purchased parts are on
top with project-relative models, the 70 × 66 mm outline, connector drills,
no bottom silkscreen and no L3 signal crossings beneath the bottom USB pairs.
USB layer transitions have ground holes within 2 mm. L2 contains no signal
tracks. These checks are not measured signal integrity.

The explicit **JLC04101H-7628 nominal 1 mm** stackup is recorded in the board.
Main outer USB pairs use 0.2474 mm width / 0.1501 mm gap for the calculator's
90 Ω target; short pad escapes and the USB2 connector neck use narrower copper.
The fabricator must confirm the construction and impedance. The filled L3
plane was inspected after moving the control routes out of the USB corridor.

Both case halves rebuild as closed, single-solid meshes. The modeled hardware
intersection is empty, including the new USB shield-tail floor pockets. This
is a nominal geometry check; connector retention, tolerance and actual fit
still need the first assembled board. The retained r6 OLED drawings are in
`../case_r7/reference/`, with the same 3V3–GND–SCL–SDA pin order.

**Specify epoxy-filled, copper-capped electrical vias (IPC-4761 Type VII).**
The layout has thermal and other vias in or close to solder lands. Tenting
alone does not prevent solder loss there. Connector and mounting holes must
remain open. The native PCB and exported via list identify the holes to fill.
This can increase four-layer fabrication cost; obtain a quote for this exact
process, nominal 1 mm thickness and ENIG. See [JLC via covering guidance](https://jlcpcb.com/help/article/pcb-via-covering)
and the fabrication requirements below.

**The board does not yet include the latest schematic changes.** Run Update PCB
from Schematic, then place and route D7/D8 (DE9 5 V Schottkys, near J5/J6) and
R30/R31/C42 (U6 feedback, close to its FB pin), and delete the old +3V3 trace
to U6 pin 1, which is now `BUCK_FB`.

Before ordering, obtain the factory's acceptance of:

1. The stackup, filled/capped via process, impedance target and thickness.
2. All 49 part numbers, actual batch allocation, placement minima and attrition.
3. Factory through-hole soldering after SMT reflow, 1 mm connector retention,
   and a placement preview confirming the explicit JLC rotations and polarity.
4. Installation of the retained r6 OLED and specified nylon hardware.

### Fabrication and assembly requirements

- **PCB:** 70 × 66 mm including the left antenna recess (use Edge.Cuts),
  4 layers, nominal 1.0 mm, ENIG, solder mask both sides, no bottom silkscreen.
- **Stackup:** JLC04101H-7628, 35 µm / 0.2104 mm prepreg / 15.2 µm / 0.5 mm core /
  15.2 µm / 0.2104 mm prepreg / 35 µm.
- **Impedance:** 90 Ω differential on the outer-layer USB main runs, 0.2474 mm
  width / 0.1501 mm gap; pad escapes and the USB2 neck are narrower. The
  factory must confirm.
- **Vias:** all electrical vias epoxy-filled and copper-capped (IPC-4761
  Type VII), including those in or near solder lands. Do not fill plated
  connector holes or NPTH locating/mounting holes.
- **Assembly:** top side only. SMT reflow, then qualified selective, wave or
  manual soldering for the through-hole connectors; do not reflow connectors
  without an approved profile.
- **Polarity to check in the placement preview:** U1/U8 exposed pads,
  U6/U10/U11/U12/U13 pin 1, Q1–Q3, D2/D7/D8 cathodes, D3 LED, C4 positive
  terminal, L1 winding dot, SW2 contacts.
- **Paste:** use the segmented U1 exposed-pad apertures from F.Paste; review
  stencil thickness for the 0.4 mm-pitch MCU.
- **Connectors:** J4 contacts 0.92 mm finished holes, shields 2.30 mm; J7
  contacts 1.10 mm, shields 2.30 mm. Check retention on the 1 mm board.
- **Display:** the retained r6 SH1106 module and nylon hardware
  ([OLED and mounting hardware](#oled-and-mounting-hardware)).
- **Substitutions:** none without electrical and mechanical review, especially
  L1, connectors, clocks, flash, the power mux and the isolation parts.

### Assembly export defaults

Identical purchased parts now have identical Value, Footprint and LCSC fields.
Circuit roles such as CC1, BOOTSEL and hub decoupling are in the separate
`Function` field. Fabrication Toolkit therefore emits **49 BOM rows for 115
components**, without splitting identical LCSC parts across multiple rows.

The project saves **Apply automatic translations = off** in
`fabrication-toolkit-options.json`. Each assembled symbol and PCB footprint has
an explicit `FT Rotation Offset` field (counter-clockwise degrees added to the
footprint angle); Update PCB copies it from the schematic. Do not turn
generic translations back on: its package-name rules rotate these LCSC parts
incorrectly. This is the documented [Fabrication Toolkit field mechanism](https://github.com/bennymeg/Fabrication-Toolkit#attributes).

The audit corrected the exported rotations of U1, U2, U3, U5, U8, U9, U11,
U12 and Q1-Q3, plus L1's dotted end and D3's cathode. D2 is correct with its
cathode toward the bottom edge. Four parts need a non-zero offset:
- L1, 180°: JLC's L1 dot is at +X at zero degrees while the PCB's marked
  pad 1 is −X.
- D3, 180°: JLC's D3 cathode is −X while the imported footprint's cathode
  pad 1 is +X.
- U13 (TPS3808), 180°: the factory preview put its pin 1 on pad 4.
- U6 (AP63200), 270°: the factory preview drew its leads 90° from the pads.

The L1 and D3 STEP orientations also match the physical pins. Twenty-five
footprints have physical pin-1 dots, cathode bars or a positive-terminal mark
on top silkscreen.

The factory placement preview of 2026-12-18 confirmed pin 1, cathode or
positive terminal for every other polarized part, including D7/D8, L2 (pin 1
on BUCK_SW) and the SW1/SW2 actuators facing the board edge. U4 (RM2) has no
factory model, so its pin 1 must be checked against the supplier drawing.

For a new upload use `production/gerbers.zip`, `production/bom.csv` and
`production/positions.csv`, generated together after the checks below.
The current browser order retains its earlier upload and manual corrections;
local exports do not change that order. RM2 and DE9 lack useful JLC placement
models, so factory CAM must use the supplier drawings and numbered pads.

The [electrical review](#electrical-review-2026-10-14) below covers startup,
recovery, source takeover, backfeed, inrush and the voltage budget.
In particular, the shared PTC is not a precise 500 mA current limiter and does
not guarantee 500 mA at either USB port. At 0.5 A its specified 0.70 Ω maximum
post-trip resistance alone would lose 0.35 V; switches, cable and copper add
further loss. Establish the intended load from measurements.

The first order should be a small prototype batch. Build the
[`BOARD_HIDPICO_REV7` firmware](../doc/installation.md#rev7-rp2350a-and-rm2), then test
USB-C-only recovery with invalid flash, two peripherals, Amiga supply
current/droop/backfeed, radio operation and case fit. The firmware has not
been physically validated on r7.

### Cost discussion

The 2026-10-14 JLC prices gave **about $23.71 per board** at initial part-price
tiers. This excludes OLED, mounting hardware, PCB, assembly/setup, case,
shipping and tax; it is not a factory quote. The RM2 is about $6.53, the two
interface buffers total $4.07, and the three USB protectors total $2.05.
The buffers and protection parts are useful future cost-review candidates,
provided replacements preserve voltage tolerance, power-off isolation and ESD
performance. Both independent crystals and the current SOIC flash are retained.
Factory setup and filled-via charges may matter more for a small batch than
minor resistor/capacitor savings.

## Editing and checks

The KiCad schematic is the source of truth; the board follows it through
Update PCB from Schematic and is otherwise edited by hand. Keep parts that
share an LCSC code identical in Value, Footprint and MPN, so Fabrication Toolkit
puts them on one BOM row. `tests/check-r7-pins.py` (repository root, needs
`kicad-cli`) checks the firmware GPIO map against this schematic.

The scripts that migrated r6, generated the first placement, routing, stackup
and rules, corrected the supplier libraries and attached models are in git
history up to commit 16f7df1; the `circuit.json` cross-checks and the
assembly/stock exports up to commit 931305f.

Fill zones, run ERC and DRC with schematic parity, then generate the
Fabrication Toolkit outputs in `production/`. The DRC settings ignore some checks, including
library footprint filters, missing courtyards and tuning-profile geometry;
there are no per-item DRC exclusions. Copper clearances and connectivity remain
enabled. DRC does not prove electrical correctness or physical fit.

USB recovery current/suspend behavior, clock startup, RF behavior, two-device
operation, Amiga backfeed isolation and connector insertion forces require the
[prototype tests](#prototype-tests-in-order).

### Cold-start reset verification

The supervisor threshold and delay follow the
[TI TPS3808 datasheet](https://www.ti.com/lit/ds/symlink/tps3808.pdf).
The selected W25Q32JV requires 20 µs from VCC(min) to chip select going low.
Check +3V3 at the flash, RUN, RECOVERY_N and QSPI-CS on an oscilloscope:
normal keyboard-powered and USB-C-powered starts must boot application flash;
held RECOVERY with USB-C must enter ROM recovery. Repeat with slow supply ramps,
short power interruptions and source handover. Supervisor addition has not
been physically validated.

### Menu lever wiring and assembly

SW2 is an [ALPS SLLB510100](https://tech.alpsalpine.com/e/products/detail/SLLB510100/)
on the USB-C edge, aligned with the case slot at X=35 mm. Terminal C and the
mechanical anchors connect to ground. The three contacts are active low:

| Contact | Net | RP2350 GPIO | Pull-up |
|---|---|---|---|
| 1 / CCW | MENU_LEFT_N | 14 | R27, 10 kΩ to 3.3 V |
| 2 / CW | MENU_RIGHT_N | 15 | R28, 10 kΩ to 3.3 V |
| T / push | MENU_PUSH_N | 16 | R29, 10 kΩ to 3.3 V |

The REV7 firmware debounces these contacts and provides
[lever menu controls](../doc/runtime-configuration.md#rev7-menu-lever). RECOVERY remains a
separate hardware function. With the board powered, check each input is high
at rest and goes low only for its corresponding action before enabling menu
operation. Confirm the desired left/right sense with the assembled enclosure.

The switch footprint/model originated in the
[JLCEDA](https://lceda.cn/)/[EasyEDA Official Library](https://easyeda.com/),
part C125039. The four signal/common lands use the ALPS 1.0 × 1.6 mm dimensions;
the two 1.1 mm locator holes are unplated. The courtyard reserves the case's
conservative 14.2 × 9.5 mm motion envelope with 0.1 mm assembly clearance.
Check the supplier drawing and a physical sample before production.
The project-relative WRL model has a -0.2 mm Z correction to put the body top
at 2.2 mm and the locating lugs 0.6 mm below the seating plane. The importer's
untransformed STEP is deliberately not used; check exported factory 3D files
for the switch rather than assuming WRL inclusion in a STEP export.

The power components leave this movement envelope clear. Verify regulator
startup, ripple and load transients on the revised placement. Procurement
stock and tape orientation for C125039 still require factory confirmation.

## Electrical review (2026-10-14)

A datasheet, connectivity, layout and nominal mechanical review for the first
prototype; no board measurements or USB/RF certification. Points not covered
above:

- **Source priority:** USB-C is TPS2116 VIN1, `AMIGA_5V` VIN2; MODE follows VIN1.
  The 30k/10k divider sets a nominal 4.0 V priority threshold (about
  3.63–4.39 V with reference and resistor tolerances). Takeover is automatic,
  but supply droop and cable impedance can still reset the board; do not
  promise interruption-free switching until measured.
- **USB host branch:** the shared PTC (MF-NSMF050-2) is not a precise current
  limit. Two ports are not each guaranteed 500 mA; verify USB-A voltage at the
  intended load and reduce it if necessary. Soft-start is not proof of USB
  inrush compliance.
- **Isolation:** Q1 enables U2/U3 only when `AMIGA_5V` is present; Q3 overrides
  this in recovery. The bus switches' Ioff behaviour prevents back-powering
  through the signals when 3V3 is absent. Confirm connector leakage on hardware.
- **Recovery details:** `USB_PRESENT` comes from a 5 V-tolerant, Ioff-rated LVC
  Schmitt buffer. R20 (100k) and the BAT54W clamp ON to RUN while reset is
  held, below 35 µA; the diode's ≤ 0.24 V at 0.1 mA is under U11's 0.5 V VIL.
  The AO3400A pulls QSPI-CS low through 1k against a 10k pull-up (about 0.3 V)
  for hardware ROM entry. USB removal clears the latch but does not reset the
  MCU. Do not program OTP settings that disable ROM USB boot.
- **Clocks and USB:** RP2350 uses its reference-design crystal load network; the
  CH334P uses its internal ~16 pF per pin. Verify both crystals' startup and
  frequency with a low-capacitance probe. RP2350 USB is full speed (12 Mbit/s);
  the hub does not make the upstream link high speed. USB main pairs stay on the
  outer layers with ground-return vias at layer changes.
- **Protection:** TPD2EUSB30 on each external data channel; C4 is 220 µF / 10 V
  low-ESR polymer (176 µF minimum).

Sources: [TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf),
[SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf),
[SN74LVC1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf),
[TPS22918](https://www.ti.com/lit/ds/symlink/tps22918.pdf),
[RP2350](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf),
[RP2350 hardware design](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf),
[CH334](https://www.wch.cn/downloads/CH334DS1_PDF.html),
[MF-NSMF](https://bourns.com/docs/product-datasheets/mf-nsmf.pdf),
[Microchip AN17](https://www.microchip.com/content/dam/mchp/documents/OTH/ApplicationNotes/ApplicationNotes/AN17-APID.pdf).

### Prototype tests in order

1. Inspect assembly orientation and resistance to ground before power. Use a
   current-limited bench supply first; measure SYS_5V, 3V3, 1V1 and regulator
   startup without USB peripherals.
2. With the Amiga disconnected and application flash erased or invalid, hold
   RECOVERY, attach a PC to USB-C, release after 0.1 s. Confirm the ROM drive,
   a successful flash and repeatability across slow/fast ramps and button bounce.
3. Scope RUN, RECOVERY_CLR, BOOTSEL, USB_HOST_ENABLE and host VBUS during cold
   and warm recovery. Confirm host power stays off and startup current stays
   within the service-port budget.
4. Test keyboard-only, joystick-only (each DE9 port), USB-only and combined
   supplies; measure `AMIGA_5V` and the D7/D8 drop at load in joystick-only
   mode. Connect/remove each source and measure reverse current into the
   inactive connector and signal leakage with the Amiga off. Record resets
   during takeover.
5. Measure idle, radio-peak and display current. Establish the permitted
   Amiga-powered peripheral budget with the actual Amiga and cable before
   enabling the radio or two devices.
6. At the intended USB-A loads, measure VBUS droop and hot-plug behaviour,
   including 220 µF charging, PTC voltage loss and temperature.
7. Build the r7 firmware (GPIO map, RM2 control, USB hub). Verify two USB HID
   devices, both DE9 ports, the mini-DIN keyboard and the SH1106 display.
8. Check both 12 MHz oscillators, USB enumeration and recovery reliability,
   radio operation and antenna clearance in the assembled enclosure.
9. Dry-fit the OLED, nylon mounts, case, connectors and cables. Check the USB
   shield-tail pockets, 1 mm-PCB connector retention, RECOVERY access and snap
   fits.

## Third-party notices

The RP2350 core layout follows Raspberry Pi's RP2350A minimal design, provided
under this license:

> Copyright (c) 2026 Raspberry Pi Ltd
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

`amigahid.3dshapes/DSUB-9_Socket_Horizontal.step` and `SOT-23-6.step` come from
the [KiCad 3D model library](https://gitlab.com/kicad/libraries/kicad-packages3D),
licensed under [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode)
with the [KiCad library exception](https://www.kicad.org/libraries/license/).
`rpi_rmc20452t.step` is Raspberry Pi's RM2 model. The remaining footprints and
models come from the LCSC/EasyEDA component library.
