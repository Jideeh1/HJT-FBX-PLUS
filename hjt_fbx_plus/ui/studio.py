# SPDX-License-Identifier: GPL-3.0-or-later
# HJT FBX+ - Advanced FBX & Game Asset Importer
# Copyright (C) 2026 HJT Studio

from __future__ import annotations

import json
import os
import re
import tempfile
import threading

import bpy

from .. import state
from ..blender import compat, updater
from . import brand

CATEGORY = "HJT_Studios"
TAB_PROP = "hjt_studio_tab"
TABS = (("SHADERS", "HJT_Shaders", "Game shaders, looks and effects for your models", "MATERIAL", 0),
        ("IMPORT", "HJT_Import", "Import game models with HJT FBX+", "IMPORT", 1))
SHADERS_ID = "hjt_shaders"
SHADERS_API = "https://api.github.com/repos/GladiusTyrfing/HJT_Shaders/releases/latest"
SHADERS_ASSET = re.compile(r"(?i)^hjt[_\-]?shaders.*\.zip$")


class _Job:
    def __init__(self):
        self.lock = threading.Lock()
        self.state = "IDLE"
        self.progress = 0.0
        self.error = ""
        self.thread = None

    def set(self, **kw):
        with self.lock:
            for k, v in kw.items():
                setattr(self, k, v)
        updater._poke()

    def busy(self):
        return self.thread is not None and self.thread.is_alive()


JOB = _Job()


def tab(context):
    return getattr(context.window_manager, TAB_PROP, "IMPORT")


def shaders_module():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules(refresh=False)
                 if m.__name__.split(".")[-1] == SHADERS_ID), "")


def shaders_blender_ok():
    return bpy.app.version >= brand.SHADERS_MIN_BLENDER


def _user_repo():
    repos = list(bpy.context.preferences.extensions.repos)
    pick = next((r for r in repos if r.module == "user_default" and r.enabled), None)
    if pick is None:
        pick = next((r for r in repos if r.enabled and not r.use_remote_url and getattr(r, "source", "USER") == "USER"),
                    None)
    return pick.module if pick is not None else ""


def _worker():
    try:
        with updater._get(SHADERS_API) as resp:
            rel = json.loads(resp.read().decode("utf-8"))
        assets = [a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".zip")]
        asset = next((a for a in assets if SHADERS_ASSET.match(a.get("name", ""))), None)
        if asset is None:
            raise RuntimeError("no HJT Shaders zip in the latest GitHub release")
        fd, path = tempfile.mkstemp(prefix="hjt_shaders_", suffix=".zip")
        os.close(fd)
        with updater._get(asset["browser_download_url"], accept="application/octet-stream") as resp, \
                open(path, "wb") as out:
            total = int(resp.headers.get("Content-Length") or asset.get("size") or 0)
            done = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if total:
                    JOB.progress = min(1.0, done / float(total))
                    updater._poke()
        bpy.app.timers.register(lambda: _install(path), first_interval=0.1)
    except Exception as exc:  # noqa: BLE001
        JOB.set(state="ERROR", error="Download failed: %s" % exc, progress=0.0)


def _install(path):
    wm = bpy.context.window_manager
    win = wm.windows[0] if wm and wm.windows else None
    try:
        repo = _user_repo()
        if not repo:
            raise RuntimeError("no user extension repository found in Preferences > Get Extensions")
        if win is not None:
            with bpy.context.temp_override(window=win):
                res = bpy.ops.extensions.package_install_files(filepath=path, repo=repo, enable_on_install=True,
                                                               overwrite=True)
        else:
            res = bpy.ops.extensions.package_install_files(filepath=path, repo=repo, enable_on_install=True,
                                                           overwrite=True)
        if "FINISHED" not in res:
            raise RuntimeError("Blender refused the package (%s)" % ", ".join(res))
        JOB.set(state="INSTALLED" if brand.shaders_installed() else "RESTART", error="")
    except Exception as exc:  # noqa: BLE001
        JOB.set(state="ERROR", error="Install failed: %s" % exc)
    try:
        os.remove(path)
    except OSError:
        pass
    return None


def install_shaders():
    if not updater.online_allowed():
        JOB.set(state="ERROR", error="Online access is off (Preferences > System > Network)")
        return False
    if JOB.busy():
        return False
    JOB.set(state="DOWNLOADING", progress=0.0, error="")
    JOB.thread = threading.Thread(target=_worker, name="hjt-shaders-install", daemon=True)
    JOB.thread.start()
    return True


class HJTFBX_OT_shaders_install(bpy.types.Operator):
    bl_idname = "hjt_fbx_plus.shaders_install"
    bl_label = "Install HJT Shaders"
    bl_description = "Download the latest HJT Shaders release from GitHub and install it"

    @classmethod
    def poll(cls, context):
        return shaders_blender_ok() and not JOB.busy()

    def execute(self, context):
        if not install_shaders():
            self.report({"WARNING"}, JOB.error or "HJT Shaders is already downloading")
            return {"CANCELLED"}
        return {"FINISHED"}


class HJTFBX_OT_shaders_enable(bpy.types.Operator):
    bl_idname = "hjt_fbx_plus.shaders_enable"
    bl_label = "Turn on HJT Shaders"
    bl_description = "HJT Shaders is installed but turned off: turn it on"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        res = bpy.ops.preferences.addon_enable(module=self.module)
        if "FINISHED" not in res:
            self.report({"ERROR"}, "Could not turn on HJT Shaders")
            return {"CANCELLED"}
        return {"FINISHED"}


class HJTFBX_OT_open_github(bpy.types.Operator):
    bl_idname = "hjt_fbx_plus.open_github"
    bl_label = "GitHub"
    bl_description = "Open the HJT FBX+ importer page on GitHub: downloads, source and bug reports"

    page: bpy.props.EnumProperty(items=(("SHADERS", "HJT Shaders", ""), ("IMPORT", "HJT FBX+", "")),
                                 default="IMPORT", options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.page == "SHADERS":
            return "Open the HJT Shaders page on GitHub: downloads, source and bug reports"
        return cls.bl_description

    def execute(self, context):
        url = brand.SHADERS_PAGE if self.page == "SHADERS" else updater.PAGE.rsplit("/releases", 1)[0]
        bpy.ops.wm.url_open(url=url)
        return {"FINISHED"}


def _md(layout, text, fallback):
    try:
        layout.label_markdown(text=text)
    except (AttributeError, TypeError):
        layout.label(text=fallback)


def draw_tabs(layout, context):
    if not hasattr(context.window_manager, TAB_PROP):
        return
    row = layout.row(align=True)
    row.scale_y = 1.3
    row.prop(context.window_manager, TAB_PROP, expand=True)


class _Studio:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY


class HJTFBX_PT_studio(_Studio, bpy.types.Panel):
    bl_label = "HJT Studio"
    bl_order = 0

    @classmethod
    def poll(cls, context):
        return not brand.shaders_installed()

    def draw_header(self, context):
        ic = brand.icon("hjt_badge")
        if ic:
            self.layout.label(text="", icon_value=ic)

    def draw(self, context):
        layout = self.layout
        hero = layout.column(align=True)
        logo = brand.icon("hjt_logo")
        if logo:
            r = hero.row()
            r.alignment = "CENTER"
            r.template_icon(icon_value=logo, scale=5.0)
        r = hero.row()
        r.alignment = "CENTER"
        t = r.column()
        t.ui_units_x = 5.3
        _md(t, "# HJT Studios", "HJT Studios")
        r = hero.row()
        r.alignment = "CENTER"
        r.enabled = False
        if tab(context) == "SHADERS":
            r.label(text="HJT Shaders  ·  %s" % ("turned off" if shaders_module() else "not installed"))
        else:
            r.label(text="HJT FBX+  ·  v%s" % (state.addon_version() or "?"))
        try:
            layout.separator(type="LINE")
        except TypeError:
            layout.separator()
        links = layout.row(align=True)
        brand.discord_button(links, text="Discord")
        links.operator("hjt_fbx_plus.open_github", text="GitHub", icon="URL").page = tab(context)
        if tab(context) == "SHADERS":
            links.operator("wm.url_open", text="What's New", icon="INFO").url = brand.SHADERS_PAGE + "/releases"
        else:
            links.operator("hjt_fbx_plus.whats_new", text="What's New", icon="INFO")
        draw_tabs(layout, context)


class HJTFBX_PT_get_shaders(_Studio, bpy.types.Panel):
    bl_label = "HJT Shaders"
    bl_order = 1

    @classmethod
    def poll(cls, context):
        return tab(context) == "SHADERS" and not brand.shaders_installed()

    def draw_header(self, context):
        self.layout.label(text="", icon="SHADING_RENDERED")

    def draw(self, context):
        layout = self.layout
        mod = shaders_module()
        col = layout.column(align=True)
        col.label(text="HJT Shaders is turned off" if mod else "HJT Shaders is not installed", icon="INFO")
        sub = col.column(align=True)
        sub.scale_y = 0.8
        sub.active = False
        sub.label(text="Game-accurate toon shaders for the")
        sub.label(text="models you import with HJT FBX+.")
        layout.separator()
        if not shaders_blender_ok():
            r = layout.row()
            r.alert = True
            r.label(text="Needs Blender %d.%d or newer" % brand.SHADERS_MIN_BLENDER[:2], icon="ERROR")
            layout.operator("wm.url_open", text="Open its GitHub page", icon="URL").url = brand.SHADERS_PAGE
            return
        if JOB.state == "DOWNLOADING":
            compat.draw_progress(layout, JOB.progress, "Installing HJT Shaders")
            return
        if JOB.state == "RESTART":
            layout.label(text="Installed: restart Blender to finish", icon="INFO")
            return
        row = layout.row(align=True)
        row.scale_y = 1.4
        if mod:
            row.operator("hjt_fbx_plus.shaders_enable", icon="CHECKMARK").module = mod
        else:
            row.operator("hjt_fbx_plus.shaders_install", icon="IMPORT")
        row.operator("wm.url_open", text="", icon="URL").url = brand.SHADERS_PAGE
        if not mod and not updater.online_allowed():
            n = layout.row()
            n.active = False
            n.label(text="Turn on online access first", icon="INFO")
        if JOB.state == "ERROR" and JOB.error:
            for line in _wrap(JOB.error, 40):
                e = layout.row()
                e.alert = True
                e.label(text=line)


def _wrap(text, width):
    out, cur = [], ""
    for w in (text or "").split():
        if cur and len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return out[:4]


CLASSES = (HJTFBX_OT_shaders_install, HJTFBX_OT_shaders_enable, HJTFBX_OT_open_github, HJTFBX_PT_studio, HJTFBX_PT_get_shaders)


def register_props():
    if not hasattr(bpy.types.WindowManager, TAB_PROP):
        setattr(bpy.types.WindowManager, TAB_PROP,
                bpy.props.EnumProperty(name="HJT Studios tab", items=TABS, default="IMPORT",
                                       description="Which HJT Studios tools the sidebar shows"))


def unregister_props():
    if hasattr(bpy.types.WindowManager, TAB_PROP) and not brand.shaders_installed():
        delattr(bpy.types.WindowManager, TAB_PROP)
