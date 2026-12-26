"""Apply the fps values in pink_monster_config.json to the existing flipbooks."""
import json
import os

import unreal

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pink_monster_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

for anim in cfg["animations"]:
    path = "%s/Flipbooks/FB_PinkMonster_%s" % (cfg["content_root"], anim["name"])
    book = unreal.EditorAssetLibrary.load_asset(path)
    if book is None:
        unreal.log_error("Missing flipbook: " + path)
        continue
    if book.get_editor_property("frames_per_second") != float(anim["fps"]):
        book.set_editor_property("frames_per_second", float(anim["fps"]))
        unreal.EditorAssetLibrary.save_loaded_asset(book)
        unreal.log("%s -> %s fps" % (path, anim["fps"]))
