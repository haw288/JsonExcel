import re
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
DRAWING_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing"
IMAGE_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
DRAWING_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.drawing+xml"

DEFAULT_IMAGE_CONTENT_TYPES = {
    "png": "image/png", "jpeg": "image/jpeg", "jpg": "image/jpeg",
    "gif": "image/gif", "bmp": "image/bmp", "tiff": "image/tiff",
    "emf": "image/x-emf", "wmf": "image/x-wmf",
}


def _sheet_name_to_part(zf: zipfile.ZipFile) -> dict:
    """Maps sheet name -> 'xl/worksheets/sheetN.xml' part path for a workbook zip."""
    wb_xml = ET.fromstring(zf.read("xl/workbook.xml"))
    rels_xml = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))

    rid_to_target = {rel.get("Id"): rel.get("Target") for rel in rels_xml.findall("rel:Relationship", NS)}

    result = {}
    for sheet in wb_xml.findall("main:sheets/main:sheet", NS):
        name = sheet.get("name")
        rid = sheet.get(f"{{{NS['r']}}}id")
        target = rid_to_target.get(rid)
        if not target:
            continue
        result[name] = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
    return result


def _join_relative(base_dir: str, target: str) -> str:
    """Resolves a '../foo/bar.xml'-style relationship target against the directory
    of the part that references it, without touching the real filesystem."""
    stack = list(Path(base_dir).parts)
    for part in target.split("/"):
        if part in ("", "."):
            continue
        elif part == "..":
            stack.pop()
        else:
            stack.append(part)
    return "/".join(stack)


def _relative_target(from_dir: str, to_part: str) -> str:
    """Inverse of _join_relative: a relative path from from_dir to to_part."""
    from_parts = Path(from_dir).parts
    to_parts = Path(to_part).parts
    common = 0
    for a, b in zip(from_parts, to_parts):
        if a != b:
            break
        common += 1
    up = [".."] * (len(from_parts) - common)
    return "/".join(up + list(to_parts[common:]))


def _sheet_drawing_part(zf: zipfile.ZipFile, sheet_part: str):
    """Returns the drawing part path for a sheet (e.g. 'xl/drawings/drawing1.xml'), or None."""
    sheet_dir, sheet_file = sheet_part.rsplit("/", 1)
    rels_path = f"{sheet_dir}/_rels/{sheet_file}.rels"
    if rels_path not in zf.namelist():
        return None

    rels_xml = ET.fromstring(zf.read(rels_path))
    for rel in rels_xml.findall("rel:Relationship", NS):
        if rel.get("Type") == DRAWING_REL_TYPE:
            return _join_relative(sheet_dir, rel.get("Target"))
    return None


def _drawing_media_parts(zf: zipfile.ZipFile, drawing_part: str, drawing_rels_part: str):
    """Returns [(media_part_path, extension), ...] for images embedded in a drawing."""
    if drawing_rels_part not in zf.namelist():
        return []

    drawing_dir = drawing_part.rsplit("/", 1)[0]
    rels_xml = ET.fromstring(zf.read(drawing_rels_part))

    media = []
    for rel in rels_xml.findall("rel:Relationship", NS):
        if rel.get("Type") == IMAGE_REL_TYPE:
            part = _join_relative(drawing_dir, rel.get("Target"))
            ext = part.rsplit(".", 1)[-1].lower()
            media.append((part, ext))
    return media


def graft_drawings(template_path: str, output_path: str) -> None:
    """
    openpyxl silently drops drawing shapes/text-boxes (though not plain embedded
    pictures) when it saves a workbook. This copies them back from the original
    template into the generated output file so annotations survive the export.
    """
    with zipfile.ZipFile(template_path, "r") as tzf:
        template_sheets = _sheet_name_to_part(tzf)

        # sheet_name -> {drawing_part, drawing_rels_part (or None), media: [(part, ext), ...]}
        grafts = {}
        for name, sheet_part in template_sheets.items():
            drawing_part = _sheet_drawing_part(tzf, sheet_part)
            if not drawing_part:
                continue
            drawing_dir, drawing_file = drawing_part.rsplit("/", 1)
            drawing_rels_part = f"{drawing_dir}/_rels/{drawing_file}.rels"
            media = _drawing_media_parts(tzf, drawing_part, drawing_rels_part)
            grafts[name] = {
                "drawing_part": drawing_part,
                "drawing_rels_part": drawing_rels_part if drawing_rels_part in tzf.namelist() else None,
                "media": media,
            }

        if not grafts:
            return  # nothing to graft

        template_bytes = {}
        for g in grafts.values():
            template_bytes[g["drawing_part"]] = tzf.read(g["drawing_part"])
            if g["drawing_rels_part"]:
                template_bytes[g["drawing_rels_part"]] = tzf.read(g["drawing_rels_part"])
            for media_part, _ in g["media"]:
                template_bytes[media_part] = tzf.read(media_part)

    tmp_output = Path(output_path).with_suffix(".graft_tmp.xlsx")

    with zipfile.ZipFile(output_path, "r") as ozf:
        output_sheets = _sheet_name_to_part(ozf)
        content_types_xml = ozf.read("[Content_Types].xml").decode("utf-8")

        patched_parts = set()  # parts we'll rewrite instead of copying verbatim
        writable_grafts = []
        for name, g in grafts.items():
            if name not in output_sheets:
                continue  # sheet no longer exists in the output
            sheet_part = output_sheets[name]
            sheet_dir, sheet_file = sheet_part.rsplit("/", 1)
            sheet_rels_part = f"{sheet_dir}/_rels/{sheet_file}.rels"
            patched_parts.add(sheet_part)
            patched_parts.add(sheet_rels_part)
            writable_grafts.append((sheet_part, sheet_rels_part, sheet_dir, g))

        if not writable_grafts:
            return

        with zipfile.ZipFile(tmp_output, "w", zipfile.ZIP_DEFLATED) as nzf:
            # Copy every existing part untouched, except the sheet parts we're about to
            # patch and [Content_Types].xml, which is rewritten once at the end.
            for item in ozf.infolist():
                if item.filename == "[Content_Types].xml" or item.filename in patched_parts:
                    continue
                nzf.writestr(item, ozf.read(item.filename))

            overrides_needed = []
            default_exts_needed = set()

            for sheet_part, sheet_rels_part, sheet_dir, g in writable_grafts:
                drawing_part = g["drawing_part"]

                # 1. Copy the drawing XML (+ its own rels + any embedded media) verbatim.
                nzf.writestr(drawing_part, template_bytes[drawing_part])
                if g["drawing_rels_part"]:
                    nzf.writestr(g["drawing_rels_part"], template_bytes[g["drawing_rels_part"]])
                for media_part, ext in g["media"]:
                    if media_part not in ozf.namelist():
                        nzf.writestr(media_part, template_bytes[media_part])
                        default_exts_needed.add(ext)

                # 2. Point the sheet's rels file at the drawing part.
                rel_target = _relative_target(sheet_dir, drawing_part)
                new_rid = "rIdGraft"
                if sheet_rels_part in ozf.namelist():
                    rels_text = ozf.read(sheet_rels_part).decode("utf-8")
                    existing_ids = set(re.findall(r'Id="([^"]+)"', rels_text))
                    while new_rid in existing_ids:
                        new_rid += "x"
                    new_rel = f'<Relationship Id="{new_rid}" Type="{DRAWING_REL_TYPE}" Target="{rel_target}"/>'
                    if "</Relationships>" in rels_text:
                        rels_text = rels_text.replace("</Relationships>", new_rel + "</Relationships>")
                    else:
                        rels_text = rels_text.replace("/>", f">{new_rel}</Relationships>", 1)
                else:
                    rels_text = (
                        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                        f'<Relationship Id="{new_rid}" Type="{DRAWING_REL_TYPE}" Target="{rel_target}"/>'
                        "</Relationships>"
                    )
                nzf.writestr(sheet_rels_part, rels_text)

                # 3. Insert <drawing r:id="..."/> at the correct schema position in the sheet XML.
                sheet_xml = ozf.read(sheet_part).decode("utf-8")
                drawing_tag = f'<drawing r:id="{new_rid}"/>'
                insertion_point = re.search(
                    r"<(tableParts|extLst|picture|oleObjects|controls|webPublishItems)\b", sheet_xml
                )
                if insertion_point:
                    idx = insertion_point.start()
                    sheet_xml = sheet_xml[:idx] + drawing_tag + sheet_xml[idx:]
                else:
                    sheet_xml = sheet_xml.replace("</worksheet>", drawing_tag + "</worksheet>")
                nzf.writestr(sheet_part, sheet_xml)

                overrides_needed.append(drawing_part)

            for part in overrides_needed:
                if f'PartName="/{part}"' not in content_types_xml:
                    content_types_xml = content_types_xml.replace(
                        "</Types>",
                        f'<Override PartName="/{part}" ContentType="{DRAWING_CONTENT_TYPE}"/></Types>',
                    )

            for ext in default_exts_needed:
                if f'Extension="{ext}"' not in content_types_xml:
                    content_type = DEFAULT_IMAGE_CONTENT_TYPES.get(ext, "application/octet-stream")
                    content_types_xml = content_types_xml.replace(
                        "</Types>",
                        f'<Default Extension="{ext}" ContentType="{content_type}"/></Types>',
                    )

            nzf.writestr("[Content_Types].xml", content_types_xml)

    shutil.move(str(tmp_output), output_path)
