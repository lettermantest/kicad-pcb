#!/usr/bin/env python3
"""
Create a basic KiCad PCB board using pcbnew Python API.

Creates a simple LED + resistor board on a 50x40mm 2-layer board:
  J1 (2-pin header) -> R1 (resistor) -> D1 (LED) -> GND via

Run with KiCad's Python:
  "C:/Program Files/KiCad/10.0/bin/python.exe" create_basic_board.py
"""

import os
import sys

KICAD_SITE = r"C:\Program Files\KiCad\10.0\bin\Lib\site-packages"
if os.path.isdir(KICAD_SITE):
    sys.path.insert(0, KICAD_SITE)

import pcbnew

BOARD_PATH = r"C:/Users/omer/Downloads/finetuned model/basic_board.kicad_pcb"


def to_nm(mm):
    return int(round(mm * 1_000_000.0))


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I_MM(x_mm, y_mm)


def create_pad(module, pad_name, net_code, x_mm, y_mm,
               w_mm=1.0, h_mm=1.0, drill_mm=0.5, smd=True,
               layer=pcbnew.F_Cu):
    """Create a pad on a footprint module."""
    pad = pcbnew.PAD(module)
    pad.SetName(pad_name)
    pad.SetPosition(point(x_mm, y_mm))
    pad.SetSize(pcbnew.VECTOR2I(to_nm(w_mm), to_nm(h_mm)))
    if drill_mm > 0:
        pad.SetDrillSize(pcbnew.VECTOR2I(to_nm(drill_mm), to_nm(drill_mm)))
    pad.SetNetCode(net_code)
    pad.SetLayer(layer)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD if smd else pcbnew.PAD_ATTRIB_PTH)
    module.Add(pad)
    return pad


def create_footprint(board, ref, x_mm, y_mm, pads_info, layer=pcbnew.F_Cu):
    """Create a footprint (module) with pads at given position.

    pads_info entries: (pad_name, net_code, px, py, w, h, drill, smd)
    """
    mod = pcbnew.FOOTPRINT(board)
    mod.SetReference(ref)
    mod.SetPosition(point(x_mm, y_mm))
    mod.SetLayer(layer)

    for pad_info in pads_info:
        pad_name, net_code, px, py, w, h, drill, smd = pad_info
        create_pad(mod, pad_name, net_code, px, py, w, h, drill, smd, layer)

    board.Add(mod)
    return mod


def add_track(board, net_code, x1_mm, y1_mm, x2_mm, y2_mm,
              width_mm=0.25, layer=pcbnew.F_Cu):
    """Add a copper track between two points on a net."""
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(x1_mm, y1_mm))
    track.SetEnd(point(x2_mm, y2_mm))
    track.SetWidth(to_nm(width_mm))
    track.SetNetCode(net_code)
    track.SetLayer(layer)
    board.Add(track)
    return track


def add_via(board, net_code, x_mm, y_mm, diameter_mm=0.6, drill_mm=0.3):
    """Add a via on a net."""
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(x_mm, y_mm))
    via.SetNetCode(net_code)
    via.SetWidth(to_nm(diameter_mm))
    via.SetDrill(to_nm(drill_mm))
    via.SetLayer(pcbnew.F_Cu)
    board.Add(via)
    return via


def add_edge_cut(board, x1_mm, y1_mm, x2_mm, y2_mm):
    """Add a board edge cut segment."""
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_SEGMENT)
    edge.SetStart(point(x1_mm, y1_mm))
    edge.SetEnd(point(x2_mm, y2_mm))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(to_nm(0.1))
    board.Add(edge)


def main():
    # --- Create a new board ---
    board = pcbnew.BOARD()

    # --- Design rules ---
    design = board.GetDesignSettings()
    design.m_TrackMinWidth = to_nm(0.2)    # 0.2 mm min trace width
    design.m_ViasMinSize = to_nm(0.6)      # 0.6 mm via diameter
    design.m_ViasMinDrill = to_nm(0.3)     # 0.3 mm via drill
    design.m_MinClearance = to_nm(0.2)     # 0.2 mm min clearance

    # --- Create nets ---
    net_vcc = pcbnew.NETINFO_ITEM(board, "VCC")
    net_led = pcbnew.NETINFO_ITEM(board, "LED1")
    net_gnd = pcbnew.NETINFO_ITEM(board, "GND")
    board.Add(net_vcc)
    board.Add(net_led)
    board.Add(net_gnd)

    # --- Board outline: 50mm x 40mm rectangle ---
    add_edge_cut(board, 0, 0, 50, 0)
    add_edge_cut(board, 50, 0, 50, 40)
    add_edge_cut(board, 50, 40, 0, 40)
    add_edge_cut(board, 0, 40, 0, 0)

    # --- Footprint J1: 2-pin header at (15, 20) ---
    # Through-hole pins, 2.54mm apart
    j1 = create_footprint(board, "J1", 15, 20, [
        ("1", net_vcc.GetNetCode(), 0, 1.27, 1.6, 1.6, 0.8, False),
        ("2", net_gnd.GetNetCode(), 0, -1.27, 1.6, 1.6, 0.8, False),
    ], layer=pcbnew.F_Cu)

    # --- Footprint R1: resistor at (30, 20) ---
    # SMD pads, 4mm apart
    r1 = create_footprint(board, "R1", 30, 20, [
        ("1", net_vcc.GetNetCode(), -2.0, 0, 1.2, 0.8, 0, True),
        ("2", net_led.GetNetCode(), 2.0, 0, 1.2, 0.8, 0, True),
    ], layer=pcbnew.F_Cu)

    # --- Footprint D1: LED at (30, 10) ---
    # SMD pads, 4mm apart
    d1 = create_footprint(board, "D1", 30, 10, [
        ("1", net_led.GetNetCode(), -2.0, 0, 1.2, 0.8, 0, True),
        ("2", net_gnd.GetNetCode(), 2.0, 0, 1.2, 0.8, 0, True),
    ], layer=pcbnew.F_Cu)

    # --- Build connectivity ---
    board.BuildConnectivity()

    # --- Add tracks ---
    # J1 pin1 (VCC) at board (15, 21.27) -> R1 pad1 at (28, 20)
    add_track(board, net_vcc.GetNetCode(), 15, 21.27, 28, 20, width_mm=0.25)

    # R1 pad2 (LED1) at (32, 20) -> D1 pad1 at (28, 10)
    add_track(board, net_led.GetNetCode(), 32, 20, 28, 10, width_mm=0.25)

    # D1 pad2 (GND) at (32, 10) -> via at (37, 10)
    add_track(board, net_gnd.GetNetCode(), 32, 10, 37, 10, width_mm=0.25)
    add_via(board, net_gnd.GetNetCode(), 37, 10)

    # J1 pin2 (GND) at (15, 18.73) -> via at (8, 18.73)
    add_track(board, net_gnd.GetNetCode(), 15, 18.73, 8, 18.73, width_mm=0.25)
    add_via(board, net_gnd.GetNetCode(), 8, 18.73)

    # --- Save board ---
    board.Save(BOARD_PATH)
    print(f"\nBoard saved to: {BOARD_PATH}")

    # --- Summary ---
    n_footprints = len(list(board.GetFootprints()))
    n_tracks = len(list(board.GetTracks()))
    n_nets = len(list(board.GetNetsByName().values()))

    print("\n=== Board Summary ===")
    print(f"File: {BOARD_PATH}")
    print(f"Size: 50mm x 40mm, 2-layer")
    print(f"Footprints: {n_footprints} (J1, R1, D1)")
    print(f"Nets: {n_nets} (VCC, LED1, GND)")
    print(f"Tracks: {n_tracks}")
    print(f"Vias: 2 (GND connections)")
    print("\nCircuit: J1 pin1 (VCC) -> R1 -> D1 anode")
    print("         D1 cathode -> via -> GND")
    print("         J1 pin2 (GND) -> via -> GND")


if __name__ == "__main__":
    main()
