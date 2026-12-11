"""Command line front end.

    python -m skyrim_toolkit.cli anims --match wave
    python -m skyrim_toolkit.cli meshes --match wench
    python -m skyrim_toolkit.cli extract "meshes\\clothes\\wench\\wenchoutfitf_1.nif"
    python -m skyrim_toolkit.cli prepare examples/character.json
    python -m skyrim_toolkit.cli build examples/character.json

`anims`, `meshes`, `extract` and `prepare` run in normal Python (they read the
archives). `build` launches Blender headless with the spec, because NIF/HKX import
needs `bpy`.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .config import Workspace, data_dir, workspace_from_spec
from .diagnosis import cause_of


# ---------------------------------------------------------------------- blender
def blender_exe(explicit=None):
    candidates = [explicit, os.environ.get("BLENDER"), shutil.which("blender")]
    candidates += sorted(glob.glob(
        r"C:\Users\*\AppData\Local\Programs\Blender\blender-*\blender.exe"), reverse=True)
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    raise SystemExit("Blender not found: pass --blender, set BLENDER, or install Blender")


def entry_script():
    return str(Path(__file__).resolve().parent / "blender_entry.py")


def run_blender(spec_path, blender=None, no_render=False, flags=()):
    spec_path = Path(spec_path).resolve()
    log_path = spec_path.with_suffix(".log")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if no_render:
        spec.setdefault("render", {})["frames"] = False
        effective = spec_path.with_name(spec_path.stem + ".effective.json")
        effective.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        spec_path = effective
    cmd = [blender_exe(blender), "--background", "--factory-startup",
           "--python", entry_script(), "--", str(spec_path), *flags]
    print("RUN", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace", bufsize=1)
        for line in proc.stdout:
            sys.stdout.write(line)
            log.write(line)
        proc.wait()
    print("LOG", log_path, "exit", proc.returncode)
    return proc.returncode


# ---------------------------------------------------------------------- helpers
def _archives(args):
    from .bsa import ArchiveSet
    return ArchiveSet(data=args.data, verbose=True)


def _workspace(args, spec_path=None, spec=None):
    if spec_path and spec is not None:
        return workspace_from_spec(spec_path, spec)
    return Workspace(args.workspace or (Path.cwd() / "work"))


# ---------------------------------------------------------------------- commands
def cmd_anims(args):
    archives = _archives(args)
    rows = archives.names(match=args.match or r"idle|wave|greet|salute|clap|hello|talk",
                          suffix=".hkx")
    for name in rows:
        print(name)
    print(f"{len(rows)} animation file(s)")
    return 0


def cmd_meshes(args):
    from . import assets
    workspace = _workspace(args)
    archives = _archives(args) if not args.no_archive else None
    rows = assets.catalog(workspace.assets, archives, match=args.match, limit=args.limit)
    for name, where, path in rows:
        print(f"{where:8s} {name}")
    print(f"{len(rows)} mesh file(s)")
    return 0


def cmd_extract(args):
    archives = _archives(args)
    workspace = _workspace(args)
    ok = 0
    for name in args.names:
        path = archives.extract(name, workspace.assets)
        print(("EXTRACTED " if path else "MISSING   ") + str(name),
              f"-> {path}" if path else "")
        ok += bool(path)
    print(f"{ok}/{len(args.names)} extracted into {workspace.assets}")
    return 0 if ok else 1


def cmd_prepare(args):
    from .bsa import ArchiveSet
    from .textures import TextureResolver
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    archives = ArchiveSet(data=args.data)
    resolver = TextureResolver(archives, workspace.assets)
    print("WORKSPACE", workspace)
    actors = spec.get("actors") or [spec]
    parts = [part for actor in actors for part in actor.get("parts", [])]
    total_missing = 0
    for part in parts:
        nif = workspace.asset(part["nif"])
        if not nif.exists():
            print(f"SKIP {part['name']}: {nif} does not exist")
            continue
        found, missing = resolver.ensure_for_nif(nif)
        total_missing += len(missing)
        print(f"{part['name']:8s} textures {len(found):2d} ok, {len(missing):2d} missing"
              + (f" e.g. {Path(missing[0]).name}" if missing else ""))
    rigs = list(dict.fromkeys(actor.get("rig") or spec["rig"] for actor in actors))
    for rig_name in rigs:
        rig = workspace.asset(rig_name)
        if rig.exists():
            found, missing = resolver.ensure_for_nif(rig)
            print(f"{'rig':8s} textures {len(found):2d} ok, {len(missing):2d} missing")
    for actor in actors:
        anim_spec = actor.get("animation")
        if not anim_spec:
            continue
        for key in ("hkx", "skeleton"):
            src = workspace.asset(anim_spec[key])
            if src.exists():
                print(f"anim {key:9s} ok {src}")
                continue
            virtual = f"meshes\\actors\\character\\animations\\{src.name}".lower()
            got = archives.extract(virtual, workspace.assets) or \
                archives.extract(f"meshes\\actors\\character\\character assets\\{src.name}",
                                 workspace.assets)
            print(("anim " + key + " extracted " if got else "anim " + key + " MISSING ")
                  + str(got or src))
    print("prepare done, unresolved textures:", total_missing)
    return 0


def cmd_build(args):
    code = run_blender(args.spec, blender=args.blender, no_render=args.no_render)
    if code == 0:
        spec_path = Path(args.spec).resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        workspace = workspace_from_spec(spec_path, spec)
        report_path = workspace.out / "report.json"
        if report_path.exists():
            issues = json.loads(report_path.read_text(encoding="utf-8")).get("issues")
            if issues is not None:
                _write_diagnosis_image(workspace, issues)
    return code


def cmd_report(args):
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    report = workspace.out / "report.json"
    if not report.exists():
        print("no report yet:", report)
        return 1
    print(report.read_text(encoding="utf-8"))
    return 0


def cmd_check(args):
    """Print what the last build measured as wrong (no Blender needed)."""
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    report_path = workspace.out / "report.json"
    if not report_path.exists():
        print("no report yet:", report_path, "- run `build` first")
        return 1
    report = json.loads(report_path.read_text(encoding="utf-8"))
    issues = report.get("issues")
    if issues is None:
        print("report has no health section - rebuild to measure it")
        return 1
    if not issues:
        print("HEALTH ok - no issues measured")
        return 0
    for issue in issues:
        extra = issue.get("groups") or issue.get("bones") or ""
        print(f"{issue['kind']:16s} {issue['mesh']:14s} {issue['detail']} {extra}")
        cause, check = cause_of(issue)
        print(f"{'':16s} {'':14s} cause: {cause}")
        print(f"{'':16s} {'':14s} check: {check}")
    print(f"{len(issues)} issue(s) measured - decide the repair per asset; "
          f"`inspect` re-measures the saved blend")
    _write_diagnosis_image(workspace, issues)
    return 0


def _write_diagnosis_image(workspace, issues):
    """Paint the issues onto the build's poster, if there is one."""
    from .diagnosis import annotate

    poster = workspace.out / "poster.png"
    if not poster.exists():
        print("image: no poster.png yet - run `build` (or `inspect`) to get one")
        return None
    out = workspace.out / "diagnosis.png"
    try:
        annotate(str(poster), issues, str(out))
    except ImportError:
        print("image: Pillow missing - pip install pillow for the annotated sheet")
        return None
    print("IMAGE", out)
    return out


def cmd_inspect(args):
    """Re-measure the saved blend inside Blender, then annotate the evidence image."""
    code = run_blender(args.spec, blender=args.blender, flags=("--inspect",))
    if code != 0:
        return code
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    workspace = workspace_from_spec(spec_path, spec)
    report_path = workspace.out / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        measured = (report.get("diagnosis") or {}).get("issues")
        if measured is not None:
            still = workspace.out / (report["diagnosis"].get("still")
                                     or "diagnosis_still.png")
            from .diagnosis import annotate
            out = workspace.out / "diagnosis.png"
            annotate(str(still if still.exists() else workspace.out / "poster.png"),
                     measured, str(out))
            print("IMAGE", out)
    return 0


def cmd_render(args):
    return run_blender(args.spec, blender=args.blender, flags=("--render",))


# ---------------------------------------------------------------------- main
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(prog="skyrim_toolkit",
                                     description="Extract, assemble and animate Skyrim assets")
    parser.add_argument("--data", default=None,
                        help=f"game Data folder (default {data_dir()})")
    parser.add_argument("--workspace", default=None,
                        help="workspace root for commands without a spec")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("anims", help="list animation HKX files in the archives")
    p.add_argument("--match", default=None, help="regex filter")
    p.set_defaults(func=cmd_anims)

    p = sub.add_parser("meshes", help="list mesh NIFs (workspace first, then archives)")
    p.add_argument("--match", default=None, help="regex filter")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--no-archive", action="store_true")
    p.set_defaults(func=cmd_meshes)

    p = sub.add_parser("extract", help="copy files out of the archives")
    p.add_argument("names", nargs="+")
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser("prepare", help="resolve every texture and animation a spec needs")
    p.add_argument("spec")
    p.set_defaults(func=cmd_prepare)

    p = sub.add_parser("build", help="run a spec in Blender (assemble, animate, render, export)")
    p.add_argument("spec")
    p.add_argument("--blender", default=None)
    p.add_argument("--no-render", action="store_true")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("report", help="print the last build report")
    p.add_argument("spec")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("check", help="print the health issues the last build measured")
    p.add_argument("spec")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("inspect", help="re-measure the saved blend in Blender and explain "
                                       "the causes (no changes)")
    p.add_argument("spec")
    p.add_argument("--blender", default=None)
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser("render", help="re-render the saved blend (after a manual repair, or at a new size)")
    p.add_argument("spec")
    p.add_argument("--blender", default=None)
    p.set_defaults(func=cmd_render)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
