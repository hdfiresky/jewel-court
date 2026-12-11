"""What the measured faults usually mean, and what to check next - no Blender needed.

`health.scan` produces the numbers; this module says what they are evidence of. It is
deliberately a table of causes rather than a repair: the right fix depends on the asset
(parent the orphan bones? hide the inner shell? re-weight the cloth? bake the chain?),
and guessing automatically is what turns one fault into two.
"""

CAUSES = {
    "no_armature": (
        "the mesh never got the armature modifier - bind failed, or the part was imported "
        "without skinning",
        "check mesh.modifiers, and whether the NIF had skin data at all",
    ),
    "lost_groups": (
        "the weights name bones this skeleton does not have: the NIF came from a different "
        "body mod or race than the skeleton, or a BodySlide partition slipped through",
        "diff the group names against rig.data.bones; SBP_* are markers, not bones",
    ),
    "orphan_bones": (
        "the bones exist but have no parent: game-side physics plugins (HDT-SMP, CBPC) "
        "drive them at runtime, so the NIF ships them parentless",
        "check bone.parent for each name, and whether any clip keys them",
    ),
    "unweighted_verts": (
        "vertices were left out of every group, or the group lookup dropped them",
        "count them per material; a whole material with no weights points at the import",
    ),
    "stretch": (
        "a weighted region is following a bone that moved far from where the skin was "
        "fitted - orphans, cloth weighted to the wrong limb, or a genuinely extreme pose",
        "compare bind vs posed bbox, parent the orphans and re-measure before touching "
        "weights",
    ),
    "coincident_shell": (
        "two meshes describe the same surface (3BA over CBBE is the usual pair). Both are "
        "drawn, so whichever is nearer wins per pixel and the skin shows a dapple of the "
        "other; re-weighting the inner one onto the outer makes them coincide exactly and "
        "the dapple gets worse",
        "hide the inner shell's render, or offset it inward; do not blame the lighting",
    ),
}


def cause_of(issue):
    """(likely cause, what to check) for one issue dict."""
    return CAUSES.get(issue.get("kind"), ("unknown", "probe it"))


def describe(issues):
    """[(kind, mesh, cause, check)] for printing or for report.json."""
    return [(i.get("kind"), i.get("mesh")) + cause_of(i) for i in issues]


def annotate(image_path, issues, out_path, max_issues=14):
    """Write `image_path` with a side panel of issues and markers where they sit.

    The measurement says *what* is wrong; the image says *where*. Markers come from
    `issue["screen"]` (0..1 camera coordinates, written by `pipeline.inspect_existing`),
    so a fault that is off-frame is listed but not marked.
    """
    from PIL import Image, ImageDraw, ImageFont

    image = Image.open(image_path).convert("RGB")
    panel_w = max(420, image.width // 2)
    sheet = Image.new("RGB", (image.width + panel_w, image.height), (18, 18, 20))
    sheet.paste(image, (0, 0))
    draw = ImageDraw.Draw(sheet)
    bold = r"C:\Windows\Fonts\arialbd.ttf"
    try:
        title_font = ImageFont.truetype(bold, 17)
        body_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 13)
    except OSError:
        title_font = body_font = ImageFont.load_default()

    x0 = image.width + 18
    y = 16
    title = f"{len(issues)} issue(s) measured - decide the repair"
    draw.text((x0, y), title, font=title_font, fill=(240, 240, 240))
    y += 30

    if not issues:
        draw.text((x0, y), "nothing measured: look at materials, lighting,", font=body_font,
                  fill=(200, 200, 200))
        draw.text((x0, y + 18), "camera or the clip instead.", font=body_font,
                  fill=(200, 200, 200))

    for number, issue in enumerate(issues[:max_issues], start=1):
        screen = issue.get("screen")
        head = f"{number}. {issue['kind']}  {issue['mesh']}"
        draw.text((x0, y), head, font=title_font, fill=(255, 214, 140))
        y += 22
        cause = issue.get("cause") or cause_of(issue)[0]
        for line in _wrap(cause, panel_w - 36, body_font):
            draw.text((x0 + 10, y), line, font=body_font, fill=(205, 205, 205))
            y += 16
        y += 6
        if screen:
            px = int(screen[0] * image.width)
            py = int((1.0 - screen[1]) * image.height)
            draw.ellipse((px - 14, py - 14, px + 14, py + 14), outline=(255, 190, 70),
                         width=2)
            draw.text((px - 5, py - 8), str(number), font=title_font,
                      fill=(255, 190, 70))
        if y > image.height - 40:
            draw.text((x0, y), f"... and {len(issues) - max_issues} more (report.json)",
                      font=body_font, fill=(200, 200, 200))
            break

    sheet.save(out_path)
    return str(out_path)


def _wrap(text, width, font):
    """Greedy wrap using the font's own measurements."""
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if font.getlength(trial) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines
