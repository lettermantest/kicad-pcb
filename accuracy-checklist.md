# KiCad PCB Accuracy Checklist

Quick reference. Run through this before ordering any board.

## Schematic (Eeschema)
- [] ERC run, zero unresolved errors
- [ ] Every part has a Reference, Value, and Footprint assigned
- [ ] Footprint field matches the exact part you will buy
- [ ] No floating pins (unused inputs tied per datasheet)
- [ ] Net labels used instead of long crossing wires
- [ ] Annotated (R1, C1, U1… sequential)

## Footprints
- [ ] Every footprint checked against datasheet **land pattern** (not body size)
- [ ] Pad count, pitch, width, length all match
- [ ] Pad-to-pad gap >= fab minimum
- [ ] Pin 1 marker correct
- [ ] Courtyard and silkscreen present
- [ ] 3D model aligns (if used)

## Board (PCBnew)
- [ ] Netlist imported from clean schematic
- [ ] Board setup: layers, design rules, vias match fab house
- [ ] Connectors placed first, then power, then MCU, then decoupling caps
- [ ] Decoupling caps next to power pins
- [ ] Traces routed: power wide/short, signals clean, differential pairs matched
- [ ] Zones/pours assigned to correct nets with via stitching

## DRC
- [ ] DRC run, zero errors
- [ ] Re-run after every change

## Manufacturing output
- [ ] Gerbers plotted: F.Cu, B.Cu, F.SilkS, B.SilkS, F.Mask, B.Mask, F.Paste, B.Paste, Edge.Cuts
- [ ] Edge.Cuts is a closed board outline
- [ ] Drill files generated (Excellon)
- [ ] BOM generated with Reference, Value, Footprint, Qty
- [ ] 3D preview: no collisions

## Final gate
- [ ] ERC clean
- [ ] DRC clean
- [ ] Footprints verified
- [ ] Gerbers + drills generated and inspected
- [ ] BOM complete
- [ ] Design rules match fab house

**If any box is unchecked, do not order.**