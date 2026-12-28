"""Create model-space DXF from a small JSON drawing plan, or inspect existing DXF."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import ezdxf
from ezdxf import units, zoom

def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"expected finite number: {x!r}")
    return x

def point(p):
    x, y = p
    return number(x), number(y)

def build(plan):
    if set(plan) != {"units", "entities"} or plan["units"] != "mm" or not plan["entities"]:
        raise ValueError("expected units=mm and non-empty entities")
    doc = ezdxf.new("R2010", setup=True, units=units.MM)
    style = doc.dimstyles.get("EZDXF").dxf
    style.dimlfac = 1
    style.dimscale = 14
    style.dimblk = ""
    style.dimtxsty = "OpenSans"
    style.dimdec = 4
    space = doc.modelspace()
    for i, row in enumerate(plan["entities"], 1):
        try:
            op, layer, *args = row
            if not isinstance(layer, str) or not layer.strip():
                raise ValueError("missing layer")
            if layer not in doc.layers:
                doc.layers.add(layer)
            attr = {"layer": layer}
            if op in ("path", "loop"):
                pts = [point(v) for v in args]
                closed = op == "loop"
                if len(set(pts)) < (3 if closed else 2):
                    raise ValueError("too few distinct vertices")
                if any(a == b for a, b in zip(pts, pts[1:] + pts[:int(closed)])):
                    raise ValueError("zero-length edge, omit repeated closing vertex")
                space.add_lwpolyline(pts, close=closed, dxfattribs=attr)
            elif op in ("circle", "arc"):
                if len(args) != (2 if op == "circle" else 4):
                    raise ValueError("expected center, radius and (for arc) two angles")
                center, radius = point(args[0]), number(args[1])
                if radius <= 0:
                    raise ValueError("radius must be positive")
                if op == "circle":
                    space.add_circle(center, radius, dxfattribs=attr)
                else:
                    start, end = map(number, args[2:])
                    if (end - start) % 360 == 0:
                        raise ValueError("ambiguous arc sweep")
                    space.add_arc(center, radius, start, end, dxfattribs=attr)
            elif op in ("dimX", "dimY"):
                a, b, base = map(point, args)
                axis = int(op == "dimY")
                if a[axis] == b[axis]:
                    raise ValueError("zero dimension")
                space.add_linear_dim(base=base, p1=a, p2=b, angle=90 * axis,
                                     dimstyle="EZDXF", dxfattribs=attr).render()
            else:
                raise ValueError(f"unknown operation {op!r}")
        except (ValueError, TypeError, IndexError) as ex:
            raise ValueError(f"entity {i}: {ex}") from ex
    zoom.extents(space, factor=1.15)
    return doc

def summary(doc):
    m = doc.modelspace()
    return dict(insunits=doc.units, types=dict(Counter(e.dxftype() for e in m)),
                layers=dict(Counter(e.dxf.layer for e in m)),
                circles=[[*list(e.dxf.center)[:2], e.dxf.radius] for e in m.query("CIRCLE")],
                linear_dims=[round(e.get_measurement(), 6) for e in m.query("DIMENSION")
                             if e.dimtype in (0, 1)])

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="plan.json to draw or existing .dxf to inspect")
    cli.add_argument("output", type=Path, nargs="?", help="new DXF for JSON input only")
    cli.add_argument("--svg", type=Path, help="new model-space preview")
    args = cli.parse_args()
    create = args.source.suffix.lower() == ".json"
    if create:
        if not args.output or args.output.suffix.lower() != ".dxf":
            cli.error("provide a new .dxf output")
    elif args.source.suffix.lower() != ".dxf" or args.output:
        cli.error("use plan.json new.dxf or existing.dxf")
    if args.svg and (args.svg.suffix.lower() != ".svg" or args.svg.exists()):
        cli.error("choose a new .svg file")
    if create:
        model = build(json.loads(args.source.read_text(encoding="utf-8-sig")))
        expected = summary(model)
        with args.output.open("xt", encoding="utf-8") as fp:
            model.write(fp)
    doc = ezdxf.readfile(args.output if create else args.source)
    report = summary(doc)
    audit = doc.audit()
    report["errors"], report["fixes"] = len(audit.errors), len(audit.fixes)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    if audit.errors or audit.fixes or (create and expected != summary(doc)):
        raise ValueError("review required: audit issues or different read-back")
    if args.svg:
        from ezdxf.addons.drawing import Frontend, RenderContext, svg, layout
        backend = svg.SVGBackend()
        Frontend(RenderContext(doc), backend).draw_layout(doc.modelspace())
        page = layout.Page(180, 105, margins=layout.Margins.all(7))
        # Expand the generated classes for SVG viewers without CSS support.
        from xml.etree import ElementTree as ET
        import re
        ET.register_namespace("", "http://www.w3.org/2000/svg")
        root = ET.fromstring(backend.get_string(page))
        rules = {}
        for style in root.findall(".//{*}style"):
            for name, body in re.findall(r"\.([\w-]+)\s*\{([^}]+)\}", style.text or ""):
                rules[name] = dict(s.strip().split(": ", 1) for s in body.split(";") if ": " in s)
        for element in root.iter():
            for name in element.get("class", "").split():
                for k, v in rules.get(name, {}).items():
                    if not (k == "stroke-width" and v == "none"):
                        element.set(k, v)
        content = ET.tostring(root, encoding="unicode")
        with args.svg.open("xt", encoding="utf-8") as fp:
            fp.write(content)

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, ezdxf.DXFError) as exc:
        sys.exit(f"cad: {exc}")
