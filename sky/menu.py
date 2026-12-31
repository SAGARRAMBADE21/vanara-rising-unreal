"""The skies, step 4: the menu before the start and in the pause (/Game/Sky/Menu), and the keys that open it.
Five cards with pictures from the game (sky/cards/0.jpg to 4.jpg), two switches, and buttons to go on, start again and quit. The game goes on living behind it.
Runs from outside, after sky/actor.py and sky/cards.py: python sky/menu.py"""
import json
import sys

sys.path[:0] = ["unreal", "sky"]
from call import not_playing, script, use
from modes import MODES

MENU, SKY, HANDS = "/Game/Sky/Menu", "/Game/Sky/Sky", "/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController"
DSL = "BlueprintToolsets.BlueprintDslToolset/"


def tool(name, **given):
    return json.loads(use(DSL + name, **given)[0])["returnValue"]


not_playing()
if "True" in script(f'import unreal\nstr(unreal.EditorAssetLibrary.does_asset_exist("{MENU}"))'):          # the old logic goes first: without its buttons it could not be compiled
    old = [line for line in tool("Read", assetPath=MENU)["dsl"].splitlines() if line.startswith("(event")]
    if old:
        tool("Write", assetPath=MENU, dsl="\n".join(line.rstrip(")") + " :!delete)" for line in old))
print(script(f'''
import os
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
edit, assets, tools, W = unreal.BlueprintEditorLibrary, unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.get_editor_subsystem(unreal.WidgetBlueprintEditorSubsystem)
color = lambda r, g, b, a=1.0: unreal.LinearColor(r, g, b, a)
WHITE, SOFT, GOLD = color(.93, .94, .92), color(.93, .94, .92, .82), color(.86, .62, .28)
jobs = []
for i in range(5):
    j = unreal.AssetImportTask()
    j.set_editor_properties(dict(filename=os.path.join(ROOT, "sky", "cards", f"{{i}}.jpg"), destination_path="/Game/Sky/Cards", destination_name=f"card_{{i}}", replace_existing=True, automated=True, save=False))
    jobs.append(j)
tools.import_asset_tasks(jobs)
cards = [unreal.load_asset(f"/Game/Sky/Cards/card_{{i}}") for i in range(5)]
for t in cards:
    t.set_editor_properties(dict(lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, never_stream=True))
    assets.save_loaded_asset(t)
page = unreal.load_asset("{MENU}") if assets.does_asset_exist("{MENU}") else W.create_widget_blueprint("/Game/Sky", "Menu", unreal.UserWidget)
old = W.get_widgets(page).get_editor_property("widgets")
if len(old):
    W.remove_widget(page, old[0].get_editor_property("widget"))


def add(kind, name, home=None, variable=False, slot={{}}, **values):
    w = W.create_and_add_widget(page, kind, name, home, -1).get_editor_property("widget")
    if not w:
        raise RuntimeError("no widget " + name)
    w.set_editor_properties(values)
    if slot:
        w.get_editor_property("slot").set_editor_properties(slot)
    W.toggle_widget_as_variable(page, w, variable)
    return w


def brush(tint, picture=None, size=(32, 32), round=0.0, line=None):
    b = unreal.SlateBrush()
    b.set_editor_properties(dict(tint_color=unreal.SlateColor(specified_color=tint), image_size=unreal.DeprecateSlateVector2D(*size)))
    if picture:
        b.set_editor_property("resource_object", picture)
        b.set_editor_property("draw_as", unreal.SlateBrushDrawType.IMAGE)
    else:
        b.set_editor_property("draw_as", unreal.SlateBrushDrawType.ROUNDED_BOX)
        b.set_editor_property("outline_settings", unreal.SlateBrushOutlineSettings(corner_radii=unreal.Vector4(round, round, round, round), color=unreal.SlateColor(specified_color=line or color(0, 0, 0, 0)), width=1.5 if line else 0.0, rounding_type=unreal.SlateBrushRoundingType.FIXED_RADIUS))
    return b


def words(name, home, text, size, tint=WHITE, space=0, face="Regular", **more):
    t = add(unreal.TextBlock, name, home, **more)
    f = t.get_editor_property("font")
    f.set_editor_properties(dict(size=size, letter_spacing=space, typeface_font_name=face))
    t.set_editor_properties(dict(font=f, text=unreal.Text(text), color_and_opacity=unreal.SlateColor(specified_color=tint)))
    return t


def button(name, home, quiet, over, slot):
    b = add(unreal.Button, name, home, True, slot)
    s = b.get_editor_property("widget_style")
    s.set_editor_properties(dict(normal=quiet, hovered=over, pressed=over, normal_padding=unreal.Margin(0, 0, 0, 0), pressed_padding=unreal.Margin(0, 1, 0, 0)))
    b.set_editor_property("widget_style", s)
    return b


fill, middle, start = unreal.HorizontalAlignment.H_ALIGN_FILL, unreal.HorizontalAlignment.H_ALIGN_CENTER, unreal.HorizontalAlignment.H_ALIGN_LEFT
down, centre = unreal.VerticalAlignment.V_ALIGN_FILL, unreal.VerticalAlignment.V_ALIGN_CENTER
gap = lambda l=0, t=0, r=0, b=0: unreal.Margin(l, t, r, b)
root = add(unreal.Overlay, "Root")
add(unreal.Image, "Shade", root, slot=dict(horizontal_alignment=fill, vertical_alignment=down), brush=brush(color(0.004, 0.007, 0.010, 0.50)))
column = add(unreal.VerticalBox, "Column", root, slot=dict(horizontal_alignment=middle, vertical_alignment=centre))
words("Title", column, "VANARA RISING", 58, space=260, face="Light", slot=dict(horizontal_alignment=middle, padding=gap(b=10)))
words("Hint", column, "Choose the sky", 20, SOFT, 60, slot=dict(horizontal_alignment=middle, padding=gap(b=54)))
row = add(unreal.HorizontalBox, "Cards", column, slot=dict(horizontal_alignment=middle, padding=gap(b=44)))
for i, name in enumerate({list(MODES)!r}):
    b = button(f"Card{{i}}", row, brush(color(0, 0, 0, .30), round=6), brush(color(.9, .8, .6, .16), round=6, line=color(.9, .8, .6, .55)), dict(padding=gap(9, 0, 9, 0)))
    inner = add(unreal.VerticalBox, f"Inner{{i}}", b)
    inner.get_editor_property("slot").set_editor_properties(dict(padding=gap(7, 7, 7, 0)))
    frame = add(unreal.SizeBox, f"Frame{{i}}", inner)
    frame.set_editor_properties(dict(width_override=300.0, height_override=188.0))
    add(unreal.Image, f"Picture{{i}}", frame, brush=brush(color(1, 1, 1), cards[i], (300, 188)))
    words(f"Name{{i}}", inner, name, 17, space=30, slot=dict(horizontal_alignment=middle, padding=gap(0, 12, 0, 10)))
    line = add(unreal.Image, f"Line{{i}}", inner, True, dict(horizontal_alignment=fill), brush=brush(GOLD, size=(300, 3)))
switches = add(unreal.HorizontalBox, "Switches", column, slot=dict(horizontal_alignment=middle, padding=gap(b=50)))
for name, text in (("Round", "The day passes by itself"), ("Chance", "A different sky at every start")):
    box = add(unreal.CheckBox, name, switches, True, dict(vertical_alignment=centre, padding=gap(26, 0, 12, 0)))
    style = box.get_editor_property("widget_style")
    off, on = brush(color(0, 0, 0, .35), size=(22, 22), round=5, line=color(.93, .94, .92, .75)), brush(GOLD, size=(22, 22), round=5, line=color(.93, .94, .92, .95))
    style.set_editor_properties(dict(unchecked_image=off, unchecked_hovered_image=off, unchecked_pressed_image=off, checked_image=on, checked_hovered_image=on, checked_pressed_image=on))
    box.set_editor_property("widget_style", style)
    words(name + "Text", switches, text, 16, SOFT, 10, slot=dict(vertical_alignment=centre, padding=gap(r=26)))
buttons = add(unreal.HorizontalBox, "Buttons", column, slot=dict(horizontal_alignment=middle))
for name, text, tint in (("Go", "Play", color(.86, .62, .28, .30)), ("Again", "Start again", color(0, 0, 0, .30)), ("Quit", "Quit", color(0, 0, 0, .30))):
    b = button(name, buttons, brush(tint, round=6), brush(color(.9, .8, .6, .30), round=6, line=color(.9, .8, .6, .6)), dict(padding=gap(9, 0, 9, 0)))
    words(name + "Text", b, text, 19, space=40, variable=name == "Go")
    unreal.load_object(None, page.get_path_name() + ":WidgetTree." + name + "Text").get_editor_property("slot").set_editor_properties(dict(padding=gap(44, 13, 44, 14)))
there = [str(n) for n in edit.list_member_variable_names(page)]
for name, kind in dict(Sky=edit.get_object_reference_type(edit.generated_class(unreal.load_asset("{SKY}"))), First=edit.get_basic_type_by_name("bool")).items():
    if name not in there:
        edit.add_member_variable(page, name, kind)
ok = W.compile_widget_blueprint(page)
hands = unreal.load_asset("{HANDS}")
if "Page" not in [str(n) for n in edit.list_member_variable_names(hands)]:
    edit.add_member_variable(hands, "Page", edit.get_object_reference_type(edit.generated_class(page)))
edit.compile_blueprint(hands)
assets.save_loaded_asset(page)
str(ok)
'''))

cards = "\n".join(f"""
(event `self.Card{i}.OnClicked`
  (`{SKY}.Choose` (`self.Sky`) {i} 4.0)
  (`{SKY}.Keep` (`self.Sky`)))""" for i in range(5))
lines = "\n    ".join(f"(`Widget.SetRenderOpacity` :`self` (`self.Line{i}`) :`InOpacity` (select `bool` (== (`{SKY}.Mode` (`self.Sky`)) {i}) :`true` 1.0 :`false` 0.0))" for i in range(5))
PAGE = f"""{cards}

(event `self.Round.OnCheckStateChanged`
  (params (bIsChecked))
  (set `{SKY}.Cycle` (`self.Sky`) bIsChecked)
  (`{SKY}.Keep` (`self.Sky`)))

(event `self.Chance.OnCheckStateChanged`
  (params (bIsChecked))
  (set `{SKY}.Surprise` (`self.Sky`) bIsChecked)
  (`{SKY}.Keep` (`self.Sky`)))

(event `self.Go.OnClicked`
  (bind hands (cast `{HANDS}` (`self.GetOwningPlayer`)))
  (`{HANDS}.Close menu` hands))

(event `self.Again.OnClicked`
  (`GameplayStatics.OpenLevel` (`KismetStringLibrary.Conv_StringToName` (`GameplayStatics.GetCurrentLevelName` true))))

(event `self.Quit.OnClicked`
  (`KismetSystemLibrary.QuitGame` (`self.GetOwningPlayer`) "Quit" false))

(event `self.Tick`
  (params (MyGeometry) (InDeltaTime))
  (if (`KismetSystemLibrary.IsValid` (`self.Sky`))
    ; The golden line stands under the sky that is chosen now, also when the day passes by itself
    {lines}
    (else
      (set `self.Sky` (cast `{SKY}` (`GameplayStatics.GetActorOfClass` "{SKY}.Sky_C") :!pure true))
      (if (`KismetSystemLibrary.IsValid` (`self.Sky`))
        (`CheckBox.SetIsChecked` :`self` (`self.Round`) :`InIsChecked` (`{SKY}.Cycle` (`self.Sky`)))
        (`CheckBox.SetIsChecked` :`self` (`self.Chance`) :`InIsChecked` (`{SKY}.Surprise` (`self.Sky`)))
        (if (`self.First`)
          (`Widget.SetVisibility` :`self` (`self.Again`) :`InVisibility` "Collapsed"))
        (`TextBlock.SetText` :`self` (`self.GoText`) :`InText` (`KismetTextLibrary.Conv_StringToText` (select `bool` (`self.First`) :`true` "Play" :`false` "Continue")))))))
"""
# The game is not frozen behind the menu: only the figure stands still, so that a new sky can be seen coming
KEYS = f"""
(event `Close menu`
  (if (`KismetSystemLibrary.IsValid` (`self.Page`))
    (`Widget.RemoveFromParent` :`self` (`self.Page`))
    (set `self.Page` null)
    (`self.ResetIgnoreMoveInput`)
    (`self.ResetIgnoreLookInput`)
    (set `self.bShowMouseCursor` false)
    (`WidgetBlueprintLibrary.SetInputMode_GameOnly` self)
    (set `Actor.CustomTimeDilation` (`self.K2_GetPawn`) 1.0)))

(event `Open menu`
  (params (First :type Boolean))
  (if (not (`KismetSystemLibrary.IsValid` (`self.Page`)))
    (bind page (`|CreateWidget` "{MENU}.Menu_C" self))
    (set `self.Page` page)
    (set `{MENU}.First` page First)
    (`UserWidget.AddToViewport` :`self` page :`ZOrder` 50)
    (`self.SetIgnoreMoveInput` true)
    (`self.SetIgnoreLookInput` true)
    (set `self.bShowMouseCursor` true)
    (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` self page "DoNotLock" false)
    (if (not First)
      (set `Actor.CustomTimeDilation` (`self.K2_GetPawn`) 0.0))))

(event `Key|P`
  (:`Pressed`
    (if (`KismetSystemLibrary.IsValid` (`self.Page`)) (`self.Close menu`) (else (`self.Open menu` false)))))

(event `Key|Escape`
  (:`Pressed`
    (if (`KismetSystemLibrary.IsValid` (`self.Page`)) (`self.Close menu`) (else (`self.Open menu` false)))))
"""
answer = tool("Write", assetPath=HANDS, dsl=KEYS)
print("keys:", answer.get("revision"))
answer = tool("Write", assetPath=MENU, dsl=PAGE)
print("page:", answer.get("revision"))
now = tool("Read", assetPath=HANDS)
if "(`self.Open menu` true)" not in now["dsl"]:
    first = "(if (`self.IsLocalPlayerController`)\n"
    print("start:", tool("Edit", assetPath=HANDS, revision=now["revision"], edits=[{"oldString": first, "newString": first + "    (`self.Open menu` true)\n"}]).get("revision"))
print(script(f'import unreal\n[(unreal.BlueprintEditorLibrary.compile_blueprint(unreal.load_asset(p)), unreal.EditorAssetLibrary.save_asset(p))[1] for p in ("{HANDS}", "{MENU}")]'))
