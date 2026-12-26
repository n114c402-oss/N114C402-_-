"""Create the Pink_Monster textures, sprites and flipbooks (UE 5.4, Paper2D).

Only creates what is missing: an asset that already exists is left untouched.
Settings live in pink_monster_config.json next to this file.
"""
import json
import os
import struct

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("Not a PNG: " + path)
    return struct.unpack(">II", head[16:24])


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())


def ensure(path, cls, make, report):
    """Return the asset at path, creating and saving it only if it is absent."""
    if EAL.does_asset_exist(path):
        asset = EAL.load_asset(path)
        if not isinstance(asset, cls):
            raise RuntimeError(path + " exists but is not a " + cls.__name__)
        report["skipped"].append(path)
        return asset
    asset = make(*path.rsplit("/", 1))
    if asset is None:
        raise RuntimeError("Could not create " + path)
    save(asset)
    report["created"].append(path)
    return asset


def make_texture(source):
    def make(folder, name):
        task = unreal.AssetImportTask()
        task.filename = source
        task.destination_path = folder
        task.destination_name = name
        task.automated = True
        task.replace_existing = False
        task.save = False
        task.factory = unreal.TextureFactory()
        TOOLS.import_asset_tasks([task])
        tex = EAL.load_asset(folder + "/" + name)
        if tex is None:
            return None
        tex.set_editor_properties({
            "filter": unreal.TextureFilter.TF_NEAREST,
            "mip_gen_settings": unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
            "compression_settings": unreal.TextureCompressionSettings.TC_EDITOR_ICON,
            "lod_group": unreal.TextureGroup.TEXTUREGROUP_PIXELS2D,
            "address_x": unreal.TextureAddress.TA_CLAMP,
            "address_y": unreal.TextureAddress.TA_CLAMP,
            "never_stream": True,
            "srgb": True,
        })
        return tex
    return make


def make_sprite(texture, sheet_size, index, cell, ppu):
    def make(folder, name):
        sprite = TOOLS.create_asset(name, folder, unreal.PaperSprite, unreal.PaperSpriteFactory())
        if sprite is None:
            return None
        # The texture goes first: assigning it resets the region to the full sheet.
        sprite.set_editor_property("source_texture", texture)
        sprite.set_editor_property("source_texture_dimension", unreal.Vector2D(*sheet_size))
        sprite.set_editor_property("source_uv", unreal.Vector2D(index * cell, 0))
        sprite.set_editor_property("source_dimension", unreal.Vector2D(cell, cell))
        sprite.set_editor_property("pixels_per_unreal_unit", ppu)
        sprite.set_editor_property("pivot_mode", unreal.SpritePivotMode.BOTTOM_CENTER)
        # Collision belongs to the character's capsule, not to the artwork.
        sprite.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
        geometry = sprite.get_editor_property("render_geometry")
        geometry.set_editor_property("geometry_type", unreal.SpritePolygonMode.SOURCE_BOUNDING_BOX)
        sprite.set_editor_property("render_geometry", geometry)
        return sprite
    return make


def make_flipbook(sprites, fps):
    def make(folder, name):
        book = TOOLS.create_asset(name, folder, unreal.PaperFlipbook, unreal.PaperFlipbookFactory())
        if book is None:
            return None
        keys = []
        for sprite in sprites:
            key = unreal.PaperFlipbookKeyFrame()
            key.set_editor_property("sprite", sprite)
            key.set_editor_property("frame_run", 1)
            keys.append(key)
        book.set_editor_property("key_frames", keys)
        book.set_editor_property("frames_per_second", float(fps))
        return book
    return make


def main():
    with open(os.path.join(HERE, "pink_monster_config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    root, cell, ppu = cfg["content_root"], cfg["cell_size"], cfg["pixels_per_unit"]
    entries = [dict(cfg["static"], frames=1, fps=None)] + cfg["animations"]

    # Validate every source before creating anything.
    for e in entries:
        e["path"] = os.path.join(PROJECT, cfg["source_dir"], e["file"])
        e["size"] = png_size(e["path"])
        if e["size"] != (cell * e["frames"], cell):
            raise RuntimeError("%s is %s, expected %d frames of %d px" % (e["file"], e["size"], e["frames"], cell))

    report = {"created": [], "skipped": []}
    for e in entries:
        name = "PinkMonster_" + e["name"]
        texture = ensure(root + "/Textures/T_" + name, unreal.Texture2D, make_texture(e["path"]), report)
        sprites = []
        for i in range(e["frames"]):
            suffix = "" if e["fps"] is None else "_%02d" % i
            sprites.append(ensure(root + "/Sprites/SPR_" + name + suffix, unreal.PaperSprite,
                                  make_sprite(texture, e["size"], i, cell, ppu), report))
        if e["fps"] is not None:
            ensure(root + "/Flipbooks/FB_" + name, unreal.PaperFlipbook, make_flipbook(sprites, e["fps"]), report)

    for kind in ("created", "skipped"):
        for path in report[kind]:
            unreal.log("PinkMonster %s: %s" % (kind, path))
    unreal.log("PinkMonster done: %d created, %d skipped" % (len(report["created"]), len(report["skipped"])))


main()
