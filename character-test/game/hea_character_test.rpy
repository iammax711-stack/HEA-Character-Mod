# HEA one-character appearance test, v0.1.0.
# This file also works as an add-on in the original Ren'Py game directory.

define hea_test_standalone = False
default persistent.hea_test_enabled = False
default persistent.hea_test_hue = 0.48
default persistent.hea_test_strength = 1.0
default hea_test_frame = 34
default hea_test_focus = False
default hea_test_compare = False

init python:
    import os as _hea_os

    # Regions bound the original purple garment. Hue selection further limits
    # the effect to the fabric, preserving skin, hair, jeans, and other people.
    HEA_TEST_VIEWS = {
        31: ((0.50, 0.28, 0.81, 0.94), (735, 95, 545, 765)),
        32: ((0.74, 0.40, 0.88, 0.68), (1060, 235, 365, 610)),
        33: ((0.50, 0.39, 0.71, 0.72), (735, 85, 480, 779)),
        34: ((0.51, 0.41, 0.70, 0.86), (760, 115, 415, 749)),
        35: ((0.48, 0.39, 0.70, 0.90), (640, 110, 595, 754)),
        36: ((0.33, 0.29, 0.43, 0.53), (480, 115, 245, 680)),
    }
    hea_test_paths = {}

    renpy.register_shader("hea_test.clothing", variables="""
        uniform float u_hea_hue;
        uniform float u_hea_strength;
        uniform vec4 u_hea_box;
        varying vec2 v_tex_coord;
    """, fragment_functions="""
        vec3 hea_rgb_to_hsv(vec3 rgb) {
            float top = max(max(rgb.r, rgb.g), rgb.b);
            float bottom = min(min(rgb.r, rgb.g), rgb.b);
            float span = top - bottom;
            float hue = 0.0;
            if (span > 0.00001) {
                if (top == rgb.r) hue = (rgb.g - rgb.b) / span;
                else if (top == rgb.g) hue = 2.0 + (rgb.b - rgb.r) / span;
                else hue = 4.0 + (rgb.r - rgb.g) / span;
                hue = fract(hue / 6.0 + 1.0);
            }
            return vec3(hue, top > 0.00001 ? span / top : 0.0, top);
        }
        vec3 hea_hsv_to_rgb(vec3 hsv) {
            vec3 wheel = abs(fract(vec3(hsv.x, hsv.x + 0.66666667,
                                       hsv.x + 0.33333333)) * 6.0 - 3.0);
            return hsv.z * mix(vec3(1.0), clamp(wheel - 1.0, 0.0, 1.0), hsv.y);
        }
    """, fragment_350="""
        vec3 hea_rgb = gl_FragColor.rgb / max(gl_FragColor.a, 0.00001);
        vec3 hea_hsv = hea_rgb_to_hsv(hea_rgb);
        float hea_mask = smoothstep(0.72, 0.78, hea_hsv.x)
            * (1.0 - smoothstep(0.94, 0.985, hea_hsv.x))
            * smoothstep(0.10, 0.22, hea_hsv.y);
        hea_mask *= step(u_hea_box.x, v_tex_coord.x)
            * step(v_tex_coord.x, u_hea_box.z)
            * step(u_hea_box.y, v_tex_coord.y)
            * step(v_tex_coord.y, u_hea_box.w);
        hea_hsv.x = fract(u_hea_hue + 0.15 * (hea_hsv.x - 0.84) + 1.0);
        vec3 hea_dyed = hea_hsv_to_rgb(hea_hsv);
        gl_FragColor.rgb = mix(hea_rgb, hea_dyed,
            hea_mask * u_hea_strength) * gl_FragColor.a;
    """)

    def hea_test_choose(hue=None):
        persistent.hea_test_enabled = hue is not None
        if hue is not None:
            persistent.hea_test_hue = hue
        store.hea_test_compare = False
        renpy.save_persistent()
        renpy.restart_interaction()

    def hea_test_reset():
        persistent.hea_test_hue = 0.48
        persistent.hea_test_strength = 1.0
        hea_test_choose(None)

    def hea_test_step(direction):
        numbers = sorted(HEA_TEST_VIEWS)
        store.hea_test_frame = numbers[(numbers.index(store.hea_test_frame) + direction) % len(numbers)]
        renpy.restart_interaction()

    def hea_test_image(number, original=False):
        path = hea_test_paths.get(number)
        if path is None:
            return Solid("#141d2a")
        if original or not persistent.hea_test_enabled:
            return Image(path)
        return Transform(
            path, mesh=True, shader="hea_test.clothing",
            u_hea_hue=float(persistent.hea_test_hue),
            u_hea_strength=float(persistent.hea_test_strength),
            u_hea_box=HEA_TEST_VIEWS[number][0],
        )

    def hea_test_preview(number, focus=False, original=False):
        image = hea_test_image(number, original)
        if focus:
            path = hea_test_paths.get(number)
            if path:
                width, height = renpy.image_size(path)
                x, y, w, h = HEA_TEST_VIEWS[number][1]
                crop = (int(x * width / 1536), int(y * height / 864),
                        int(w * width / 1536), int(h * height / 864))
                return Transform(image, crop=crop)
        return image

    def hea_test_story_frame(st, at, number):
        return hea_test_image(number), None

init 999 python:
    for _hea_number in HEA_TEST_VIEWS:
        _hea_basename = "v01_01-%03d.webp" % _hea_number
        _hea_matches = [p for p in renpy.list_files()
                        if _hea_os.path.basename(p).lower() == _hea_basename]
        if len(_hea_matches) == 1:
            hea_test_paths[_hea_number] = _hea_matches[0]
            renpy.image("v01_01-%03d" % _hea_number,
                        DynamicDisplayable(hea_test_story_frame, _hea_number))
    if not hea_test_standalone and "hea_test_launcher" not in config.always_shown_screens:
        config.always_shown_screens.append("hea_test_launcher")

style hea_test_text is text:
    font "DejaVuSans.ttf"
    size 22
    color "#e9edf4"
    outlines []

style hea_test_button is button:
    background Solid("#243145")
    hover_background Solid("#354b62")
    selected_background Solid("#176b64")
    padding (18, 13)

style hea_test_button_text is hea_test_text:
    size 22
    xalign 0.5
    yalign 0.5
    hover_color "#ffffff"
    selected_color "#ffffff"

style hea_test_bar is bar:
    left_bar Solid("#43cbb3")
    right_bar Solid("#334056")
    thumb Solid("#ffffff", xsize=16, ysize=32)
    thumb_shadow None
    ysize 32
    xsize 332

screen hea_test_launcher():
    zorder 900
    if not renpy.get_screen("hea_character_test"):
        textbutton "Character Test":
            style "hea_test_button"
            text_style "hea_test_button_text"
            xalign 0.985
            yalign 0.025
            action ShowMenu("hea_character_test")

screen hea_character_test():
    tag menu
    use hea_test_panel()

screen hea_test_panel(standalone=False):
    modal True
    style_prefix "hea_test"
    add Solid("#0c121e")
    fixed:
        xysize (1536, 864)
        xalign 0.5
        yalign 0.5
        at Transform(zoom=min(config.screen_width / 1536.0, config.screen_height / 864.0))

        text "CHARACTER TEST" xpos 34 ypos 28 size 18 color "#43cbb3" kerning 3
        text "Amy's appearance" xpos 32 ypos 59 size 38 bold True
        text "One character. Six views." xpos 34 ypos 109 size 20 color "#a2afc1"

        textbutton ("Exit" if standalone else "Back"):
            xpos 1382 ypos 46 xsize 120
            action (Quit(confirm=False) if standalone else Return())

        frame:
            xpos 32 ypos 155 xysize (1040, 585)
            background Solid("#141d2a")
            padding (0, 0)
            add hea_test_preview(hea_test_frame, hea_test_focus, hea_test_compare):
                xysize (1040, 585)
                fit "contain"
                xalign 0.5
                yalign 0.5
            if hea_test_compare:
                frame:
                    xpos 18 ypos 18 background Solid("#0c121edd") padding (16, 8)
                    text "ORIGINAL" size 18 color "#ffffff"

        frame:
            xpos 1102 ypos 155 xysize (400, 585)
            background Solid("#172131")
            padding (26, 23)
            vbox:
                spacing 12
                text "CLOTHING COLOR" size 18 color "#a2afc1" kerning 2
                grid 2 2:
                    spacing 10
                    textbutton "Original" id "hea_original":
                        xsize 168 ysize 57
                        selected not persistent.hea_test_enabled
                        action Function(hea_test_choose)
                    textbutton "Teal" id "hea_teal":
                        xsize 168 ysize 57
                        selected persistent.hea_test_enabled and abs(persistent.hea_test_hue - 0.48) < 0.005
                        action Function(hea_test_choose, 0.48)
                    textbutton "Blue" id "hea_blue":
                        xsize 168 ysize 57
                        selected persistent.hea_test_enabled and abs(persistent.hea_test_hue - 0.61) < 0.005
                        action Function(hea_test_choose, 0.61)
                    textbutton "Crimson" id "hea_crimson":
                        xsize 168 ysize 57
                        selected persistent.hea_test_enabled and abs(persistent.hea_test_hue - 0.99) < 0.005
                        action Function(hea_test_choose, 0.99)
                null height 2
                text "Fine-tune color" size 21
                bar id "hea_hue" value FieldValue(persistent, "hea_test_hue", range=1.0, action=SetField(persistent, "hea_test_enabled", True))
                text "Color strength" size 21
                bar id "hea_strength" value FieldValue(persistent, "hea_test_strength", range=1.0, action=SetField(persistent, "hea_test_enabled", True))
                textbutton ("Show full scene" if hea_test_focus else "Focus on Amy"):
                    id "hea_focus"
                    xsize 348 ysize 54
                    action ToggleVariable("hea_test_focus")
                textbutton ("Viewing original" if hea_test_compare else "Compare original"):
                    id "hea_compare"
                    xsize 348 ysize 54
                    selected hea_test_compare
                    action ToggleVariable("hea_test_compare")
                textbutton "Reset appearance":
                    id "hea_reset"
                    xsize 348 ysize 54
                    action Function(hea_test_reset)

        hbox:
            xpos 32 ypos 760 spacing 14
            textbutton "Previous" id "hea_previous":
                xsize 170 ysize 57
                action Function(hea_test_step, -1)
            frame:
                xysize (132, 57) background None padding (0, 0)
                text "[hea_test_frame - 30] / 6" xalign 0.5 yalign 0.5 size 24
            textbutton "Next" id "hea_next":
                xsize 170 ysize 57
                action Function(hea_test_step, 1)
        text "Appearance test v0.1" xpos 1105 ypos 778 size 19 color "#8595ab"
    key "game_menu" action (Quit(confirm=False) if standalone else Return())
