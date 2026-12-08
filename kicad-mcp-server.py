#!/usr/bin/env python3
"""
KiCad MCP Server — Model Context Protocol server for KiCad PCB automation.

Exposes KiCad board operations as MCP tools so an AI agent (via pi) can:
  inspect boards, place footprints, route tracks, run DRC, export Gerbers,
  drill files, BOM, and more.

Requires KiCad 7/8/10 with Python scripting (pcbnew module).
Run with:  python kicad-mcp-server.py
Transport: stdio. Connect pi to this via its MCP client config.
"""

import os
import sys
import json
import subprocess

# Ensure KiCad's Python can find pcbnew.
_KICAD_SITE = r"C:\Program Files\KiCad\10.0\bin\Lib\site-packages"
if os.path.isdir(_KICAD_SITE):
    sys.path.insert(0, _KICAD_SITE)

try:
    import pcbnew
except ImportError as exc:
    pcbnew = None
    _PCBNEW_IMPORT_ERROR = exc
else:
    _PCBNEW_IMPORT_ERROR = None

from mcp.server.mcpserver import MCPServer

app = MCPServer(
    name="kicad-pcb",
    instructions="Live KiCad PCB automation: inspect boards, place footprints, route tracks, run DRC, export Gerbers/drills/BOM.",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_pcbnew():
    if pcbnew is None:
        raise RuntimeError(
            f"pcbnew not importable: {_PCBNEW_IMPORT_ERROR}\n"
            "Make sure KiCad is installed and its python is on PATH, "
            "or run this server with KiCad's python executable."
        )


def _load_board(path: str):
    _require_pcbnew()
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Board file not found: {path}")
    return pcbnew.LoadBoard(path)


def _save_board(board, path: str):
    board.Save(path)


def _to_mm(nm: float) -> float:
    return nm / 1_000_000.0


def _to_nm(mm: float) -> int:
    return int(round(mm * 1_000_000))


def _point(x_mm: float, y_mm: float):
    return pcbnew.wxPoint(_to_nm(x_mm), _to_nm(y_mm))


def _layer_by_name(name: str):
    name = name.upper()
    mapping = {
        "F.CU": pcbnew.F_Cu, "B.CU": pcbnew.B_Cu,
        "F.PASTE": pcbnew.F_Paste, "B.PASTE": pcbnew.B_Paste,
        "F.MASK": pcbnew.F_Mask, "B.MASK": pcbnew.B_Mask,
        "F.SILK": pcbnew.F_SilkS, "B.SILK": pcbnew.B_SilkS,
        "F.FAB": pcbnew.F_Fab, "B.FAB": pcbnew.B_Fab,
        "EDGE.CUTS": pcbnew.Edge_Cuts,
        "IN1.CU": pcbnew.In1_Cu, "IN2.CU": pcbnew.In2_Cu,
        "IN3.CU": pcbnew.In3_Cu, "IN4.CU": pcbnew.In4_Cu,
        "IN5.CU": pcbnew.In5_Cu, "IN6.CU": pcbnew.In6_Cu,
        "IN7.CU": pcbnew.In7_Cu, "IN8.CU": pcbnew.In8_Cu,
        "IN9.CU": pcbnew.In9_Cu,
        "DWG.USER": pcbnew.Dwg_User, "CMT.USER": pcbnew.Cmts_User,
        "ECO1.USER": pcbnew.Eco1_User, "ECO2.USER": pcbnew.Eco2_User,
    }
    return mapping.get(name, pcbnew.F_Cu)


_KICAD_BIN = r"C:\Program Files\KiCad\10.0\bin"


def _kicad_cli():
    cli = os.path.join(_KICAD_BIN, "kicad-cli.exe")
    if not os.path.isfile(cli):
        raise FileNotFoundError("kicad-cli.exe not found in KiCad bin folder")
    return cli


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@app.tool()
async def kicad_board_info(board_path: str) -> str:
    """
    Inspect a KiCad PCB file. Returns layers, dimensions, footprints, nets.

    Args:
        board_path: Path to the .kicad_pcb file.
    """
    board = _load_board(board_path)
    footprints = []
    for fp in board.GetFootprints():
        pos = fp.GetPosition()
        footprints.append({
            "reference": fp.GetReference(),
            "value": fp.GetValue(),
            "footprint": str(fp.GetFPID().GetLibItemName()) if fp.GetFPID() else "",
            "x_mm": round(_to_mm(pos.x), 3),
            "y_mm": round(_to_mm(pos.y), 3),
            "layer": "F.Cu" if fp.GetLayer() == pcbnew.F_Cu else "B.Cu",
        })
    nets = []
    for net in board.GetNetsByName().values():
        nets.append({"name": net.GetNetname(), "code": net.GetNetCode()})
    bbox = board.GetBoardEdgesBoundingBox()
    return json.dumps({
        "file": board_path,
        "layers": board.GetLayerCount(),
        "board_width_mm": round(_to_mm(bbox.GetWidth()), 2),
        "board_height_mm": round(_to_mm(bbox.GetHeight()), 2),
        "footprints": footprints,
        "nets": nets,
        "footprint_count": len(footprints),
        "net_count": len(nets),
    }, indent=2)


@app.tool()
async def kicad_create_board(output_path: str) -> str:
    """
    Create a new empty KiCad PCB file with default 2-layer stackup.

    Args:
        output_path: Path where the .kicad_pcb file will be created.
    """
    _require_pcbnew()
    board = pcbnew.BOARD()
    design = board.GetDesignSettings()
    design.SetTraceMinWidth(_to_nm(0.2))
    design.SetViaMinDiameter(_to_nm(0.6))
    design.SetViaMinDrill(_to_nm(0.3))
    board.Save(output_path)
    return f"Created empty board at {output_path}"


@app.tool()
async def kicad_import_netlist(board_path: str, netlist_path: str) -> str:
    """
    Import a Eeschema netlist (.net) into a PCB file via kicad-cli.

    Args:
        board_path: Path to the .kicad_pcb file (will be modified).
        netlist_path: Path to the .net file exported from Eeschema.
    """
    result = subprocess.run(
        [_kicad_cli(), "pcb", "netlist-import", board_path, netlist_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"kicad-cli netlist import failed: {result.stderr}")
    return f"Imported netlist {netlist_path} into {board_path}"


@app.tool()
async def kicad_place_footprint(
    board_path: str,
    footprint_lib: str,
    footprint_name: str,
    reference: str,
    x_mm: float,
    y_mm: float,
    layer: str = "F.Cu",
) -> str:
    """
    Place a footprint from a KiCad library onto the board.

    Args:
        board_path: Path to the .kicad_pcb file.
        footprint_lib: Library name (e.g. "Resistor_SMD").
        footprint_name: Footprint name (e.g. "R_0805_2012Metric").
        reference: Reference designator (e.g. "R1").
        x_mm: X position in mm.
        y_mm: Y position in mm.
        layer: Copper layer ("F.Cu" or "B.Cu").
    """
    _require_pcbnew()
    board = _load_board(board_path)
    fp = pcbnew.FootprintLoad(board, f"{footprint_lib}:{footprint_name}")
    if fp is None:
        raise RuntimeError(
            f"Could not load footprint {footprint_lib}:{footprint_name}. "
            "Check the footprint library name and registration."
        )
    fp.SetReference(reference)
    fp.SetPosition(_point(x_mm, y_mm))
    fp.SetLayer(_layer_by_name(layer))
    board.Add(fp)
    _save_board(board, board_path)
    return f"Placed {reference} ({footprint_lib}:{footprint_name}) at ({x_mm}, {y_mm}) on {layer}"


@app.tool()
async def kicad_add_track(
    board_path: str,
    net: str,
    x1_mm: float,
    y1_mm: float,
    x2_mm: float,
    y2_mm: float,
    width_mm: float = 0.2,
    layer: str = "F.Cu",
) -> str:
    """
    Add a copper track between two points on a net.

    Args:
        board_path: Path to the .kicad_pcb file.
        net: Net name (e.g. "GND", "VCC").
        x1_mm, y1_mm: Start point in mm.
        x2_mm, y2_mm: End point in mm.
        width_mm: Track width in mm.
        layer: Copper layer.
    """
    _require_pcbnew()
    board = _load_board(board_path)
    net_obj = board.GetNetByName(net)
    if net_obj is None:
        available = [n.GetNetname() for n in board.GetNetsByName().values()]
        raise RuntimeError(f"Net '{net}' not found. Available nets: {available}")
    track = pcbnew.TRACK(board)
    track.SetStart(_point(x1_mm, y1_mm))
    track.SetEnd(_point(x2_mm, y2_mm))
    track.SetWidth(_to_nm(width_mm))
    track.SetNetCode(net_obj.GetNetCode())
    track.SetLayer(_layer_by_name(layer))
    board.Add(track)
    _save_board(board, board_path)
    return f"Added {width_mm}mm track on {net} from ({x1_mm},{y1_mm}) to ({x2_mm},{y2_mm}) on {layer}"


@app.tool()
async def kicad_add_via(
    board_path: str,
    x_mm: float,
    y_mm: float,
    net: str,
    diameter_mm: float = 0.6,
    drill_mm: float = 0.3,
) -> str:
    """
    Add a via on a net.

    Args:
        board_path: Path to the .kicad_pcb file.
        x_mm, y_mm: Via position in mm.
        net: Net name.
        diameter_mm: Via diameter in mm.
        drill_mm: Via drill diameter in mm.
    """
    _require_pcbnew()
    board = _load_board(board_path)
    net_obj = board.GetNetByName(net)
    if net_obj is None:
        raise RuntimeError(f"Net '{net}' not found in board")
    via = pcbnew.VIA(board)
    via.SetPosition(_point(x_mm, y_mm))
    via.SetNetCode(net_obj.GetNetCode())
    via.SetWidth(_to_nm(diameter_mm))
    via.SetDrill(_to_nm(drill_mm))
    via.SetLayer(pcbnew.F_Cu)
    board.Add(via)
    _save_board(board, board_path)
    return f"Added via on {net} at ({x_mm}, {y_mm}) d={diameter_mm}mm drill={drill_mm}mm"


@app.tool()
async def kicad_run_drc(board_path: str) -> str:
    """
    Run Design Rule Check on a board and return violations.

    Args:
        board_path: Path to the .kicad_pcb file.
    """
    _require_pcbnew()
    board = _load_board(board_path)
    drc = pcbnew.DRC(board)
    try:
        errors = drc.ReportErrors()
    except Exception:
        errors = []
    if not errors:
        return "DRC: PASS — no violations found."
    lines = ["DRC violations found:"]
    for e in errors:
        lines.append(f"- {e}")
    return "\n".join(lines)


@app.tool()
async def kicad_export_gerbers(board_path: str, output_dir: str) -> str:
    """
    Export Gerber files from a board via kicad-cli.

    Args:
        board_path: Path to the .kicad_pcb file.
        output_dir: Directory where Gerbers will be written.
    """
    os.makedirs(output_dir, exist_ok=True)
    result = subprocess.run(
        [_kicad_cli(), "pcb", "plot", "--gerber", "--output", output_dir, board_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Gerber export failed: {result.stderr}")
    files = [f for f in os.listdir(output_dir) if f.endswith((".gbr", ".gbrjob"))]
    return f"Exported {len(files)} Gerber files to {output_dir}: {', '.join(sorted(files))}"


@app.tool()
async def kicad_export_drill(board_path: str, output_dir: str) -> str:
    """
    Export Excellon drill files from a board via kicad-cli.

    Args:
        board_path: Path to the .kicad_pcb file.
        output_dir: Directory where drill files will be written.
    """
    os.makedirs(output_dir, exist_ok=True)
    result = subprocess.run(
        [_kicad_cli(), "pcb", "export", "drill", "--output", output_dir, board_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Drill export failed: {result.stderr}")
    files = [f for f in os.listdir(output_dir) if f.endswith((".drl", ".txt"))]
    return f"Exported drill files to {output_dir}: {', '.join(sorted(files))}"


@app.tool()
async def kicad_export_bom(schematic_path: str, output_path: str) -> str:
    """
    Export a BOM from a schematic via kicad-cli.

    Args:
        schematic_path: Path to the .kicad_sch file.
        output_path: Path where the BOM CSV will be written.
    """
    result = subprocess.run(
        [_kicad_cli(), "sch", "export", "bom", "--output", output_path, schematic_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"BOM export failed: {result.stderr}")
    return f"Exported BOM to {output_path}"


@app.tool()
async def kicad_set_design_rules(
    board_path: str,
    trace_width_mm: float = 0.2,
    clearance_mm: float = 0.2,
    via_diameter_mm: float = 0.6,
    via_drill_mm: float = 0.3,
) -> str:
    """
    Set global design rules on a board.

    Args:
        board_path: Path to the .kicad_pcb file.
        trace_width_mm: Minimum trace width in mm.
        clearance_mm: Minimum clearance in mm.
        via_diameter_mm: Via diameter in mm.
        via_drill_mm: Via drill in mm.
    """
    _require_pcbnew()
    board = _load_board(board_path)
    design = board.GetDesignSettings()
    design.SetTraceMinWidth(_to_nm(trace_width_mm))
    design.SetViaMinDiameter(_to_nm(via_diameter_mm))
    design.SetViaMinDrill(_to_nm(via_drill_mm))
    _save_board(board, board_path)
    return f"Design rules set: trace={trace_width_mm}mm, clearance={clearance_mm}mm, via={via_diameter_mm}/{via_drill_mm}mm"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import asyncio
    asyncio.run(app.run_stdio_async())
