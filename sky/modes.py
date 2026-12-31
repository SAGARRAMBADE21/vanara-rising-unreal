"""The five skies in numbers. Everything the sky actor changes stands here, one row for each sky; None = what the level itself has (so Day stays as it is).
Headings are degrees to the right of the view at the start of the game, heights are degrees above the ground."""
MODES = ("Day", "Sunrise", "Sunset", "Night", "Northern Lights")
ROWS = dict(                        # Day, Sunrise, Sunset, Night, Northern Lights
    sun_high=(None, 6.5, 4.0, -14, -14),
    sun_heading=(None, 20, -24, -60, -60),
    sun_lux=(None, 90000, 90000, 0, 0),
    sun_r=(1, 1.00, 1.00, 1, 1),
    sun_g=(1, 0.93, 0.86, 1, 1),
    sun_b=(1, 0.90, 0.80, 1, 1),
    sun_mist=(None, 0.55, 0.45, 0, 0),              # how much the mist shines in the sun: sun rays
    moon_lux=(0, 0, 0, 12, 7),
    moon_mist=(0, 0, 0, 0.6, 0.35),
    mist=(None, 0.0045, 0.0040, 0.0026, 0.0020),
    low_mist=(None, 0.045, 0.022, 0.018, 0.012),
    sky_light=(None, 1.0, 1.0, 1.5, 1.6),
    air=(1, 1, 1, 0.22, 0.18),                      # brightness of the air itself behind stars and clouds
    stars=(0, 14, 0, 0.8, 0.8),                     # in the light of the sunrise only the brightest are left
    milky=(0, 0, 0, 1, 0.55),
    moon=(0, 0, 0, 1, 0.8),
    lights=(0, 0, 0, 0, 1),
    low_r=(0, 0, 0, 0.030, 0.022), low_g=(0, 0, 0, 0.060, 0.050), low_b=(0, 0, 0, 0.135, 0.105),
    high_r=(0, 0, 0, 0.008, 0.006), high_g=(0, 0, 0, 0.020, 0.018), high_b=(0, 0, 0, 0.062, 0.050),
    cover=(-0.2, -0.16, -0.12, -0.26, -0.36),       # clouds: how much of the sky, how thick
    thick=(0.008, 0.007, 0.008, 0.0045, 0.003),
    look_sunrise=(0, 1, 0, 0, 0), look_sunset=(0, 0, 1, 0, 0), look_night=(0, 0, 0, 1, 0), look_lights=(0, 0, 0, 0, 1))
NAMES = list(ROWS)
MOON = dict(heading=13.0, high=17.0)
part = lambda r, g, b, w: [r, g, b, w]
night = dict(auto_exposure_min_brightness=2.4, auto_exposure_max_brightness=4.0, auto_exposure_bias=-0.75, white_temp=6500.0, color_saturation=part(1, 1, 1, 1.05), color_contrast=part(1, 1, 1, 1.08),
             color_gain_shadows=part(.86, .97, 1.18, 1), color_gain_highlights=part(.97, 1, 1.05, 1), bloom_intensity=0.55, vignette_intensity=0.4, film_grain_intensity=0.04)
LOOKS = dict(
    look_sunrise=dict(auto_exposure_min_brightness=8.5, auto_exposure_max_brightness=14.0, auto_exposure_bias=-0.5, white_temp=6500.0, color_saturation=part(1, 1, 1, 1.04), color_contrast=part(1, 1, 1, 1.03),
                      color_gain_shadows=part(.98, .98, 1.10, 1), color_gain_highlights=part(1.05, 1, .95, 1), bloom_intensity=0.5),
    look_sunset=dict(auto_exposure_min_brightness=8.0, auto_exposure_max_brightness=14.0, auto_exposure_bias=-0.65, white_temp=6500.0, color_saturation=part(1, 1, 1, 1.10), color_contrast=part(1, 1, 1, 1.10),
                     color_gain_shadows=part(.96, .93, 1.16, 1), color_gain_highlights=part(1.06, 1, .92, 1), bloom_intensity=0.5),
    look_night=night, look_lights=dict(night, auto_exposure_bias=-0.6, color_saturation=part(1, 1, 1, 1.12), color_gain_shadows=part(.88, 1.02, 1.10, 1)))
TABLE = [float("nan") if ROWS[n][m] is None else float(ROWS[n][m]) for m in range(5) for n in NAMES]          # five rows one after the other
