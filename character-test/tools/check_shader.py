"""Exercise the exact appearance shader in a headless EGL/OpenGL context."""

import ast
import json
from pathlib import Path
import struct
import textwrap

import moderngl
import numpy as np
from PIL import Image


def main():
    project = Path(__file__).resolve().parents[1]
    source = (project / "game" / "hea_character_test.rpy").read_text()
    init = source.split("init python:\n", 1)[1].split("\ninit 999 python:", 1)[0]
    tree = ast.parse(textwrap.dedent(init))
    registration = next(node for node in ast.walk(tree)
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "register_shader")
    parts = {kw.arg: ast.literal_eval(kw.value) for kw in registration.keywords}
    views = next(ast.literal_eval(node.value) for node in tree.body
                 if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "HEA_TEST_VIEWS" for t in node.targets))
    context = moderngl.create_context(standalone=True, backend="egl")
    vertex = """#version 330
        in vec2 position;
        out vec2 v_tex_coord;
        void main() {
            v_tex_coord = (position + 1.0) / 2.0;
            gl_Position = vec4(position, 0.0, 1.0);
        }
    """
    fragment = "#version 330\nuniform sampler2D tex0;\nout vec4 color;\n"
    fragment += parts["variables"].replace("varying ", "in ") + parts["fragment_functions"]
    fragment += "\nvoid main() { color = texture(tex0, v_tex_coord);\n"
    fragment += parts["fragment_350"].replace("gl_FragColor", "color") + "\n}"
    program = context.program(vertex_shader=vertex, fragment_shader=fragment)
    quad = context.buffer(struct.pack("<8f", -1, -1, 1, -1, -1, 1, 1, 1))
    vao = context.simple_vertex_array(program, quad, "position")
    program["tex0"].value = 0
    results = []
    for number in sorted(views):
        image = Image.open(project / "game" / "images" / f"v01_01-{number:03}.webp").convert("RGB")
        width, height = image.size
        framebuffer = context.simple_framebuffer(image.size, components=4)
        framebuffer.use()
        original = np.asarray(image).astype(np.int16)
        texture = context.texture(image.size, 3, image.tobytes(), alignment=1)
        texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        texture.use(0)
        box = views[number][0]
        program["u_hea_box"].value = box
        program["u_hea_hue"].value = 0.48
        program["u_hea_strength"].value = 0.0
        vao.render(moderngl.TRIANGLE_STRIP)
        unchanged = np.frombuffer(framebuffer.read(components=3, alignment=1), np.uint8).reshape(height, width, 3).astype(np.int16)
        assert np.max(np.abs(unchanged - original)) == 0, "Original comparison changed pixels."
        for name, hue in (("Teal", 0.48), ("Blue", 0.61), ("Crimson", 0.99)):
            program["u_hea_hue"].value = hue
            program["u_hea_strength"].value = 1.0
            vao.render(moderngl.TRIANGLE_STRIP)
            dyed = np.frombuffer(framebuffer.read(components=3, alignment=1), np.uint8).reshape(height, width, 3).astype(np.int16)
            changed = np.max(np.abs(dyed - original), axis=2) > 2
            y, x = np.where(changed)
            assert len(x) > 500, f"No visible clothing change in frame {number}."
            assert x.min() >= int(box[0] * width) - 1 and x.max() <= int(box[2] * width) + 1
            assert y.min() >= int(box[1] * height) - 1 and y.max() <= int(box[3] * height) + 1
            if number == 34:
                for px, py in ((922, 246), (1045, 492), (450, 400), (1210, 450)):
                    px, py = int(px * width / 1536), int(py * height / 864)
                    assert np.max(np.abs(dyed[py, px] - original[py, px])) == 0, "A skin/background sample changed."
            results.append({"frame": number, "preset": name, "changed_pixels": len(x),
                            "changed_bounds": [int(x.min()), int(y.min()), int(x.max()), int(y.max())]})
        texture.release()
        framebuffer.release()
    report = {"renderer": context.info["GL_RENDERER"], "checks": len(results),
              "zero_strength_preserves_original": True, "results": results}
    destination = project / "dist" / "shader-checks.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
