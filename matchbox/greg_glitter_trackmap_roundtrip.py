"""
Flame custom action: export selected clips, generate accumulated RG track maps,
and import the track map sequence for Greg Glitter.

Install location:
    /opt/Autodesk/shared/python/greg_glitter_trackmap_roundtrip.py

Menu:
    Greg Glitter / Generate Track Map
"""

from __future__ import annotations

import datetime
import os
import re
import shlex
import traceback


GREG_SHARED_ROOT = "/Users/Shared/GregGlitter"
GREG_APP_ROOT = "/Library/Application Support/Greg/GlitterFlame"
GREG_FLAME_ROOT = os.path.join(GREG_SHARED_ROOT, ".greg_flame")
GREG_CLIPS = os.path.join(GREG_SHARED_ROOT, "ClipsForTrackMaps")
TRACKMAP_COMMAND = os.path.join(GREG_SHARED_ROOT, "bin", "greg_glitter_trackmap")
EXPORT_PRESET_DIR = "OpenEXR"
EXPORT_PRESET_NAME = "OpenEXR (16-bit fp Zip scanline).xml"
EXPORT_SAFE_NAME_PATTERN = "greg_glitter_source."
IMPORT_REEL_GROUP = "Greg Glitter"
IMPORT_REEL = "Track Maps"
DEBUG_REPORT = "/tmp/greg_glitter_selection_debug.txt"
SETUP_REPORT = "/tmp/greg_glitter_trackmap_setup_debug.txt"
COMMAND_LOG = "/tmp/greg_glitter_trackmap_command.log"


def _safe_name(value):
    value = str(value or "glitter_shot")
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return value or "glitter_shot"


def _get_value(value):
    if hasattr(value, "get_value"):
        return value.get_value()
    return value


def _clip_name(clip):
    return _safe_name(_get_value(getattr(clip, "name", "glitter_shot")))


def _show(message, level="info"):
    import flame

    try:
        flame.messages.show_in_console(message, level, 5)
    except Exception:
        print(message)


def _show_dialog(message, title="Greg Glitter"):
    import flame

    try:
        flame.messages.show_in_dialog(title=title, message=message, type="info", buttons=["OK"])
    except Exception:
        print("%s: %s" % (title, message))


def _is_processable_clip(item):
    import flame

    return isinstance(item, (flame.PyClip, flame.PySequence, flame.PySegment))


def _is_exportable_media(item):
    import flame

    return isinstance(item, (flame.PyClip, flame.PySequence))


def _first_exportable(value):
    if _is_exportable_media(value):
        return value
    if isinstance(value, (list, tuple)):
        for item in value:
            exportable = _first_exportable(item)
            if exportable is not None:
                return exportable
    return None


def _try_get_attr(item, attr_name):
    try:
        value = getattr(item, attr_name)
    except Exception:
        return None
    if callable(value):
        try:
            value = value()
        except Exception:
            return None
    if hasattr(value, "get_value"):
        try:
            return value.get_value()
        except Exception:
            return value
    return value


def _try_segment_method(item, method_name):
    method = getattr(item, method_name, None)
    if method is None or not callable(method):
        return None
    try:
        value = method()
    except Exception as error:
        _show("Greg Glitter segment.%s failed: %s" % (method_name, error), "warning")
        return None
    return _first_exportable(value)


def _walk_parent_chain(item):
    current = item
    seen = set()
    for _ in range(6):
        obj_id = id(current)
        if obj_id in seen:
            break
        seen.add(obj_id)
        parent = getattr(current, "parent", None)
        if parent is None:
            break
        if callable(parent):
            try:
                parent = parent()
            except Exception:
                break
        exportable = _first_exportable(parent)
        if exportable is not None:
            return exportable
        current = parent
    return None


def _resolve_export_source(item):
    import flame

    if _is_exportable_media(item):
        return item
    if not isinstance(item, flame.PySegment):
        return item

    for method_name in ("duplicate_source", "copy_to_media_panel"):
        exportable = _try_segment_method(item, method_name)
        if exportable is not None:
            return exportable

    for attr_name in (
        "source",
        "source_clip",
        "clip",
        "sequence",
        "parent_sequence",
        "timeline",
        "media",
        "record_clip",
        "container",
    ):
        value = _try_get_attr(item, attr_name)
        if _is_exportable_media(value):
            return value

    exportable_parent = _walk_parent_chain(item)
    if exportable_parent is not None:
        return exportable_parent
    return item


def _selection_debug_report(selection):
    lines = ["Greg Glitter selection debug", "Time: %s" % datetime.datetime.now().isoformat(), ""]
    for index, item in enumerate(selection):
        lines.append("Selection %d" % index)
        lines.append("  repr: %r" % item)
        lines.append("  type: %s.%s" % (type(item).__module__, type(item).__name__))
        try:
            lines.append("  public attrs: %s" % ", ".join(name for name in dir(item) if not name.startswith("_")))
        except Exception as error:
            lines.append("  dir error: %s" % error)
        lines.append("")
    with open(DEBUG_REPORT, "w") as handle:
        handle.write("\n".join(lines))
    _show_dialog("Wrote selection debug report to:\n%s" % DEBUG_REPORT, title="Greg Glitter Debug")


def _factory_export_preset_path():
    import flame

    preset_dir = flame.PyExporter.get_presets_dir(
        flame.PyExporter.PresetVisibility.Autodesk,
        flame.PyExporter.PresetType.Image_Sequence,
    )
    return os.path.join(preset_dir, EXPORT_PRESET_DIR, EXPORT_PRESET_NAME)


def _export_preset_path():
    factory_preset = _factory_export_preset_path()
    if not os.path.exists(factory_preset):
        raise RuntimeError("Missing Flame export preset: %s" % factory_preset)

    custom_dir = os.path.join(GREG_FLAME_ROOT, "export_presets")
    custom_preset = os.path.join(custom_dir, "OpenEXR_GregGlitter_safe_names.xml")
    os.makedirs(custom_dir, exist_ok=True)

    with open(factory_preset, "r") as handle:
        preset_xml = handle.read()

    safe_xml = re.sub(
        r"<namePattern>.*?</namePattern>",
        "<namePattern>%s</namePattern>" % EXPORT_SAFE_NAME_PATTERN,
        preset_xml,
        count=1,
        flags=re.DOTALL,
    )
    if safe_xml == preset_xml:
        raise RuntimeError("Could not update namePattern in export preset: %s" % factory_preset)

    should_write = True
    if os.path.exists(custom_preset):
        with open(custom_preset, "r") as handle:
            should_write = handle.read() != safe_xml
    if should_write:
        with open(custom_preset, "w") as handle:
            handle.write(safe_xml)
    return custom_preset


def _prepare_shot_root(clip):
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    shot_root = os.path.join(GREG_CLIPS, "%s_%s" % (_clip_name(clip), timestamp))
    input_dir = os.path.join(shot_root, "Input")
    trackmap_dir = os.path.join(shot_root, "TrackMap")
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(trackmap_dir, exist_ok=True)
    return shot_root, input_dir, trackmap_dir


def _export_clip_to_input(clip, input_dir):
    import flame

    preset_path = _export_preset_path()
    exporter = flame.PyExporter()
    exporter.foreground = True

    export_source = _resolve_export_source(clip)
    duplicate_source = None
    if isinstance(clip, flame.PySegment) and export_source is clip:
        try:
            duplicate_source = flame.duplicate(clip)
            export_source = duplicate_source
        except Exception as error:
            _selection_debug_report((clip,))
            raise RuntimeError(
                "Timeline segment could not be prepared for export. "
                "Try selecting the clip or sequence in the Media Panel instead. "
                "Flame said: %s\n\nDebug report written to:\n%s" % (error, DEBUG_REPORT)
            )

    try:
        exporter.export(export_source, preset_path, input_dir)
    finally:
        if duplicate_source is not None:
            try:
                flame.delete(duplicate_source)
            except Exception:
                pass


def _run_command(command, cwd):
    import flame

    pretty = " ".join(shlex.quote(str(part)) for part in command)
    shell_command = (
        "cd %s && export OPENCV_IO_ENABLE_OPENEXR=1 && "
        "( %s ) > %s 2>&1"
    ) % (shlex.quote(cwd), pretty, shlex.quote(COMMAND_LOG))
    _show("Greg Glitter running: %s" % pretty)
    status, stdout, stderr = flame.execute_command(command=shell_command, blocking=True, shell=True)
    if stdout:
        print(stdout)
    if stderr:
        print(stderr)
    if status != 0:
        log_text = ""
        if os.path.exists(COMMAND_LOG):
            with open(COMMAND_LOG, "r") as handle:
                log_text = handle.read()[-4000:]
        raise RuntimeError("Command failed with status %s: %s\n\nLog:\n%s" % (status, pretty, log_text))


def _image_files(path):
    if not os.path.isdir(path):
        return []
    image_extensions = (".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff", ".bmp")
    return sorted(os.path.join(path, name) for name in os.listdir(path) if name.lower().endswith(image_extensions))


def _image_sequence_path(path):
    files = _image_files(path)
    if not files:
        return None
    sequence_re = re.compile(r"^(?P<prefix>.*?)(?P<frame>\d+)(?P<suffix>\.[^.]+)$")
    groups = {}
    for file_path in files:
        match = sequence_re.match(os.path.basename(file_path))
        if not match:
            continue
        key = (match.group("prefix"), match.group("suffix"), len(match.group("frame")))
        groups.setdefault(key, []).append(int(match.group("frame")))
    if not groups:
        return files[0]
    prefix, suffix, padding = max(groups, key=lambda key: len(groups[key]))
    frames = sorted(groups[(prefix, suffix, padding)])
    return os.path.join(path, "%s[%s-%s]%s" % (prefix, str(frames[0]).zfill(padding), str(frames[-1]).zfill(padding), suffix))


def _input_sequence_glob(input_dir):
    files = _image_files(input_dir)
    if not files:
        raise RuntimeError("Flame export finished but no image files were found in %s" % input_dir)
    sequence_re = re.compile(r"^(?P<prefix>.*?)(?P<frame>\d+)(?P<suffix>\.[^.]+)$")
    groups = {}
    for file_path in files:
        match = sequence_re.match(os.path.basename(file_path))
        if not match:
            continue
        key = (match.group("prefix"), match.group("suffix"))
        groups.setdefault(key, []).append(file_path)
    if not groups:
        return files[0]
    prefix, suffix = max(groups, key=lambda key: len(groups[key]))
    return os.path.join(input_dir, "%s*%s" % (prefix, suffix))


def _run_trackmap(input_dir, trackmap_dir):
    if not os.path.exists(TRACKMAP_COMMAND):
        raise RuntimeError(
            "Missing Greg Glitter track-map command:\n%s\n\n"
            "Install the helper or run the setup script that creates this command."
            % TRACKMAP_COMMAND
        )

    _run_command(
        [
            TRACKMAP_COMMAND,
            _input_sequence_glob(input_dir),
            trackmap_dir,
            "--max-width",
            "960",
            "--method",
            "dis",
            "--smooth-sigma",
            "1.0",
        ],
        GREG_APP_ROOT if os.path.isdir(GREG_APP_ROOT) else GREG_SHARED_ROOT,
    )

    if not _image_sequence_path(trackmap_dir):
        raise RuntimeError("Track-map generation finished but no images were found in %s" % trackmap_dir)


def _find_named(items, name):
    for item in items:
        item_name = getattr(item, "name", None)
        try:
            item_name = item_name.get_value() if hasattr(item_name, "get_value") else item_name
        except Exception:
            item_name = None
        if item_name == name:
            return item
    return None


def _import_destination():
    import flame

    desktop = flame.projects.current_project.current_workspace.desktop
    reel_group = _find_named(getattr(desktop, "reel_groups", []), IMPORT_REEL_GROUP)
    if reel_group is None:
        reel_group = desktop.create_reel_group(IMPORT_REEL_GROUP)
    reel = _find_named(getattr(reel_group, "reels", []), IMPORT_REEL)
    if reel is None:
        reel = reel_group.create_reel(IMPORT_REEL)
    return reel


def _rename_imported(imported, output_name):
    items = imported if isinstance(imported, list) else [imported]
    renamed = []
    for item in items:
        if item is None:
            continue
        name = getattr(item, "name", None)
        desired = "GregGlitter_%s" % output_name
        try:
            if hasattr(name, "set_value"):
                name.set_value(desired)
            else:
                item.name = desired
        except Exception as error:
            _show("Could not rename imported %s: %s" % (output_name, error), "warning")
        renamed.append(item)
    return renamed


def _import_trackmap_dir(path):
    import flame

    import_path = _image_sequence_path(path)
    if not import_path:
        return None

    destination = None
    try:
        destination = _import_destination()
    except Exception as error:
        _show("Could not prepare Greg Glitter import reel, importing to the active reel instead: %s" % error, "warning")

    if destination is not None:
        try:
            imported = flame.import_clips(import_path, destination)
            _rename_imported(imported, "TrackMap")
            return imported
        except Exception as error:
            _show("Import to Greg Glitter reel failed, importing to active reel instead: %s" % error, "warning")

    imported = flame.import_clips(import_path)
    _rename_imported(imported, "TrackMap")
    return imported


def _write_setup_report(clip, shot_root, input_dir, trackmap_dir, imported):
    report = [
        "Greg Glitter track-map roundtrip",
        "Time: %s" % datetime.datetime.now().isoformat(),
        "Selected clip: %s" % _clip_name(clip),
        "Shot folder: %s" % shot_root,
        "Input sequence: %s" % (_image_sequence_path(input_dir) or "missing"),
        "Track map sequence: %s" % (_image_sequence_path(trackmap_dir) or "missing"),
        "Imported track map: %r" % imported,
        "",
        "Next in Flame:",
        "1. Add Greg Glitter Matchbox.",
        "2. Connect original plate to Front.",
        "3. Connect GregGlitter_TrackMap to Track Map.",
        "4. Set Tracking near 1.0, then tune Threshold Preview and Glitter Matte.",
    ]
    with open(SETUP_REPORT, "w") as handle:
        handle.write("\n".join(report))
    _show("Greg Glitter setup report written to %s" % SETUP_REPORT)


def roundtrip_clip(clip):
    shot_root, input_dir, trackmap_dir = _prepare_shot_root(clip)
    _show("Greg Glitter exporting %s to %s" % (_clip_name(clip), input_dir))
    _export_clip_to_input(clip, input_dir)
    _run_trackmap(input_dir, trackmap_dir)
    imported = _import_trackmap_dir(trackmap_dir)
    if not imported:
        raise RuntimeError("Track maps were generated but not imported from %s" % trackmap_dir)
    _write_setup_report(clip, shot_root, input_dir, trackmap_dir, imported)
    _show_dialog(
        "Generated and imported a Greg Glitter track map.\n\n"
        "Connect GregGlitter_TrackMap to the Glitter Matchbox Track Map input, "
        "then raise Tracking toward 1.0.\n\nShot folder:\n%s\n\nSetup report:\n%s"
        % (shot_root, SETUP_REPORT)
    )


def roundtrip_selection(selection):
    selected = [item for item in selection if _is_processable_clip(item)]
    if not selected:
        _show_dialog("Select one or more clips or sequences first.", title="Greg Glitter")
        return
    for clip in selected:
        try:
            roundtrip_clip(clip)
        except Exception as error:
            print(traceback.format_exc())
            _show_dialog(str(error), title="Greg Glitter Error")
            raise


def inspect_selection(selection):
    _selection_debug_report(selection)


def _selection_has_clip(selection):
    return any(_is_processable_clip(item) for item in selection)


def get_media_panel_custom_ui_actions():
    return [
        {
            "name": "Greg Glitter",
            "actions": [
                {
                    "name": "Generate Track Map",
                    "caption": "Generate Track Map",
                    "isVisible": _selection_has_clip,
                    "isEnabled": _selection_has_clip,
                    "execute": roundtrip_selection,
                },
                {
                    "name": "Inspect Selected Object",
                    "caption": "Inspect Selected Object",
                    "isVisible": _selection_has_clip,
                    "isEnabled": _selection_has_clip,
                    "execute": inspect_selection,
                },
            ],
        }
    ]


def get_timeline_custom_ui_actions():
    return get_media_panel_custom_ui_actions()


get_media_panel_custom_ui_actions.minimum_version = "2022"
get_timeline_custom_ui_actions.minimum_version = "2022"
