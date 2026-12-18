"""Write the Claude plugin's reference tables from TAE Control's own data, so
they always match the app. Usage (repo root): python3 tools/gen_claude_refs.py"""
import json
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from taecontrol import editor_spec as spec, protocol as pr  # noqa: E402

skills = root / "claude-plugin" / "tae-control" / "skills"


def describe(kind, p, extra):
    if kind == "switch":
        a, b = extra or ("Off", "On")
        return f"0 = {a}, 1 = {b}"
    if kind == "choice":
        opts = extra
        if len(opts) > 40:
            return f"{opts[0][0]} = {opts[0][1]} … {opts[-1][0]} = {opts[-1][1]}"
        return "; ".join(f"{v} = {l}" for v, l in opts)
    fmt = extra
    lo, hi = p.lo, p.hi
    if fmt:
        return f"{lo}–{hi} (shown {fmt(lo)} to {fmt(hi)})"
    return f"{lo}–{hi}"


def table(pages, params, title):
    out = [f"# {title}", "",
           "Values are the numbers the unit stores. `id` is the parameter id used by the",
           "TAE Control app; `plugin` is the CLAP/VST3 parameter (blank if not automatable).", ""]
    from_rust = {}
    rs = (root / "plugin/tae-core/src/controls.rs").read_text()
    import re
    for key, param in re.findall(r'c\("(\w+)", "([\w.]+)"', rs):
        from_rust[param] = key
    for page, groups in pages:
        out.append(f"## {page.replace('&&', '&')}")
        for gname, controls in groups:
            out += ["", f"### {gname}", "", "| Setting | id | plugin | Values |", "|---|---|---|---|"]
            for kind, pid, label, extra in controls:
                p = params[pid]
                out.append(f"| {label} | `{pid}` | {('`' + from_rust[pid] + '`') if pid in from_rust else ''} | "
                           f"{describe(kind, p, extra)} |")
        out.append("")
    return "\n".join(out)


(skills / "tae-rig-builder/references/rig-parameters.md").write_text(
    table(spec.RIG_PAGES, pr.RIG, "Rig parameters (per rig)") + "\n\n" +
    "Delay time: 1–2000 = milliseconds; 2001–2018 = note values " + ", ".join(spec.NOTES) + ".\n")
(skills / "tae-rig-builder/references/unit-setup.md").write_text(
    table(spec.SYSTEM_PAGES, pr.SYSTEM, "Unit settings (whole unit)"))
cat = json.loads((root / "catalog/ir-packs.json").read_text())
lines = ["# Free IR packs (TAE Control's list)", "",
         f"Copied from catalog/ir-packs.json ({cat['updated']}). The live list is",
         "https://raw.githubusercontent.com/anotherwildo/tae-control/main/catalog/ir-packs.json", ""]
for p in cat["packs"]:
    lines += [f"## {p['name']} ({p['maker']})", f"- For: {p['instrument']}", f"- Cabinets: {p['cabs']}",
              f"- Page: {p['url']}", f"- Notes: {p['notes']}", ""]
(skills / "tae-find-irs/references/free-packs.md").write_text("\n".join(lines))
print("ok")
