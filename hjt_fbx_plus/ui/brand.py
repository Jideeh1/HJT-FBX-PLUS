# SPDX-License-Identifier: GPL-3.0-or-later
# HJT FBX+ - Advanced FBX & Game Asset Importer
# Copyright (C) 2026 HJT Studio

#hjt studio links + the discord icon, same look as HJT_Shaders so the two feel like one family

from __future__ import annotations

import os

import bpy

WEBSITE = "https://hjtstudio.com/"
DISCORD = "https://discord.gg/J4p9EmasYF"
SHADERS_PAGE = "https://github.com/GladiusTyrfing/HJT_Shaders"
SHADERS_MIN_BLENDER = (5, 3, 0)

_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), "icons")
_pcoll = {"main": None}


def icon(name):
    pc = _pcoll["main"]
    if pc is None:
        return 0
    if name not in pc:
        path = os.path.join(_DIR, name + ".png")
        if not os.path.isfile(path):
            return 0
        pc.load(name, path, "IMAGE")
    return pc[name].icon_id


def discord_button(layout, text="", emboss=True):
    ic = icon("discord")
    if ic:
        op = layout.operator("wm.url_open", text=text, icon_value=ic, emboss=emboss)
    else:
        op = layout.operator("wm.url_open", text=text, icon="COMMUNITY", emboss=emboss)
    op.url = DISCORD
    return op


def shaders_installed():
    try:
        bpy.ops.hjt_shaders.apply.get_rna_type()
        return True
    except Exception:  # noqa: BLE001
        return False


def draw_links(layout):
    row = layout.row(align=True)
    discord_button(row, text="Join the Discord")
    row.operator("wm.url_open", text="Website", icon="URL").url = WEBSITE
    row = layout.row(align=True)
    from ..blender import updater
    row.operator("wm.url_open", text="GitHub", icon="URL").url = updater.PAGE.rsplit("/releases", 1)[0]
    row.operator("wm.url_open", text="HJT_Shaders", icon="SHADING_RENDERED").url = SHADERS_PAGE


def register():
    if _pcoll["main"] is None:
        import bpy.utils.previews
        _pcoll["main"] = bpy.utils.previews.new()


def unregister():
    if _pcoll["main"] is not None:
        import bpy.utils.previews
        bpy.utils.previews.remove(_pcoll["main"])
        _pcoll["main"] = None
