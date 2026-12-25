# Standalone test configuration. Do not install this file into the full game.
init -1 python:
    gui.init(1536, 864)

define config.name = "HEA Character Test"
define config.version = "0.1.0"
define config.save_directory = "HEACharacterTest-v01"
define config.has_sound = False
define config.has_music = False
define config.has_voice = False
define config.main_menu_music = None
define config.window_title = "HEA Character Test"
define config.developer = False
define config.autosave_on_quit = False

init 10 python:
    hea_test_standalone = True
    config.layers = ["master", "transient", "screens", "overlay"]

screen main_menu():
    tag menu
    use hea_test_panel(standalone=True)

screen preferences():
    tag menu
    use hea_test_panel(standalone=True)
