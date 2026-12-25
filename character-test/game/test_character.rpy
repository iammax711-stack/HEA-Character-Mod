# Development-only checks. The APK builder excludes this file.
init python:
    def hea_headless_checks():
        previous_restart = renpy.restart_interaction
        renpy.restart_interaction = lambda: None
        try:
            assert len(hea_test_paths) == 6
            hea_test_reset()
            assert not persistent.hea_test_enabled
            hea_test_choose(0.48)
            assert persistent.hea_test_enabled and persistent.hea_test_hue == 0.48
            value = FieldValue(persistent, "hea_test_hue", range=1.0,
                               action=SetField(persistent, "hea_test_enabled", True))
            value.get_adjustment().change(0.61)
            assert abs(persistent.hea_test_hue - 0.61) < 0.001
            store.hea_test_frame = 36
            hea_test_step(1)
            assert store.hea_test_frame == 31
            hea_test_step(-1)
            assert store.hea_test_frame == 36
            for number in HEA_TEST_VIEWS:
                assert renpy.image_size(hea_test_paths[number]) == (1920, 1080)
                assert isinstance(hea_test_preview(number, True), Transform)
                displayable, redraw = hea_test_story_frame(0, 0, number)
                assert isinstance(displayable, Transform) and redraw is None
            hea_test_reset()
            assert not persistent.hea_test_enabled and persistent.hea_test_strength == 1.0
            print("HEADLESS CHECKS PASSED: presets, slider, navigation, six image hooks, scaled focus crops, reset")
        finally:
            renpy.restart_interaction = previous_restart
        return False

    renpy.arguments.register_command("hea-check", hea_headless_checks)

testsuite hea_character:
    before testcase:
        run Jump("start")
        pause 0.3
        run Function(hea_test_reset)

    testcase controls:
        assert eval (len(hea_test_paths) == 6)
        click id "hea_teal"
        assert eval persistent.hea_test_enabled
        assert eval (abs(persistent.hea_test_hue - 0.48) < 0.001)
        click id "hea_compare"
        assert eval hea_test_compare
        click id "hea_compare"
        assert eval (not hea_test_compare)
        click id "hea_focus"
        assert eval hea_test_focus
        click id "hea_focus"
        assert eval (not hea_test_focus)
        click id "hea_blue"
        assert eval (abs(persistent.hea_test_hue - 0.61) < 0.001)
        click id "hea_crimson"
        assert eval (abs(persistent.hea_test_hue - 0.99) < 0.001)
        click id "hea_reset"
        assert eval (not persistent.hea_test_enabled)

    testcase all_views:
        parameter number = [31, 32, 33, 34, 35, 36]
        run SetVariable("hea_test_frame", number)
        run SetVariable("hea_test_focus", False)
        run SetVariable("hea_test_compare", False)
        pause 0.25
        click id "hea_original"
        pause 0.15
        screenshot ("amy_%s_original.png" % number)
        click id "hea_teal"
        pause 0.15
        screenshot ("amy_%s_teal.png" % number)
        click id "hea_next"
        assert eval (hea_test_frame == (31 if number == 36 else number + 1))
        click id "hea_previous"
        assert eval (hea_test_frame == number)
        click id "hea_original"

    testcase zero_strength:
        click id "hea_teal"
        run SetField(persistent, "hea_test_strength", 0.0)
        pause 0.25
        screenshot "amy_zero_strength.png"
        click id "hea_original"
        pause 0.25
        screenshot "amy_zero_original.png"
        click id "hea_reset"
