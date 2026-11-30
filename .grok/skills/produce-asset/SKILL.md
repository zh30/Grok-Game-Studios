---
name: produce-asset
description: >
  Produce a game asset from an approved spec: a canonical anchor, then
  variants, a sprite sheet, or a short motion reference, written into the
  engine asset root. A 3D mesh or .glb is a 3D素素材: run Blender to write
  the base mesh, and start Blender only for that row. Use when the user runs
  /produce-asset or asks to generate, draw, or animate a sprite, icon,
  tileset, character, motion reference, or 3D base mesh
  (生成、画、出图、精灵图、序列帧、动作参考、3D素素材).
argument-hint: "ASSET-012 or an asset name"
user-invocable: true
metadata:
  short-description: "Generate a specced game asset"
---

# Produce asset

`/asset-spec` writes the spec. This skill makes the files. It does not edit
`/art-bible`, `/asset-spec`, or an art bible.

Generation is an external call. Ask before it in every automation mode. A
plan the user approved covers only the calls that plan lists.

## 1. Resolve the asset

Accept an `ASSET-NNN` id, a name, or no argument.

With no argument, read `design/assets/asset-manifest.md` when it exists and
take the first row whose status is `Needed` and whose spec file exists. Ask
whether that row is the one to produce. No manifest: ask for an id or a name.

Read the matching `## ASSET-NNN` block in `design/assets/specs/`. The block's
**Visual Description** and **Naming** field are the brief. Its **Generation
Prompt** is Midjourney-style text; do not paste it into a tool.

No spec block: if `design/game-brief.md` exists, one confirmed description
plus that brief is enough, and the user confirms the file name. Say the
result is a proposal, not a constraint, and offer `/asset-spec` once. No
spec and no brief: stop and name `/asset-spec`. Do not invent a spec.

Done when the asset has a name, a visual description, and a destination
file name.

## 2. Load direction

Read `design/art/art-bible.md` when it exists. Otherwise use the spec's
**Art Bible Anchors** or **Brief anchor**, or the brief's **Art & audio
direction** line. A brief used as direction is a proposal, not a constraint.

No bible, no brief, and no anchor text on the spec: stop. Name `/brainstorm`
or `/art-bible`.

Done when the style constraints are quotes from one of those sources.

## 3. Classify

| The spec or the user asks for | Produce |
|---|---|
| A still: character, prop, icon, tile, background | One anchor, then variants |
| A set or palette swap | The same anchor, then one edit per variant |
| Frames, a cycle, or a sprite sheet | A sheet, via the installed `game-assets` reference for animation |
| An animatic, motion test, VFX preview, or loop | A video reference, default 6 seconds |
| UI that must show exact text, numbers, or a fixed layout | No image. Say to build it in code |
| Audio | No audio. Leave the spec's sonic description as the record |
| A 3D mesh or `.glb` | A 3D素素材. Run Blender to write the base mesh. Not image-to-3D. |

A video reference is not an engine sprite. A sheet's frames are the sprite.
Blender starts only for the 3D mesh row above. A still, a set, a sprite
sheet, a video reference, UI, and audio do not start Blender.

Done when one row of the table is chosen and stated.

## 4. Plan, then ask

When the chosen row is a 3D mesh or `.glb`, do not read the `imagine` skill
or the `game-assets` 3D reference, and do not call image-to-3D. The only
creation call is Blender, via the shipped entry, which writes the 3D素素材
and does not prompt:

```bash
python3 .grok/skills/produce-asset/scripts/create_asset.py --request "A 3D mesh or .glb" --out "<destination>.glb"
```

Show that call and the destination path. Ask with `ask_user_question` before
launching Blender. A yes covers that launch only. If the entry prints
`Blender did not run` or `Blender failed`, or exits non-zero, say the 3D
step did not run. Do not present a file from image-to-3D or any other
generator as the Blender 3D素素材.

For every other row, do not run that entry and do not start Blender. Read
the installed `imagine` skill and the installed `game-assets` skill before
showing the plan. Read that skill's core asset reference, then the one
reference it names for this row. Follow those files for prompt shape, tool
choice, consistency, frame harvest, and a call that is refused or cannot
run. UI and audio stay as the table says: no image, no audio.

Show the plan: asset id, the row above, each call (tool and purpose), and
the destination paths from the table below. Ask with `ask_user_question`.
That yes covers only those calls. Another call, or a retry past the
game-assets discard budget, asks again.

Skip the prompt and the anchor steps when the row is a 3D mesh or `.glb`.
That row's call is the Blender entry above.

For a still, a set, a sheet, or a video reference, write the prompt as 2–5
sentences of prose from the visual description and the direction quotes.
Positive description. No negative-prompt line.

The first image of a subject is the anchor. Later poses, variants, and
textures use `image_edit` on that anchor. A motion reference pins the
anchor as its first frame.

Done when the user has approved the listed calls, or has stopped the run.

## 5. Check, then place

Read each result back. For a still, a set, a sheet, or a video, describe
what the file shows, then compare that description to the spec and to the
engine-ready defaults in the game-assets core reference. For a 3D mesh,
read `vertex_count` from the Blender entry. State each failed check. If the
file cannot be read, say the check did not run.

Copy a file into the repo only after the user accepts that result. Ask
first, naming each path. Copy the image, the video, or the Blender `.glb`
only. Do not write
`.meta`, `.import`, or `.uid` beside it. An existing file at that path
needs its own yes before it is replaced.

| `engine.name` in `project.yaml` | Anchor | Still / sheet | Video reference |
|---|---|---|---|
| Unset or `godot` | `design/art/anchors/` | `assets/art/` or `assets/vfx/` | `assets/video/` |
| `unity` | `design/art/anchors/` | `Assets/Art/` or `Assets/VFX/` | `Assets/Video/` |
| `unreal` | `design/art/anchors/` | `Content/Art/` or `Content/VFX/` | `Content/Video/` |

The spec **Naming** field is the deliverable's file name. The anchor uses
that stem under `design/art/anchors/`. VFX categories use the VFX directory;
everything else in the still/sheet column uses the art directory. A `.glb`
is the Blender 3D素素材 and uses the art directory. Its `vertex_count` must
be greater than zero. If Blender did not run, or the run failed, say the
check did not run and do not copy a substitute mesh.

When `engine.name` is absent, say that the engine is unset and that the
files are under `assets/`.

## 6. Manifest

Mark the row `Done` only after the user has accepted a result whose check
ran and passed. Ask, in one question, before editing
`design/assets/asset-manifest.md` and the spec block's **Status** line.
Leave both unchanged when the check failed, the check did not run, or the
user rejects the result.

No manifest row: do not invent an `ASSET-NNN` id. The file may still be
copied. Say the asset is not on the manifest.

Done when the status write has happened, or you have said why it did not.
