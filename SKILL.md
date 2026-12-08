---
name: kicad-pcb
description: "Accurate PCB design in KiCad: schematic capture, footprints, board layout, DRC, manufacturing output, and MCP-based live automation. End-to-end flow for turning any idea into a fab-ready board."
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

# kicad-pcb

> Accurate PCB design in KiCad — from idea to fab-ready Gerbers.
>
> This skill walks you through the full KiCad flow with an accuracy-first mindset:
> schematic capture, footprint creation/verification, PCB layout, design rule checks,
> manufacturing output, and live automation via an MCP server that connects pi directly
> to KiCad. Written for anyone — whether you are laying out your first board or your
> fiftieth — and emphasizes checks that catch mistakes before they become expensive spins.

## Core principle: verify at every step

A PCB mistake is expensive. The cheapest error to fix is the one caught in Eeschema
(schematic), before you order boards. Work in this order and never skip a verification
gate:

1. **Project setup** — template, libraries, grid, units
2. **Schematic** — symbols, values, nets, ERC
3. **Footprints** — verify every pad against the datasheet before placing
4. **Netlist import** — import to PCBnew, check connectivity
5. **Board setup** — stackup, design rules, constraints
6. **Placement** — grouping, orientation, connector placement first
7. **Routing** — traces, zones, differential pairs, length matching
8. **DRC** — run, fix, repeat until clean
9. **Manufacturing output** — Gerbers, drill files, BOM, pick-and-place, 3D preview
10. **Final review** — visual + checklist before ordering

---

## 1. Project setup

### Create the project

- Open KiCad, **File > New > Project**. Choose a folder and name. KiCad creates a `.kicad_pro` file and a `.kicad_sch` schematic.
- Set **File > Board Setup > Design Settings** to match your fab house (most use metric, but verify).
- **Working units**: pick mm or mil and stay consistent. Do not switch mid-project.

### Libraries

- Use the official KiCad symbol and footprint libraries where possible.
- For project-specific parts, create a local library folder inside the project:
  - `kicad-symbols/` for custom symbols (`.kicad_sym`)
  - `kicad-footprints/` for custom footprints (`.pretty/`)
- Add them in **Preferences > Manage Symbol Libraries** and **Manage Footprint Libraries** using relative paths (so the project moves without breaking links).

### Grid

- Schematic: default grid is fine for placement, but snap symbol pins to grid when wiring.
- PCB: set the routing grid to match your fab's minimum trace/space (e.g. 0.1 mm or 4 mil). Use a coarse grid for placement, fine grid for routing.

---

## 2. Schematic capture (Eeschema)

### Symbols and values

- Place symbols from the library (`A` key). Match the footprint field to the exact part you will buy (digikey/mouser part number in the footprint field or a custom field).
- Set **Reference** (e.g. `R1`, `C1`, `U1`) and **Value** (e.g. `10k`, `0.1uF`, `STM32F407`).
- Add **Footprint** field explicitly for every part — do not rely on auto-assignment.
- Add **DNP** (do not populate) or **DNI** fields for optional parts; mark them clearly.

### Wiring and nets

- Wire with the wire tool (`W`). Avoid crossing wires without a junction dot — KiCad adds a dot automatically when wires connect on a pin, but double-check T-junctions.
- Use **net labels** (`Net label` tool or `L` key) instead of long wires running across the page. Same net label = same net.
- Use **hierarchical sheets** for complex designs: place a sheet symbol, enter it, draw the sub-sheet, connect with hierarchical labels.
- No unconnected pins on ICs unless the datasheet says to leave them open. Tie unused inputs to rail or ground as specified.

### Electrical Rules Check (ERC)

- Run **Eeschema > Inspect > Electrical Rules Check** (or the bug icon).
- ERC reports: unconnected pins, power pin conflicts, multiple drivers, net label issues.
- **Fix every ERC error.** Warnings: review each one and either fix it or explicitly dismiss with a reason.
- Do not proceed to PCB layout until ERC is clean.

### Annotation

- Run **Tools > Annotate schematic** to assign reference designators (R1, R2, C1…).
- Re-annotate after adding/removing parts so designators stay sequential.

---

## 3. Footprints (critical for accuracy)

A wrong footprint is the most common PCB spin cause. Verify every footprint against the manufacturer's datasheet **before** placing it on the board.

### Footprint checklist (datasheet vs. KiCad)

For every footprint, compare these against the datasheet's recommended land pattern:

- [ ] Package name matches (e.g. `0805`, `SOIC-8`, `QFN-32-5x5`)
- [ ] Pad count matches pin count
- [ ] Pad pitch matches exactly
- [ ] Pad width and length match the land pattern (not the body size — use the *recommended land pattern* dimensions)
- [ ] Pad-to-pad gap meets your fab's minimum (commonly 0.15 mm / 6 mil)
- [ ] Overall footprint outline matches the part body
- [ ] Pin 1 marker is correct and matches the schematic symbol pin 1
- [ ] 3D model (`.step`/`.wrl`) matches, if you use 3D preview

### Creating a custom footprint

When a part isn't in the library:

1. **Footprint Editor**: open the `.pretty` library, **File > New Footprint**.
2. Name it clearly: `<Package>-<PinCount>P<Pitch>_<Size>` (e.g. `SOIC-8P1.27mm_5x6mm`).
3. Draw pads using the **Pad** tool. Set:
   - Pad type: SMD or Through-hole
   - Shape: Rect, Circle, Oval, or Round rect
   - Size: from datasheet land pattern
   - Position: relative to footprint origin (0,0), usually center of the part
4. Add **reference** (`Ref**`) and **value** (`Value**`) text on the `F.Fab` layer (do not place on copper).
5. Add a **courtyard** on the `F.CrtYd` layer — the keep-out area around the part. Use the datasheet's courtyard or a generous margin.
6. Add **silkscreen** on `F.SilkS` — outline the part body, add pin 1 marker.
7. Save and assign in the schematic via the footprint field.

### Footprint verification workflow

1. Open the footprint in the Footprint Editor.
2. Enable the grid at the datasheet's units.
3. Place a pad, read its exact X/Y and size from the properties panel.
4. Compare each dimension to the datasheet land pattern table.
5. If it matches, save. If not, edit before using.

---

## 4. Netlist import and board setup

### Import to PCBnew

- In Eeschema: **File > Export > Netlist** (or the PCB icon). Save the `.net` file.
- Open PCBnew (`.kicad_pcb`). **File > Import > Netlist**, select the `.net` file.
- All footprints appear stacked on top of each other. This is normal — run placement next.

### Board Setup (**File > Board Setup**)

- **Layers**: set copper layers (2-layer, 4-layer, etc.). For 2-layer: `F.Cu` and `B.Cu`. For 4-layer: typical stackup is Signal / Ground / Power / Signal.
- **Design Rules**: set clearance, trace width, via size to your fab's capabilities (common proto fab: 6/6 mil trace/space, 8 mil vias, 0.35 mm min hole).
- **Vias**: define via types (through-hole, blind, buried if your stackup supports it).
- **Text and graphics**: set sizes for silkscreen and fab layers.

### Constraints

- Add differential pair constraints if you have USB, HDMI, Ethernet, etc.
- Add length matching for high-speed traces (DDR, PCIe, matched-length buses).
- Add net classes for power nets (wider traces), sensitive nets (wider clearance), etc.

---

## 5. Placement

### Order of placement

1. **Connectors and interfaces first** — USB, power jack, headers, antennas. These dictate board edges.
2. **Power components** — regulators, inductors, capacitors near the ICs they power.
3. **Main processor / MCU** — center it, orient so pins break out cleanly.
4. **Decoupling capacitors** — place as close as possible to each IC power pin, on the same side of the board.
5. **Crystals / oscillators** — close to the MCU, with ground vias nearby.
6. **Passives** — resistors, capacitors, LEDs around the edges or between ICs.
7. **Mounting holes** — at board corners, keep away from traces and components.

### Placement rules

- Orient polarized components consistently (e.g. all capacitors with stripe in same direction).
- Keep high-current traces short and wide.
- Keep analog and digital sections separate; split ground planes carefully if needed.
- Leave room for routing between IC pins (check the escape routing before committing to placement).
- Do not place components over mounting holes or keep-out areas.
- Keep connectors away from board edges unless required by the enclosure.

---

## 6. Routing

### Interactive router

- Select a net in the ratsnest (airwires), click to start routing, click to end.
- Use `V` to add a via when switching layers.
- Use `U` to undo the last segment.
- Route power traces first (wide, short), then signals, then high-speed/differential.

### Trace width

- Signal: 0.2 mm (8 mil) is common for low current.
- Power: calculate based on current (use a trace width calculator). 1 A often needs ~0.5 mm on outer layers with 1 oz copper.
- Keep trace width consistent within a net class.

### Zones / pours

- **File > Board Setup > Zones** to add copper pours.
- Common: ground pour on bottom layer (`B.Cu`) for 2-layer boards; dedicated ground plane on internal layer for 4-layer.
- Connect pour to ground net (`GND`).
- Add via stitching between ground pours on different layers.
- Keep power pours away from sensitive analog traces.

### Differential pairs

- Route differential pairs together (USB D+/D-, Ethernet TX+/TX-, etc.).
- Keep the pair tightly coupled, equal length, symmetric vias.
- Use KiCad's differential pair routing tools and length tuning.

---

## 7. Design Rule Check (DRC)

- Run **PCBnew > Inspect > Design Rules Checker** (the bug icon).
- DRC checks: clearance violations, unconnected tracks, shorted pads, via-in-pad issues, annular ring, hole size.
- **Fix every DRC error.** A board with DRC errors will likely fail at the fab or not work.
- Common DRC errors to watch:
  - Pad-to-pad clearance too small
  - Track-to-pad clearance too small
  - Unconnected pad (forgot to route a net)
  - Via too close to pad or track
  - Annular ring too small (hole too close to pad edge)

Re-run DRC after every change. Do not order boards until DRC is 100% clean.

### DRC via CLI

You can also run DRC from the command line with kicad-cli:

```
"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb drc board.kicad_pcb
```

This saves a `board-drc.rpt` file with all violations.

---

## 8. Manufacturing output

### Gerbers

- **File > Plot**. Select layers:
  - `F.Cu`, `B.Cu` (copper)
  - `F.SilkS`, `B.SilkS` (silkscreen)
  - `F.Mask`, `B.Mask` (solder mask)
  - `F.Paste`, `B.Paste` (solder paste, for stencil)
  - `Edge.Cuts` (board outline — required!)
  - `F.Adhes`, `B.Adhes` (optional)
- Set format to Gerber X2 or X3 (ask your fab).
- Check **Plot footprint attributes** and **Plot reference values** as needed.
- Use the **Plot preview** to visually inspect each layer before generating.

### Drill files

- **File > Plot > Generate Drill Files**. Excellon format is standard.
- Include both plated and non-plated holes if your board has them.
- Set drill origin to absolute (matching Gerber origin).

### BOM (Bill of Materials)

- In Eeschema: **Tools > Generate Bill of Materials**. Use a BOM plugin (e.g. `bom2csv.xsl` or a community plugin).
- Columns: Reference, Value, Footprint, Quantity, Manufacturer Part Number (if you added it).
- Review that every part has a value and footprint.

### Pick-and-place (centroid) file

- **File > Fabrication Outputs > IPC-356 Netlist** or use a community plugin for centroid.
- Required by assembly houses if you order PCBA.

### 3D preview

- **PCBnew > View > 3D Viewer**. Rotate, inspect component clearance, check that 3D models align with footprints.
- Verify no components collide with each other or the board outline.

---

## 9. Final pre-order checklist

Run this before clicking "Order":

- [ ] ERC is clean (schematic)
- [ ] DRC is clean (PCB)
- [ ] Every footprint verified against datasheet land pattern
- [ ] Pin 1 orientation correct on all polarized parts
- [ ] Decoupling caps placed next to power pins
- [ ] Board outline on `Edge.Cuts` layer is a closed shape
- [ ] Gerbers plotted and visually inspected layer-by-layer
- [ ] Drill files generated
- [ ] BOM generated and reviewed
- [ ] 3D preview shows no collisions
- [ ] Fab house capabilities match your design rules (trace/space, via size, min hole)

---

## Delivery gate

Before declaring a board ready to order, run this gate and report PASS/FAIL:

- [ ] ERC clean — no unresolved errors *(R-PCB-01)*
- [ ] DRC clean — no clearance or connectivity violations *(R-PCB-02)*
- [ ] Every footprint dimension verified against datasheet land pattern *(R-PCB-03)*
- [ ] Gerbers plotted, all required layers present including `Edge.Cuts` *(R-PCB-04)*
- [ ] Drill files generated *(R-PCB-05)*
- [ ] BOM complete with references, values, footprints *(R-PCB-06)*
- [ ] 3D preview inspected, no collisions *(R-PCB-07)*
- [ ] Design rules match fab house capabilities *(R-PCB-08)*

If any item is FAIL, fix it and re-run. A board ordered with an open DRC error is a wasted spin.

---

## MCP: live KiCad automation

This skill now includes an **MCP server** (`kicad-mcp-server.py`) that connects pi directly to KiCad 7/8/10 on Windows. Instead of only reading guidance, pi can run live commands against your `.kicad_pcb` and `.kicad_sch` files:

- Inspect a board (layers, footprints, nets, dimensions)
- Create a new board
- Import a netlist from Eeschema
- Place footprints at exact coordinates
- Add copper tracks and vias
- Set design rules (trace width, clearance, via size)
- Run DRC and get violations
- Export Gerbers, drill files, and BOM

### Prerequisites

- KiCad 7, 8, or 10 installed on Windows (confirmed on KiCad 10.0)
- The KiCad `pcbnew` Python module importable (it ships with KiCad's Python)
- Install the MCP package into KiCad's Python:

```
"C:/Program Files/KiCad/10.0/bin/python.exe" -m pip install mcp
```

### Run the MCP server

From the skill folder:

```
"C:/Program Files/KiCad/10.0/bin/python.exe" kicad-mcp-server.py
```

The server speaks stdio and exposes these tools:

| Tool | What it does |
|------|-------------|
| `kicad_board_info` | Inspect layers, footprints, nets, board dimensions |
| `kicad_create_board` | Create a new empty `.kicad_pcb` |
| `kicad_import_netlist` | Import a `.net` from Eeschema into a board |
| `kicad_place_footprint` | Place a library footprint at (x, y) on a layer |
| `kicad_add_track` | Add a copper track between two points on a net |
| `kicad_add_via` | Add a via on a net |
| `kicad_run_drc` | Run DRC, return violations or PASS |
| `kicad_export_gerbers` | Export Gerber files to a folder |
| `kicad_export_drill` | Export Excellon drill files |
| `kicad_export_bom` | Export BOM CSV from a schematic |
| `kicad_set_design_rules` | Set trace width, clearance, via size/drill |

### Connect pi to the MCP server

Register with pi's MCP client (global config):

```
pi mcp add kicad-pcb -- "C:/Program Files/KiCad/10.0/bin/python.exe" "C:/path/to/kicad-pcb/kicad-mcp-server.py"
```

Verify it's connected:

```
pi mcp list
```

You should see `kicad-pcb` listed with its 11 tools.

Once connected, you can ask pi directly:

> "Create a new board at `project.kicad_pcb`, import the netlist, place U1 at (50, 50), add a 0.2mm track from U1 pin 1 to C1 pad 1 on net `VCC`, run DRC, and export Gerbers to `output/`."

### Example end-to-end workflow via MCP

1. `kicad_create_board` → empty `project.kicad_pcb`
2. `kicad_import_netlist` → bring in the Eeschema netlist
3. `kicad_board_info` → verify footprints and nets loaded
4. `kicad_place_footprint` × N → position each part
5. `kicad_add_track` / `kicad_add_via` → route critical nets
6. `kicad_set_design_rules` → set your fab's trace/space/via
7. `kicad_run_drc` → fix any violations, repeat until PASS
8. `kicad_export_gerbers` + `kicad_export_drill` → manufacturing files
9. `kicad_export_bom` → parts list for ordering

Then run the pre-order checklist in this skill before placing the fab order.

---

## Example: creating a board programmatically

The file `examples/create_basic_board.py` shows how to build a board from scratch using KiCad's Python API (the same API the MCP server wraps). It creates a 50×40 mm 2-layer board with:

- J1: 2-pin through-hole header at (15, 20)
- R1: resistor at (30, 20)
- D1: LED at (30, 10)
- Tracks: VCC → R1 → LED1, LED cathode → via → GND, J1 pin2 → via → GND
- Vias: 2 GND vias

Run it:

```
"C:/Program Files/KiCad/10.0/bin/python.exe" examples/create_basic_board.py
```

This produces `basic_board.kicad_pcb` which you can open in KiCad to refine interactively.

### KiCad 10.0 Python API notes (learned the hard way)

If you write your own Python automation against `pcbnew`, keep these KiCad 10.0-specific details in mind:

| Task | Correct API | Common mistake |
|------|------------|----------------|
| Position point | `pcbnew.VECTOR2I_MM(x, y)` | `pcbnew.wxPoint(x, y)` — wrong type |
| Pad creation | `pcbnew.PAD(module)` | `pcbnew.D_PAD(module)` — doesn't exist |
| Pad size | `pad.SetSize(pcbnew.VECTOR2I(w_nm, h_nm))` | `pad.SetSize(wxSize(...))` — wrong type |
| Pad drill | `pad.SetDrillSize(pcbnew.VECTOR2I(d_nm, d_nm))` | `pad.SetDrill(nm)` — doesn't exist |
| Pad layer | `pad.SetLayer(pcbnew.F_Cu)` | often forgotten, pads land on wrong copper |
| Board connectivity | `board.BuildConnectivity()` | `board.BuildReconnectivityMap()` — doesn't exist |
| Design rules | `design.m_TrackMinWidth = nm` | `design.SetTraceMinWidth(...)` — doesn't exist |
| DRC | `pcbnew.WriteDRCReport(board, file, units, all)` | `pcbnew.DRC(board)` — doesn't exist |

Always set `pad.SetLayer()` explicitly — if you don't, SMD pads may default to `B.Cu` and cause shorting / solder mask bridge DRC errors.

### Boards made programmatically need DRC cleanup

A board created purely through `pcbnew` will almost always have DRC violations on first save. Common ones:

- **Shorting items / solder mask bridge** — pads from different nets too close; fix spacing or check pad layers.
- **Track dangling** — track endpoints not centered on pads; nudge endpoints in KiCad interactively.
- **Via dangling** — via not connected on both layers; add a track on the back layer or move the via.
- **Copper edge clearance** — pads/tracks within 0.5 mm of `Edge.Cuts`; move components inward.
- **Unconnected pads** — pad not linked to a track/via; route the missing connection.

Open the board in KiCad, run **Inspect > Design Rules Checker**, and fix each violation interactively before ordering.

---

## Installing this skill

This is a pi skill. Install with:

```
npx skills add lettermantest/kicad-pcb
```

Or clone this repo and point pi at the local folder:

```
pi skills add /path/to/kicad-pcb
```

---

## Contributing

Fork the repo, add your KiCad templates, footprint libraries, or fab-specific design rules, and open a pull request. The more fab houses and part libraries covered, the better this skill gets.