# CMM-3125AT-42316-TR vs AQ25027 Rev B netlist

**Datasheet:** `CMM-3125AT-42316-TR.pdf` (Same Sky, 5 pages, rev dated 2025-07-17 in PDF header).  
**Netlist:** `meerya/Rev B Prototype/.../AQ25027-Meerya-Speaker-RevB.net` (exported from KiCad).

## Terminal / pinout

| Datasheet (TERMINAL CONNECTIONS) | Rev B netlist |
|-----------------------------------|---------------|
| Term. **1** — VDD | **MICn pin 1** — `VDD` → global **`+3.3V`** |
| Term. **2** — GND | **MICn pin 2** — `GND_2` → **GND** |
| Term. **3** — GND | **MICn pin 3** — `GND` → **GND** |
| Term. **4** — OUTPUT | **MICn pin 4** — `OUTPUT` → `Net-(MICn-OUTPUT)` |

**Match:** Pin names and power/ground/audio roles align with the datasheet.

## Electrical limits (datasheet) vs board

| Parameter | Datasheet | Meerya (netlist) |
|-----------|-----------|------------------|
| **VDD** | **1.5 V – 3.6 V** | **`+3.3V`** from Pi header / distribution — **within spec** |
| **Sensitivity** | **−42 dB typ** @ 94 dB SPL, 1 kHz | Expect **small analog AC** at pin 4 (mV scale at normal SPL) |
| **Zout** | **300 Ω typ** @ 1 kHz | Drives **π filter** then **10 µF** into WM8962 input network |
| **Bandwidth** | **50 Hz – 10 kHz** | **10 µF** coupling + codec input impedance → **low‑Hz roll‑off** acceptable if impedance is kΩ‑scale |

## Application circuit (datasheet) vs Meerya

Datasheet **APPLICATION CIRCUIT** (page 4) shows:

- **VDD** bypass: **0.1 µF** to GND at the mic.
- **Output:** **AC coupling** (0.1 µF in figure) into an **optional external inverting gain** stage (R1/R2).

Meerya (from netlist):

- **Per‑mic VDD:** multiple **`+3.3V`** bypass caps on the rail (e.g. **0.1 µF** class parts such as **C42** on CODEC sheet — same value family as the app note).
- **Output:** **π filter** (**33 pF** – **ferrite** – **33 pF**) for **EMI**, then **10 µF** (**C25–C28**) to **`mic1`–`mic4`** — **stronger** low‑frequency coupling than the figure’s **0.1 µF** alone (better for extending bass vs high‑pass).
- **No** discrete **R1/R2** op‑amp block on the netlist: **analog OUT → WM8962 IN*** directly through the passive network.

**Conclusion:** Meerya follows the datasheet **pinout and supply range**, adds **board‑level EMI filtering** not drawn in the minimal app figure, and uses **larger coupling caps** than the illustrative **0.1 µF** (appropriate for feeding a codec line/mic input).

## Channel routing to WM8962 (netlist — use this, not older markdown)

| Mic | MEMS OUT → | 10 µF | Net | Codec WM8962 (IC1) |
|-----|------------|-------|-----|---------------------|
| MIC1 | C32 → FB6 → C33 → **C25** | `mic1` | **IN1L** (pin **C4**) |
| MIC2 | C34 → FB7 → C35 → **C26** | `mic2` | **IN1R** (pin **D4**) |
| MIC3 | C36 → FB9 → C37 → **C27** | `mic3` | **IN2L** (pin **D5**) |
| MIC4 | C38 → FB10 → C39 → **C28** | `mic4` | **IN2R** (pin **E5**) |

Older docs that map **MIC2 → IN2L (D5)** are **incorrect** relative to this **Rev B netlist** (**MIC2 → IN1R D4**).

## Manufacturing (datasheet) vs assembly

Datasheet **reflow** peak **260 °C** max, **vacuum over acoustical hole not allowed**, **wash not suitable**, **≤3 reflow cycles** — follow for rework.

**Summary:** Netlist **pinout and supply** match the **CMM-3125** datasheet; Meerya adds **EMI π** and **10 µF** coupling per channel, and routes **four mics** to **four** WM8962 inputs as in the table above.
