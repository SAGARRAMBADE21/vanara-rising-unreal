"""The battle, step 6: its rules, the bars on the screen and the keys. Runs from outside, after battle/stubs.py: python battle/rules.py

Five ghouls come first. When two are left or when she walks up to it, the boss wakes. It wins who stands longest. R begins again.
Writes /Game/Battle/Hud (bars and words), BP_BattleHands (keys) and BP_BattleMode (who is left, who comes next)."""
from foes import FOE, HER, MODE, V
from make import HOME, effect, inside, not_playing, write

SKY = 2                                                                        # the light of the battle: 0 day, 1 sunrise, 2 sunset, 3 night, 4 northern lights
HANDS, HUD = HOME + "/BP_BattleHands", HOME + "/Hud"
PAGE = f'''
W = unreal.get_editor_subsystem(unreal.WidgetBlueprintEditorSubsystem)
color = lambda r, g, b, a=1.0: unreal.LinearColor(r, g, b, a)
page = unreal.load_asset("{HUD}") if store.does_asset_exist("{HUD}") else W.create_widget_blueprint("{HOME}", "Hud", unreal.UserWidget)
old = W.get_widgets(page).get_editor_property("widgets")
if len(old):
    W.remove_widget(page, old[0].get_editor_property("widget"))
def add(kind, name, home=None, variable=False, slot=None, **values):
    w = W.create_and_add_widget(page, kind, name, home, -1).get_editor_property("widget")
    w.set_editor_properties(values)
    if slot:
        w.get_editor_property("slot").set_editor_properties(slot)
    W.toggle_widget_as_variable(page, w, variable)
    return w
def brush(tint, round=0.0, line=None):
    b = unreal.SlateBrush()
    b.set_editor_properties(dict(tint_color=unreal.SlateColor(specified_color=tint), draw_as=unreal.SlateBrushDrawType.ROUNDED_BOX))
    o = unreal.SlateBrushOutlineSettings()
    o.set_editor_properties(dict(corner_radii=unreal.Vector4(round, round, round, round), rounding_type=unreal.SlateBrushRoundingType.FIXED_RADIUS, color=unreal.SlateColor(specified_color=line or color(0, 0, 0, 0)), width=1.5 if line else 0.0))
    b.set_editor_property("outline_settings", o)
    return b
def font(size, space=0):
    f = unreal.SlateFontInfo()
    f.set_editor_properties(dict(font_object=unreal.load_asset("/Engine/EngineFonts/Roboto"), typeface_font_name="Regular", size=size, letter_spacing=space))
    return f
def at(x0, y0, x1, y1, left, top, wide, high, ax=0.0, ay=0.0):
    a = unreal.AnchorData()
    a.set_editor_properties(dict(anchors=unreal.Anchors(minimum=unreal.Vector2D(x0, y0), maximum=unreal.Vector2D(x1, y1)), offsets=unreal.Margin(left, top, wide, high), alignment=unreal.Vector2D(ax, ay)))
    return dict(layout_data=a)
root = add(unreal.CanvasPanel, "Root")
def bar(name, tint, place, round):
    s = unreal.ProgressBarStyle()
    s.set_editor_properties(dict(background_image=brush(color(.01, .012, .01, .62), round, color(.8, .8, .7, .28)), fill_image=brush(tint, round), marquee_image=brush(tint, round)))
    return add(unreal.ProgressBar, name, root, True, place, widget_style=s, percent=1.0, fill_color_and_opacity=color(1, 1, 1))
SOFT, PALE = color(.9, .92, .86, .88), color(.95, .96, .9, 1)
def words(name, text, size, place, tint=SOFT, space=40, middle=True, variable=True):
    return add(unreal.TextBlock, name, root, variable, place, text=text, font=font(size, space), color_and_opacity=unreal.SlateColor(specified_color=tint), justification=unreal.TextJustify.CENTER if middle else unreal.TextJustify.LEFT,
        shadow_offset=unreal.Vector2D(1, 1.5), shadow_color_and_opacity=color(0, 0, 0, .7))
bar("Life", color(.16, .62, .24, .95), at(0, 1, 0, 1, 54, -74, 380, 15, 0, 0), 7.0)
words("Name", "PRINCESS", 12, at(0, 1, 0, 1, 56, -100, 300, 24), middle=False, space=180)
bar("Foe", color(.62, .13, .06, .95), at(.5, 0, .5, 0, 0, 66, 640, 13, .5, 0), 6.0)
words("FoeName", "THE UNDEAD", 14, at(.5, 0, .5, 0, 0, 34, 640, 28, .5, 0), space=260)
words("Left", "", 13, at(1, 0, 1, 0, -54, 40, 320, 26, 1, 0), space=80)
words("Keys", "Left mouse  sword     Right mouse  bow     Q  blade     Shift  dash     R  again", 11, at(.5, 1, .5, 1, 0, -46, 1100, 24, .5, 0), color(.9, .92, .86, .6), 60)
words("Big", "", 46, at(.5, .36, .5, .36, 0, 0, 1400, 90, .5, .5), PALE, 420)
words("Small", "", 15, at(.5, .36, .5, .36, 0, 64, 1400, 40, .5, .5), SOFT, 120)
add(unreal.Image, "Mark", root, True, at(.5, .5, .5, .5, 0, 0, 7, 7, .5, .5), brush=brush(color(.9, 1, .85, .9), 3.5))
edit.compile_blueprint(page)
store.save_asset("{HUD}", only_if_is_dirty=False)
str(W.get_widgets(page).get_editor_property("widgets").__len__())
'''
word = lambda name, text: f"(`TextBlock.SetText` (`{HUD}.{name}` page) {text})"
seen = lambda name, when: f'(`Widget.SetVisibility` (`{HUD}.{name}` page) (select `bool` {when} :`true` "HitTestInvisible" :`false` "Hidden" :!type "ESlateVisibility Enum"))'
KEYS = f'''
(event `self.ReceiveBeginPlay`
  (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_Default.IMC_Default" 0 (struct))
  (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_MouseLook.IMC_MouseLook" 0 (struct))
  (bind page (`|CreateWidget` "{HUD}.Hud_C" self))
  (set `self.Hud` page)
  (`UserWidget.AddToViewport` page 10)
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` self))

(event `Key|R`
  (:`Pressed`
    (`GameplayStatics.SetGlobalTimeDilation` 1.0)
    (`GameplayStatics.OpenLevel` (`GameplayStatics.GetCurrentLevelName`))))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (bind page (cast `{HUD}` (`self.Hud`) :!pure true))
  (bind her (cast `{HER}` (`self.K2_GetPawn`) :!pure true))
  (bind rules (cast `{MODE}` (`GameplayStatics.GetGameMode`) :!pure true))
  (if (and (`KismetSystemLibrary.IsValid` page) (`KismetSystemLibrary.IsValid` her) (`KismetSystemLibrary.IsValid` rules))
    (`ProgressBar.SetPercent` (`{HUD}.Life` page) (`{V}FInterpTo` (`ProgressBar.Percent` (`{HUD}.Life` page)) (/ (`{HER}.Health` her) 100.0) DeltaSeconds 9.0))
    (bind boss (cast `{FOE}` (`{MODE}.Boss` rules) :!pure true))
    (bind there (and (`{MODE}.Seen` rules) (`KismetSystemLibrary.IsValid` boss)))
    {seen("Foe", "there")}
    {seen("FoeName", "there")}
    (if there
      (`ProgressBar.SetPercent` (`{HUD}.Foe` page) (`{V}FInterpTo` (`ProgressBar.Percent` (`{HUD}.Foe` page)) (/ (`{FOE}.Health` boss) (`{FOE}.Most` boss)) DeltaSeconds 9.0)))
    {seen("Mark", f"(`{HER}.Bowing` her)")}
    {word("Left", "(`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` `GHOULS  ` (`KismetStringLibrary.Conv_IntToString` (`" + MODE + ".Ghouls` rules))))")}
    (if (`{HER}.Dead` her)
      {word("Big", '"SHE FELL"')}
      {word("Small", '"R  to fight again"')}
      (elif (`{MODE}.Won` rules)
        {word("Big", '"VICTORY"')}
        {word("Small", '"The Undead has fallen.   R  to fight again"')}))))
'''.replace("`GHOULS  `", '"GHOULS  "')

RULES = f'''
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  (`KismetSystemLibrary.DelayUntilNextTick`)
  (bind sky (cast `/Game/Sky/Sky` (`GameplayStatics.GetActorOfClass` "/Game/Sky/Sky.Sky_C") :!pure true))
  ; only here and now: the sky that the player chose and saved stays as it is
  (if (`KismetSystemLibrary.IsValid` sky)
    (`/Game/Sky/Sky.Choose` sky {SKY} 0.01))
  (for one (`GameplayStatics.GetAllActorsOfClass` "{FOE}.BP_Foe_C")
    (bind foe (cast `{FOE}` one :!pure true))
    (if (`{FOE}.Boss` foe)
      (set `self.Boss` one)
      (else
        (set `self.Ghouls` (+ (`self.Ghouls`) 1))))))

(event `BossSeen`
  (set `self.Seen` true))

(event `Fallen`
  (params (`Was Boss` :type Boolean))
  (if `Was Boss`
    (set `self.Won` true)
    (`KismetSystemLibrary.Delay` 0.7)
    (for one (`GameplayStatics.GetAllActorsOfClass` "{FOE}.BP_Foe_C")
      (bind foe (cast `{FOE}` one :!pure true))
      (if (not (`{FOE}.Dead` foe))
        (`{FOE}.Die` foe)))
    (else
      (set `self.Ghouls` (`{V}Max` (- (`self.Ghouls`) 1) 0))
      (if (and (<= (`self.Ghouls`) 2) (not (`self.Seen`)) (`KismetSystemLibrary.IsValid` (`self.Boss`)))
        (bind big (cast `{FOE}` (`self.Boss`) :!pure true))
        (if (not (`{FOE}.Awake` big))
          (`{FOE}.WakeUp` big))))))

; ghouls rise from the ground round the boss
(event `Call`
  (params (Many :type Integer) (Where :type "Vector Structure"))
  (for i (range Many)
    (bind way (`{V}RotateAngleAxis` (520 0 0) (+ (* (`{V}Conv_IntToDouble` i) 120.0) (`{V}RandomFloatInRange` -30.0 30.0)) (0 0 1)))
    (bind (found firm) (`KismetSystemLibrary.LineTraceSingle` (+ Where way (0 0 400)) (+ Where way (0 0 -600)) "TraceTypeQuery1" false _ "None" true))
    (bind (_a _b _c _d _e spot) (`GameplayStatics.BreakHitResult` found))
    (if firm
      {effect("Rise", "spot")}
      (bind new (`|SpawnActorFromClass` "{HOME}/BP_Ghoul.BP_Ghoul_C" (`{V}MakeTransform` (+ spot (0 0 86)) (`{V}MakeRotator` 0.0 0.0 (`{V}RandomFloatInRange` 0.0 360.0)) (1 1 1)) "AlwaysSpawn"))
      (`{FOE}.WakeUp` (cast `{FOE}` new :!pure true))
      (set `self.Ghouls` (+ (`self.Ghouls`) 1)))))
'''
NUMBERS = f'''
one = default("{MODE}")
one.set_editor_properties(dict(default_pawn_class=unreal.load_class(None, "{HER}.BP_Princess_C"), player_controller_class=unreal.load_class(None, "{HANDS}.BP_BattleHands_C")))
str(keep("{MODE}", "{HANDS}"))
'''

if __name__ == "__main__":
    not_playing()
    inside(PAGE)
    write(HANDS, KEYS)
    write(MODE, RULES)
    inside(NUMBERS)
