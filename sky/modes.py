"""The five skies in numbers. Everything the sky actor changes stands here, one row for each sky; None = what the level itself has (so Day stays as it is).
Headings are degrees to the right of the view at the start of the game, heights are degrees above the ground.
Mountains stand 13 to 40 degrees high round the lake. Only the two ends of the valley are open: 4.5 degrees in the east-southeast, where the river leaves (heading 124 to 129), and 8.4 degrees in the west (heading -56).
So the sun rises and sets there; anywhere else it would shine through a mountain."""
MODES = ("Day", "Sunrise", "Sunset", "Night", "Northern Lights")
ROWS = dict(                        # Day, Sunrise, Sunset, Night, Northern Lights
    sun_high=(None, 8.0, 10.5, -14, -14),
    sun_heading=(None, 126.3, -55.7, -60, -60),
    sun_lux=(None, 90000, 90000, 0, 0),
    sun_r=(1, 1.00, 1.00, 1, 1),
    sun_g=(1, 0.93, 0.86, 1, 1),
    sun_b=(1, 0.90, 0.80, 1, 1),
    sun_mist=(None, 0.55, 0.45, 0, 0),              # how much the mist shines in the sun: sun rays
    moon_lux=(0, 0, 0, 2400, 0),                  # far more than the real moon: Unreal remembers bounced light for a while, and against a real night the rest of the day would glow for minutes
    moon_mist=(0, 0, 0, 0.6, 0),
    mist=(None, 0.0045, 0.0040, 0.0026, 0.0020),
    low_mist=(None, 0.045, 0.022, 0.018, 0.012),
    sky_light=(None, 1.0, 1.0, 3.4, 5.5),
    air=(1, 1, 1, 0.22, 0.18),                      # brightness of the air itself behind stars and clouds
    stars=(0, 0, 0, 0.75, 1),                       # they fade during the change to sunrise; once the sun is up none is left
    milky=(0, 0, 0, 0.30, 0.25),
    moon=(0, 0, 0, 1, 0),                           # none with the northern lights: a bright moon would wash them out (owner's decision)
    lights=(0, 0, 0, 0, 1),
    low_r=(0, 0, 0, 0.040, 0.026), low_g=(0, 0, 0, 0.082, 0.062), low_b=(0, 0, 0, 0.175, 0.125),
    high_r=(0, 0, 0, 0.011, 0.008), high_g=(0, 0, 0, 0.028, 0.023), high_b=(0, 0, 0, 0.085, 0.066),
    cover=(-0.2, -0.16, -0.12, -0.26, -0.36),       # clouds: how much of the sky, how thick
    thick=(0.008, 0.007, 0.008, 0.0045, 0.003),
    look_sunrise=(0, 1, 0, 0, 0), look_sunset=(0, 0, 1, 0, 0), look_night=(0, 0, 0, 1, 0), look_lights=(0, 0, 0, 0, 1))
NAMES = list(ROWS)
MOON = dict(heading=-20.0, high=20.5)                # clear of the peaks, which reach 15 degrees there
CLIMB = (125000.0, 195000.0, 27.0)                # by Day the sun climbs to this height (degrees) while the figure walks east between these two places (cm, x in the level): the valley mouth lies behind mountains
part = lambda r, g, b, w: [r, g, b, w]
night = dict(auto_exposure_min_brightness=8.0, auto_exposure_max_brightness=10.2, auto_exposure_bias=-0.65, white_temp=6500.0, color_saturation=part(1, 1, 1, 0.74), color_contrast=part(1, 1, 1, 1.06),
             color_gain_shadows=part(.86, .97, 1.18, 1), color_gain_highlights=part(.97, 1, 1.05, 1), bloom_intensity=0.55, vignette_intensity=0.4, film_grain_intensity=0.04)
LOOKS = dict(
    look_sunrise=dict(auto_exposure_min_brightness=8.5, auto_exposure_max_brightness=14.0, auto_exposure_bias=-0.5, white_temp=6500.0, color_saturation=part(1, 1, 1, 1.04), color_contrast=part(1, 1, 1, 1.03),
                      color_gain_shadows=part(.98, .98, 1.10, 1), color_gain_highlights=part(1.05, 1, .95, 1), bloom_intensity=0.5),
    look_sunset=dict(auto_exposure_min_brightness=8.0, auto_exposure_max_brightness=14.0, auto_exposure_bias=-0.65, white_temp=6250.0, color_saturation=part(1, 1, 1, 1.06), color_contrast=part(1, 1, 1, 1.08),
                     color_gain_shadows=part(.90, .93, 1.22, 1), color_gain_highlights=part(1.04, 1, .95, 1), bloom_intensity=0.5),
    look_night=night, look_lights=dict(night, auto_exposure_min_brightness=8.2, color_saturation=part(1, 1, 1, 0.92), color_gain_shadows=part(.94, .99, 1.08, 1)))
TABLE = [float("nan") if ROWS[n][m] is None else float(ROWS[n][m]) for m in range(5) for n in NAMES]          # five rows one after the other
