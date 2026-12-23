"""OpenGL.GL, OpenGL.GLU and a little OpenGL.GLUT for Game Studio, using WebGL 2.

PyOpenGL needs a desktop graphics driver, so it cannot run in a browser. This
module provides the parts beginners use under the same names: the classic
glBegin/glEnd style (emulated with one shader) and basic modern OpenGL (shaders,
buffers, vertex arrays, textures). Anything missing raises NotImplementedError
with the name of the call instead of quietly drawing nothing.

It runs in the Studio worker only. The page still receives plain RGBA frames.
"""
import array
import ctypes
import math
import re
import sys
import types

import js
from pyodide.ffi import jsnull, to_js

_api = {}          # Every public gl*/GL_* name.
_glu = {}
_glut = {}
_gl = None         # The WebGL 2 context, created by pygame.display.set_mode().


class GLError(Exception):
    pass


def _public(fn):
    _api[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------------------
# Constants. WebGL already defines the modern ones; the rest are listed here.
# ---------------------------------------------------------------------------
_LEGACY = dict(
    QUADS=0x0007, QUAD_STRIP=0x0008, POLYGON=0x0009, TRUE=1, FALSE=0,
    MODELVIEW=0x1700, PROJECTION=0x1701, TEXTURE=0x1702, MATRIX_MODE=0x0BA0,
    MODELVIEW_MATRIX=0x0BA6, PROJECTION_MATRIX=0x0BA7, TEXTURE_MATRIX=0x0BA8,
    LIGHTING=0x0B50, LIGHT_MODEL_LOCAL_VIEWER=0x0B51, LIGHT_MODEL_TWO_SIDE=0x0B52,
    LIGHT_MODEL_AMBIENT=0x0B53, SHADE_MODEL=0x0B54, COLOR_MATERIAL=0x0B57,
    FOG=0x0B60, FOG_DENSITY=0x0B62, FOG_START=0x0B63, FOG_END=0x0B64,
    FOG_MODE=0x0B65, FOG_COLOR=0x0B66, NORMALIZE=0x0BA1, RESCALE_NORMAL=0x803A,
    ALPHA_TEST=0x0BC0, AMBIENT=0x1200, DIFFUSE=0x1201, SPECULAR=0x1202,
    POSITION=0x1203, SPOT_DIRECTION=0x1204, SPOT_EXPONENT=0x1205, SPOT_CUTOFF=0x1206,
    CONSTANT_ATTENUATION=0x1207, LINEAR_ATTENUATION=0x1208, QUADRATIC_ATTENUATION=0x1209,
    EMISSION=0x1600, SHININESS=0x1601, AMBIENT_AND_DIFFUSE=0x1602,
    FLAT=0x1D00, SMOOTH=0x1D01, EXP=0x0800, EXP2=0x0801,
    COMPILE=0x1300, COMPILE_AND_EXECUTE=0x1301,
    POINT=0x1B00, LINE=0x1B01, FILL=0x1B02, POLYGON_MODE=0x0B40,
    TEXTURE_ENV=0x2300, TEXTURE_ENV_MODE=0x2200, MODULATE=0x2100, DECAL=0x2101,
    CLAMP=0x2900, CLAMP_TO_BORDER=0x812D, GENERATE_MIPMAP=0x8191,
    VERTEX_ARRAY=0x8074, NORMAL_ARRAY=0x8075, COLOR_ARRAY=0x8076, TEXTURE_COORD_ARRAY=0x8078,
    PERSPECTIVE_CORRECTION_HINT=0x0C50, POINT_SMOOTH_HINT=0x0C51, LINE_SMOOTH_HINT=0x0C52,
    POLYGON_SMOOTH_HINT=0x0C53, FOG_HINT=0x0C54, POINT_SMOOTH=0x0B10, LINE_SMOOTH=0x0B20,
    POLYGON_SMOOTH=0x0B41, LINE_STIPPLE=0x0B24, MULTISAMPLE=0x809D, TEXTURE_1D=0x0DE0,
    DOUBLE=0x140A, BGR=0x80E0, BGRA=0x80E1, ALL_ATTRIB_BITS=0xFFFFFFFF, ENABLE_BIT=0x2000,
    CURRENT_BIT=0x0001, LIGHTING_BIT=0x0040, TEXTURE_BIT=0x00040000, POLYGON_BIT=0x0008,
    LINE_BIT=0x0004, POINT_BIT=0x0002, TRANSFORM_BIT=0x1000, VIEWPORT_BIT=0x0800,
    EXTENSIONS=0x1F03, PROGRAM_POINT_SIZE=0x8642, VERTEX_PROGRAM_POINT_SIZE=0x8642,
    GEOMETRY_SHADER=0x8DD9, CURRENT_COLOR=0x0B00, FRAMEBUFFER_SRGB=0x8DB9, MAX_LIGHTS=0x0D31,
)
if not hasattr(js, "WebGL2RenderingContext"):
    raise ImportError("This browser does not support WebGL 2, which 3D games need. Try a current version of Chrome, Edge or Firefox.")
for _name in js.Object.keys(js.WebGL2RenderingContext):
    _value = getattr(js.WebGL2RenderingContext, _name)
    if isinstance(_value, (int, float)) and _name.isupper():
        _api["GL_" + _name] = int(_value)
for _name, _value in _LEGACY.items():
    _api["GL_" + _name] = _value
for _index in range(8):
    _api[f"GL_LIGHT{_index}"] = 0x4000 + _index
    _api[f"GL_CLIP_PLANE{_index}"] = 0x3000 + _index


class _Constants:
    def __getattr__(self, name):
        try:
            return _api["GL_" + name]
        except KeyError:
            raise AttributeError(name) from None


C = _Constants()
_LIGHT0 = 0x4000

_ctypes_names = dict(
    GLfloat=ctypes.c_float, GLdouble=ctypes.c_double, GLint=ctypes.c_int, GLuint=ctypes.c_uint,
    GLubyte=ctypes.c_ubyte, GLbyte=ctypes.c_byte, GLshort=ctypes.c_short, GLushort=ctypes.c_ushort,
    GLboolean=ctypes.c_ubyte, GLenum=ctypes.c_uint, GLsizei=ctypes.c_int, GLvoidp=ctypes.c_void_p,
)
_api.update(_ctypes_names)
for _size in (2, 3, 4, 16):
    _api[f"GLfloat_{_size}"] = ctypes.c_float * _size


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
_IDENTITY = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


def _mul(a, b):
    """Multiply two column-major 4x4 matrices."""
    a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12, a13, a14, a15 = a
    out = []
    for i in (0, 4, 8, 12):
        x, y, z, w = b[i], b[i + 1], b[i + 2], b[i + 3]
        out += (a0 * x + a4 * y + a8 * z + a12 * w, a1 * x + a5 * y + a9 * z + a13 * w,
                a2 * x + a6 * y + a10 * z + a14 * w, a3 * x + a7 * y + a11 * z + a15 * w)
    return tuple(out)


def _transform(m, v):
    return tuple(m[i] * v[0] + m[i + 4] * v[1] + m[i + 8] * v[2] + m[i + 12] * v[3] for i in range(4))


def _flat(data):
    """Flatten nested lists, tuples, ctypes arrays and NumPy arrays to a list."""
    if hasattr(data, "ravel"):
        return data.ravel().tolist()
    if isinstance(data, (int, float)):
        return [data]
    out = []
    for item in data:
        if hasattr(item, "__len__"):
            out.extend(_flat(item))
        else:
            out.append(item)
    return out


def _f32(data):
    return to_js(array.array("f", _flat(data)))


def _i32(data):
    return to_js(array.array("i", [int(value) for value in _flat(data)]))


_CODES = {0x1400: "b", 0x1401: "B", 0x1402: "h", 0x1403: "H", 0x1404: "i", 0x1405: "I", 0x1406: "f", 0x140A: "d"}
_NUMPY = {"b": "int8", "B": "uint8", "h": "int16", "H": "uint16", "i": "int32", "I": "uint32", "f": "float32", "d": "float64"}


def _raw(data, kind=None):
    """Return the bytes of array-like data. Plain lists use the given GL type."""
    if isinstance(data, (bytes, bytearray)):
        return bytes(data)
    code = _CODES.get(kind, "f")
    if hasattr(data, "astype"):
        return (data.astype(_NUMPY[code]) if kind is not None else data).tobytes()
    if isinstance(data, array.array):
        return data.tobytes()
    if isinstance(data, (ctypes.Array, memoryview)):
        return bytes(data)
    values = _flat(data)
    return array.array(code, values if code in "fd" else [int(value) for value in values]).tobytes()


def _offset(pointer):
    """Return a byte offset for None, integers and ctypes.c_void_p, else None."""
    if pointer is None:
        return 0
    if isinstance(pointer, ctypes.c_void_p):
        return pointer.value or 0
    if isinstance(pointer, int):
        return pointer
    return None


def _matrix_result(values):
    rows = [list(values[i:i + 4]) for i in range(0, 16, 4)]
    numpy = sys.modules.get("numpy")
    return numpy.array(rows, dtype="float32") if numpy else rows


def _context():
    if _gl is None:
        raise GLError("Open a 3D window first: pygame.display.set_mode(size, OPENGL | DOUBLEBUF)")
    return _gl


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
def _new_light(index):
    white = (1.0, 1.0, 1.0, 1.0) if index == 0 else (0.0, 0.0, 0.0, 1.0)
    return dict(amb=(0.0, 0.0, 0.0, 1.0), dif=white, spe=white, pos=(0.0, 0.0, 1.0, 0.0),
                dir=(0.0, 0.0, -1.0), exp=0.0, cut=180.0, att=[1.0, 0.0, 0.0])


class _State:
    pass


S = _State()


def _reset_state(width, height):
    S.size = (width, height)
    S.mode = C.MODELVIEW
    S.stacks = {C.MODELVIEW: [_IDENTITY], C.PROJECTION: [_IDENTITY], C.TEXTURE: [_IDENTITY]}
    S.on = set()
    S.lights = [_new_light(index) for index in range(8)]
    S.scene = (0.2, 0.2, 0.2, 1.0)
    S.material = dict(amb=(0.2, 0.2, 0.2, 1.0), dif=(0.8, 0.8, 0.8, 1.0), spe=(0.0, 0.0, 0.0, 1.0),
                      emi=(0.0, 0.0, 0.0, 1.0), shi=0.0)
    S.color_material = C.AMBIENT_AND_DIFFUSE
    S.shade = C.SMOOTH
    S.fog = dict(mode=C.EXP, density=1.0, start=0.0, end=1.0, color=(0.0, 0.0, 0.0, 0.0))
    S.alpha = (C.ALWAYS, 0.0)
    S.env = C.MODULATE
    S.point = 1.0
    S.polygon = C.FILL
    # Current colour (4), normal (3) and texture coordinate (2).
    S.cur = (1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    S.begin = None
    S.verts = []
    S.known = set()
    S.lists, S.recording, S.record_id, S.record_run = {}, None, 0, False
    S.objects = {kind: {} for kind in ("buffer", "texture", "vao", "shader", "program", "framebuffer", "renderbuffer")}
    S.next_id = 1
    S.uniforms, S.uniform_ids = {}, {}
    S.program = S.vao = S.array_buffer = 0
    S.elements = {0: 0}
    S.element_data = {}
    S.client = {}
    S.client_on = set()
    S.legacy_programs = {}
    S.sources, S.kinds = {}, {}
    S.mipmap = set()
    S.bound_texture = 0
    S.raster = (0.0, 0.0)
    S.attribs = []
    S.index_cache = {}
    S.shapes = {}
    S.fixed = {}
    S.dirty = True
    S.warned = set()


def create(width, height):
    """Called by the Studio's pygame.display.set_mode() for OPENGL windows."""
    global _gl
    context = js.studio_gl_create(width, height)
    if not context:
        raise GLError("This browser does not support WebGL 2, which 3D games need. Try a current version of Chrome, Edge or Firefox.")
    _gl = context
    _reset_state(width, height)
    S.immediate_vao, S.client_vao = _gl.createVertexArray(), _gl.createVertexArray()
    S.stream, S.index_stream = _gl.createBuffer(), _gl.createBuffer()
    S.client_buffers = [_gl.createBuffer() for _ in range(4)]
    _gl.viewport(0, 0, width, height)


def present():
    """Send the finished picture to the page and report GL errors once."""
    code = _gl.getError()
    if code and code not in S.warned:
        S.warned.add(code)
        name = next((key for key, value in _api.items() if value == code and "INVALID" in key), hex(code))
        print(f"OpenGL reported {name}. Something was drawn with settings that do not fit together.")
    js.studio_gl_present()


# ---------------------------------------------------------------------------
# The classic (fixed-function) pipeline as one shader
# ---------------------------------------------------------------------------
_VERTEX = """#version 300 es
precision highp float;
layout(location=0) in vec4 a_pos; layout(location=1) in vec4 a_col;
layout(location=2) in vec3 a_nrm; layout(location=3) in vec4 a_uv;
struct Light { vec4 amb, dif, spe, pos; vec3 dir, att; vec2 spot; };
uniform mat4 u_mv, u_p, u_t; uniform Light u_light[8]; uniform bool u_on[8];
uniform bool u_lighting, u_normalize; uniform int u_colormat; uniform float u_point;
uniform vec4 m_amb, m_dif, m_spe, m_emi, u_scene; uniform float m_shi;
FLAT out vec4 v_col; out vec2 v_uv; out float v_eye;
void main() {
  vec4 eye = u_mv * a_pos; gl_Position = u_p * eye; gl_PointSize = u_point;
  v_eye = abs(eye.z); v_uv = (u_t * a_uv).xy; v_col = a_col;
  if (!u_lighting) return;
  vec4 amb = (u_colormat == 1 || u_colormat == 3) ? a_col : m_amb;
  vec4 dif = (u_colormat == 2 || u_colormat == 3) ? a_col : m_dif;
  vec4 spe = u_colormat == 4 ? a_col : m_spe, emi = u_colormat == 5 ? a_col : m_emi;
  vec3 n = transpose(inverse(mat3(u_mv))) * a_nrm;
  if (u_normalize && dot(n, n) > 0.0) n = normalize(n);
  vec3 sum = emi.rgb + amb.rgb * u_scene.rgb;
  for (int i = 0; i < 8; i++) {
    if (!u_on[i]) continue;
    vec3 l = u_light[i].pos.w == 0.0 ? u_light[i].pos.xyz : u_light[i].pos.xyz / u_light[i].pos.w - eye.xyz;
    float d = length(l), att = 1.0; l = d > 0.0 ? l / d : vec3(0.0, 0.0, 1.0);
    if (u_light[i].pos.w != 0.0) {
      att = 1.0 / max(u_light[i].att.x + u_light[i].att.y * d + u_light[i].att.z * d * d, 1e-6);
      if (u_light[i].spot.x < 180.0) {
        float c = dot(-l, normalize(u_light[i].dir));
        att *= c < cos(radians(u_light[i].spot.x)) ? 0.0 : pow(max(c, 0.0), u_light[i].spot.y);
      }
    }
    float nl = max(dot(n, l), 0.0);
    vec3 part = amb.rgb * u_light[i].amb.rgb + nl * dif.rgb * u_light[i].dif.rgb;
    if (nl > 0.0) {
      float nh = max(dot(n, normalize(l + vec3(0.0, 0.0, 1.0))), 0.0);
      part += (m_shi == 0.0 ? 1.0 : pow(nh, m_shi)) * spe.rgb * u_light[i].spe.rgb;
    }
    sum += att * part;
  }
  v_col = vec4(clamp(sum, 0.0, 1.0), dif.a);
}"""
_FRAGMENT = """#version 300 es
precision highp float;
FLAT in vec4 v_col; in vec2 v_uv; in float v_eye; out vec4 color;
uniform sampler2D u_tex; uniform bool u_textured; uniform int u_env, u_alpha, u_fog;
uniform float u_ref; uniform vec3 u_fogv; uniform vec4 u_fogc;
void main() {
  color = v_col;
  if (u_textured) {
    vec4 t = texture(u_tex, v_uv);
    color = u_env == 0 ? color * t : u_env == 1 ? t : vec4(mix(color.rgb, t.rgb, t.a), color.a);
  }
  float a = color.a;
  if (u_alpha == 0 || (u_alpha == 1 && !(a < u_ref)) || (u_alpha == 2 && a != u_ref) ||
      (u_alpha == 3 && !(a <= u_ref)) || (u_alpha == 4 && !(a > u_ref)) ||
      (u_alpha == 5 && a == u_ref) || (u_alpha == 6 && !(a >= u_ref))) discard;
  if (u_fog > 0) {
    float x = u_fogv.x * v_eye;
    float f = u_fog == 1 ? (u_fogv.z - v_eye) / (u_fogv.z - u_fogv.y) : u_fog == 2 ? exp(-x) : exp(-x * x);
    color.rgb = mix(u_fogc.rgb, color.rgb, clamp(f, 0.0, 1.0));
  }
}"""


def _build(vertex, fragment):
    program = _gl.createProgram()
    for kind, source in ((C.VERTEX_SHADER, vertex), (C.FRAGMENT_SHADER, fragment)):
        shader = _gl.createShader(kind)
        _gl.shaderSource(shader, source)
        _gl.compileShader(shader)
        if not _gl.getShaderParameter(shader, C.COMPILE_STATUS):
            raise GLError(f"Built-in shader failed: {_gl.getShaderInfoLog(shader)}")
        _gl.attachShader(program, shader)
    _gl.linkProgram(program)
    if not _gl.getProgramParameter(program, C.LINK_STATUS):
        raise GLError(f"Built-in shader failed: {_gl.getProgramInfoLog(program)}")
    return program


def _fixed_program():
    flat = "flat" if S.shade == C.FLAT else ""
    entry = S.fixed.get(flat)
    if entry is None:
        program = _build(_VERTEX.replace("FLAT", flat), _FRAGMENT.replace("FLAT", flat))
        entry = S.fixed[flat] = (program, {})
        S.dirty = True
    return entry


_COLORMAT = {0x1200: 1, 0x1201: 2, 0x1602: 3, 0x1202: 4, 0x1600: 5}


def _use_fixed():
    """Bind the program for classic drawing and send any changed state to it."""
    if S.program:
        locations = S.legacy_programs.get(S.program, {})
        mv, p = S.stacks[C.MODELVIEW][-1], S.stacks[C.PROJECTION][-1]
        for name, value in (("cc_ModelViewMatrix", mv), ("cc_ProjectionMatrix", p), ("cc_ModelViewProjectionMatrix", None)):
            if locations.get(name):
                _gl.uniformMatrix4fv(locations[name], False, _f32(value or _mul(p, mv)))
        return
    program, locations = _fixed_program()
    _gl.useProgram(program)
    if not S.dirty and S.last_fixed is program:
        return
    S.dirty, S.last_fixed = False, program

    def at(name):
        if name not in locations:
            locations[name] = _gl.getUniformLocation(program, name)
        return locations[name]

    for name, stack in (("u_mv", C.MODELVIEW), ("u_p", C.PROJECTION), ("u_t", C.TEXTURE)):
        _gl.uniformMatrix4fv(at(name), False, _f32(S.stacks[stack][-1]))
    lighting = C.LIGHTING in S.on
    _gl.uniform1i(at("u_lighting"), lighting)
    _gl.uniform1f(at("u_point"), S.point)
    if lighting:
        _gl.uniform1i(at("u_normalize"), C.NORMALIZE in S.on or C.RESCALE_NORMAL in S.on)
        _gl.uniform1i(at("u_colormat"), _COLORMAT[S.color_material] if C.COLOR_MATERIAL in S.on else 0)
        for key in ("amb", "dif", "spe", "emi"):
            _gl.uniform4f(at("m_" + key), *S.material[key])
        _gl.uniform1f(at("m_shi"), S.material["shi"])
        _gl.uniform4f(at("u_scene"), *S.scene)
        for index, light in enumerate(S.lights):
            on = _LIGHT0 + index in S.on
            _gl.uniform1i(at(f"u_on[{index}]"), on)
            if on:
                base = f"u_light[{index}]."
                for key in ("amb", "dif", "spe", "pos"):
                    _gl.uniform4f(at(base + key), *light[key])
                _gl.uniform3f(at(base + "dir"), *light["dir"])
                _gl.uniform3f(at(base + "att"), *light["att"])
                _gl.uniform2f(at(base + "spot"), light["cut"], light["exp"])
    _gl.uniform1i(at("u_textured"), C.TEXTURE_2D in S.on and bool(S.bound_texture))
    _gl.uniform1i(at("u_env"), {C.MODULATE: 0, C.REPLACE: 1}.get(S.env, 2))
    _gl.uniform1i(at("u_alpha"), S.alpha[0] - C.NEVER if C.ALPHA_TEST in S.on else 7)
    _gl.uniform1f(at("u_ref"), S.alpha[1])
    fog = S.fog
    _gl.uniform1i(at("u_fog"), {C.LINEAR: 1, C.EXP: 2}.get(fog["mode"], 3) if C.FOG in S.on else 0)
    _gl.uniform3f(at("u_fogv"), fog["density"], fog["start"], fog["end"])
    _gl.uniform4f(at("u_fogc"), *fog["color"])


# ---------------------------------------------------------------------------
# Primitives WebGL lacks (quads, polygons, wireframe) become triangles or lines
# ---------------------------------------------------------------------------
def _convert(mode, seq):
    """Return (WebGL mode, indices), or None when WebGL can draw it directly."""
    n = len(seq)
    if S.polygon != C.FILL and mode >= C.TRIANGLES:
        if S.polygon == C.POINT:
            return C.POINTS, list(seq)
        if mode == C.TRIANGLES:
            faces = [seq[i:i + 3] for i in range(0, n - 2, 3)]
        elif mode == C.TRIANGLE_STRIP:
            faces = [seq[i:i + 3] for i in range(n - 2)]
        elif mode == C.TRIANGLE_FAN:
            faces = [(seq[0], seq[i], seq[i + 1]) for i in range(1, n - 1)]
        elif mode == C.QUADS:
            faces = [seq[i:i + 4] for i in range(0, n - 3, 4)]
        elif mode == C.QUAD_STRIP:
            faces = [(seq[i], seq[i + 1], seq[i + 3], seq[i + 2]) for i in range(0, n - 3, 2)]
        else:
            faces = [seq]
        return C.LINES, [v for face in faces for i in range(len(face)) for v in (face[i], face[(i + 1) % len(face)])]
    if mode == C.QUADS:
        return C.TRIANGLES, [seq[i + k] for i in range(0, n - 3, 4) for k in (0, 1, 3, 1, 2, 3)]
    if mode == C.QUAD_STRIP:
        return C.TRIANGLES, [seq[i + k] for i in range(0, n - 3, 2) for k in (0, 1, 3, 0, 3, 2)]
    if mode == C.POLYGON:
        return C.TRIANGLES, [v for i in range(1, n - 1) for v in (seq[0], seq[i], seq[i + 1])]
    return None


def _converted_range(mode, first, count):
    """Cache index buffers for repeated shapes, such as the same cube every frame."""
    key = (mode, first, count, S.polygon)
    if key not in S.index_cache:
        converted = _convert(mode, range(first, first + count))
        if converted is None:
            S.index_cache[key] = None
        else:
            if len(S.index_cache) > 256:
                for entry in S.index_cache.values():
                    if entry:
                        _gl.deleteBuffer(entry[2])
                S.index_cache.clear()
            buffer = _gl.createBuffer()
            _gl.bindBuffer(C.ELEMENT_ARRAY_BUFFER, buffer)
            _gl.bufferData(C.ELEMENT_ARRAY_BUFFER, to_js(array.array("I", converted[1])), C.STATIC_DRAW)
            S.index_cache[key] = (converted[0], len(converted[1]), buffer)
    return S.index_cache[key]


def _draw_range(mode, first, count, instances=None):
    """Draw from the currently bound vertex array."""
    if mode < C.TRIANGLES or (mode <= C.TRIANGLE_FAN and S.polygon == C.FILL):
        if instances is None:
            _gl.drawArrays(mode, first, count)
        else:
            _gl.drawArraysInstanced(mode, first, count, instances)
        return
    entry = _converted_range(mode, first, count)
    _gl.bindBuffer(C.ELEMENT_ARRAY_BUFFER, entry[2])
    if instances is None:
        _gl.drawElements(entry[0], entry[1], C.UNSIGNED_INT, 0)
    else:
        _gl.drawElementsInstanced(entry[0], entry[1], C.UNSIGNED_INT, 0, instances)


def _restore():
    """Put the program's own bindings back after internal drawing."""
    _gl.bindVertexArray(S.objects["vao"].get(S.vao))
    _gl.bindBuffer(C.ELEMENT_ARRAY_BUFFER, S.objects["buffer"].get(S.elements.get(S.vao, 0)))
    _gl.bindBuffer(C.ARRAY_BUFFER, S.objects["buffer"].get(S.array_buffer))


_STRIDE = 52  # 13 floats: position, colour, normal, texture coordinate.
_PARTS = (("c", 1, 4, 16, slice(0, 4)), ("n", 2, 3, 32, slice(4, 7)), ("t", 3, 2, 44, slice(7, 9)))


def _set_constant(location, values):
    values = tuple(values) + (0.0, 0.0, 0.0, 1.0)[len(values):]
    _gl.vertexAttrib4f(location, *values)


def _draw_batch(mode, buffer, count, known):
    """Draw interleaved vertices. Parts not in 'known' use the current value."""
    _use_fixed()
    _gl.bindVertexArray(S.immediate_vao)
    _gl.bindBuffer(C.ARRAY_BUFFER, buffer)
    _gl.enableVertexAttribArray(0)
    _gl.vertexAttribPointer(0, 4, C.FLOAT, False, _STRIDE, 0)
    for part, location, size, offset, where in _PARTS:
        if part in known:
            _gl.enableVertexAttribArray(location)
            _gl.vertexAttribPointer(location, size, C.FLOAT, False, _STRIDE, offset)
        else:
            _gl.disableVertexAttribArray(location)
            _set_constant(location, S.cur[where])
    _draw_range(mode, 0, count)
    _restore()


def _upload(values):
    buffer = _gl.createBuffer()
    _gl.bindBuffer(C.ARRAY_BUFFER, buffer)
    _gl.bufferData(C.ARRAY_BUFFER, to_js(array.array("f", values)), C.STATIC_DRAW)
    _gl.bindBuffer(C.ARRAY_BUFFER, S.objects["buffer"].get(S.array_buffer))
    return buffer


# ---------------------------------------------------------------------------
# Display lists
# ---------------------------------------------------------------------------
def _listed(fn):
    """Make a call recordable between glNewList and glEndList."""
    def call(*args):
        if S.recording is not None:
            S.recording.append((fn, args))
            return None
        return fn(*args)
    call.__name__ = fn.__name__
    if fn.__name__.startswith("gl"):
        (_glut if fn.__name__.startswith("glut") else _glu if fn.__name__.startswith("glu") else _api)[fn.__name__] = call
    return call


def _replay_batch(mode, buffer, count, known, last):
    _draw_batch(mode, buffer, count, known)
    _set_known(known, last)


def _set_known(known, last):
    cur = list(S.cur)
    for part, _location, _size, _offset_, where in _PARTS:
        if part in known:
            cur[where] = last[where]
    S.cur = tuple(cur)


@_public
def glGenLists(count):
    first = S.next_id
    S.next_id += int(count)
    return first


@_public
def glNewList(number, mode):
    _context()
    if S.recording is not None:
        raise GLError("glNewList was called before the previous list was finished with glEndList")
    S.recording, S.record_id, S.record_run = [], int(number), mode == C.COMPILE_AND_EXECUTE
    S.saved_cur, S.known = S.cur, set()


@_public
def glEndList():
    if S.recording is None:
        raise GLError("glEndList was called without glNewList")
    _delete_list(S.record_id)
    S.lists[S.record_id], S.recording = S.recording, None
    S.cur = S.saved_cur
    if S.record_run:
        glCallList(S.record_id)


def _delete_list(number):
    for fn, args in S.lists.pop(number, ()):
        if fn is _replay_batch:
            _gl.deleteBuffer(args[1])


@_listed
def glCallList(number):
    for fn, args in S.lists.get(int(number), ()):
        fn(*args)


@_public
def glCallLists(numbers):
    for number in _flat(numbers):
        glCallList(number)


@_public
def glDeleteLists(first, count):
    for number in range(int(first), int(first) + int(count)):
        _delete_list(number)


@_public
def glIsList(number):
    return int(number) in S.lists


# ---------------------------------------------------------------------------
# glBegin / glEnd
# ---------------------------------------------------------------------------
@_public
def glBegin(mode):
    _context()
    if S.begin is not None:
        raise GLError("glBegin was called twice without glEnd")
    S.begin, S.verts = mode, []


@_public
def glEnd():
    if S.begin is None:
        raise GLError("glEnd was called without glBegin")
    mode, verts = S.begin, S.verts
    S.begin, S.verts = None, []
    count = len(verts) // 13
    if not count:
        return
    if S.recording is not None:
        S.recording.append((_replay_batch, (mode, _upload(verts), count, frozenset(S.known), S.cur)))
        return
    _gl.bindBuffer(C.ARRAY_BUFFER, S.stream)
    _gl.bufferData(C.ARRAY_BUFFER, to_js(array.array("f", verts)), C.STREAM_DRAW)
    _draw_batch(mode, S.stream, count, "cnt")


def _vertex(x, y, z=0.0, w=1.0):
    if S.begin is None:
        raise GLError("glVertex must be used between glBegin and glEnd")
    S.verts += (x, y, z, w, *S.cur)


def _attribute(part, setter):
    def call(*values):
        S.cur = setter(S.cur, values)
        if S.recording is not None:
            S.known.add(part)
            if S.begin is None:
                S.recording.append((call, values))
    return call


def _replay_safe_color(cur, v):
    return (v[0], v[1], v[2], v[3] if len(v) > 3 else 1.0) + cur[4:]


_color = _attribute("c", _replay_safe_color)
_normal = _attribute("n", lambda cur, v: cur[:4] + (v[0], v[1], v[2]) + cur[7:])
_texcoord = _attribute("t", lambda cur, v: cur[:7] + (v[0], v[1] if len(v) > 1 else 0.0))


def _family(name, counts, target, scales):
    """Create the usual suffixes, for example glVertex3f and glVertex3fv."""
    for count in counts:
        for suffix, scale in scales.items():
            if scale == 1:
                def plain(*v, _n=count):
                    if len(v) != _n:
                        raise TypeError(f"{name}{_n} needs {_n} numbers, but {len(v)} were given")
                    target(*v)

                def vector(v, _n=count):
                    target(*_flat(v)[:_n])
            else:
                def plain(*v, _s=scale):
                    target(*[value / _s for value in v])

                def vector(v, _n=count, _s=scale):
                    target(*[value / _s for value in _flat(v)[:_n]])
            _api[f"{name}{count}{suffix}"] = plain
            _api[f"{name}{count}{suffix}v"] = vector

    def generic(*v):
        target(*(_flat(v[0]) if len(v) == 1 and hasattr(v[0], "__len__") else v))
    _api[name] = generic


_PLAIN = dict.fromkeys("fdis", 1)
_family("glVertex", (2, 3, 4), _vertex, _PLAIN)
_family("glNormal", (3,), _normal, _PLAIN)
_family("glTexCoord", (1, 2, 3, 4), _texcoord, _PLAIN)
_family("glColor", (3, 4), _color, {"f": 1, "d": 1, "ub": 255, "b": 127, "us": 65535, "ui": 4294967295, "i": 2147483647})


@_public
def glRectf(x1, y1, x2, y2):
    glBegin(C.POLYGON)
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        _vertex(x, y)
    glEnd()


_api["glRecti"] = _api["glRectd"] = glRectf


# ---------------------------------------------------------------------------
# Matrices
# ---------------------------------------------------------------------------
def _set_top(matrix):
    S.stacks[S.mode][-1] = tuple(matrix)
    S.dirty = True


@_listed
def glMatrixMode(mode):
    _context()
    if mode not in S.stacks:
        raise GLError("glMatrixMode needs GL_MODELVIEW, GL_PROJECTION or GL_TEXTURE")
    S.mode = mode


@_listed
def glLoadIdentity():
    _context()
    _set_top(_IDENTITY)


@_listed
def glPushMatrix():
    _context()
    stack = S.stacks[S.mode]
    if len(stack) >= 256:
        raise GLError("Too many glPushMatrix calls. Is a glPopMatrix missing?")
    stack.append(stack[-1])


@_listed
def glPopMatrix():
    _context()
    if len(S.stacks[S.mode]) < 2:
        raise GLError("glPopMatrix was called without a matching glPushMatrix")
    S.stacks[S.mode].pop()
    S.dirty = True


@_listed
def glLoadMatrixf(matrix):
    _context()
    _set_top(map(float, _flat(matrix)))


@_listed
def glMultMatrixf(matrix):
    _context()
    _set_top(_mul(S.stacks[S.mode][-1], [float(value) for value in _flat(matrix)]))


@_listed
def glTranslatef(x, y, z):
    glMultMatrixf((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1))


@_listed
def glScalef(x, y, z):
    glMultMatrixf((x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1))


@_listed
def glRotatef(angle, x, y, z):
    length = math.sqrt(x * x + y * y + z * z)
    if not length:
        return
    x, y, z = x / length, y / length, z / length
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    t = 1 - c
    glMultMatrixf((t * x * x + c, t * x * y + s * z, t * x * z - s * y, 0,
                   t * x * y - s * z, t * y * y + c, t * y * z + s * x, 0,
                   t * x * z + s * y, t * y * z - s * x, t * z * z + c, 0, 0, 0, 0, 1))


@_listed
def glOrtho(left, right, bottom, top, near, far):
    glMultMatrixf((2 / (right - left), 0, 0, 0, 0, 2 / (top - bottom), 0, 0, 0, 0, -2 / (far - near), 0,
                   -(right + left) / (right - left), -(top + bottom) / (top - bottom), -(far + near) / (far - near), 1))


@_listed
def glFrustum(left, right, bottom, top, near, far):
    glMultMatrixf((2 * near / (right - left), 0, 0, 0, 0, 2 * near / (top - bottom), 0, 0,
                   (right + left) / (right - left), (top + bottom) / (top - bottom), -(far + near) / (far - near), -1,
                   0, 0, -2 * far * near / (far - near), 0))


for _name in ("glLoadMatrix", "glMultMatrix", "glTranslate", "glScale", "glRotate"):
    _api[_name] = _api[_name + "d"] = _api[_name + "f"]


# ---------------------------------------------------------------------------
# Lights, materials, fog and switches
# ---------------------------------------------------------------------------
@_listed
def glLightfv(light, name, value):
    _context()
    index = light - _LIGHT0
    if not 0 <= index < 8:
        raise GLError("Game Studio supports GL_LIGHT0 to GL_LIGHT7")
    entry, v = S.lights[index], [float(item) for item in _flat(value)]
    mv = S.stacks[C.MODELVIEW][-1]
    colors = {C.AMBIENT: "amb", C.DIFFUSE: "dif", C.SPECULAR: "spe"}
    if name in colors:
        entry[colors[name]] = tuple((v + [1.0])[:4])
    elif name == C.POSITION:
        entry["pos"] = _transform(mv, (v + [0.0])[:4])
    elif name == C.SPOT_DIRECTION:
        entry["dir"] = _transform(mv, v[:3] + [0.0])[:3]
    elif name == C.SPOT_CUTOFF:
        entry["cut"] = v[0]
    elif name == C.SPOT_EXPONENT:
        entry["exp"] = v[0]
    elif C.CONSTANT_ATTENUATION <= name <= C.QUADRATIC_ATTENUATION:
        entry["att"][name - C.CONSTANT_ATTENUATION] = v[0]
    else:
        raise GLError("Unknown glLight setting")
    S.dirty = True


@_listed
def glLightModelfv(name, value):
    _context()
    if name == C.LIGHT_MODEL_AMBIENT:
        S.scene = tuple(([float(item) for item in _flat(value)] + [1.0])[:4])
        S.dirty = True
    elif name == C.LIGHT_MODEL_TWO_SIDE and _flat(value)[0]:
        raise NotImplementedError("GL_LIGHT_MODEL_TWO_SIDE is not supported in Game Studio")


@_listed
def glMaterialfv(face, name, value):
    _context()
    if face == C.BACK:
        raise NotImplementedError("glMaterial with GL_BACK is not supported in Game Studio. Use GL_FRONT or GL_FRONT_AND_BACK.")
    v = [float(item) for item in _flat(value)]
    keys = {C.AMBIENT: ("amb",), C.DIFFUSE: ("dif",), C.SPECULAR: ("spe",), C.EMISSION: ("emi",),
            C.AMBIENT_AND_DIFFUSE: ("amb", "dif")}
    if name == C.SHININESS:
        S.material["shi"] = v[0]
    elif name in keys:
        for key in keys[name]:
            S.material[key] = tuple((v + [1.0])[:4])
    else:
        raise GLError("Unknown glMaterial setting")
    S.dirty = True


@_listed
def glColorMaterial(_face, mode):
    _context()
    if mode not in _COLORMAT:
        raise GLError("Unknown glColorMaterial mode")
    S.color_material = mode
    S.dirty = True


@_listed
def glFogfv(name, value):
    _context()
    v = _flat(value)
    key = {C.FOG_MODE: "mode", C.FOG_DENSITY: "density", C.FOG_START: "start", C.FOG_END: "end", C.FOG_COLOR: "color"}.get(name)
    if key is None:
        raise GLError("Unknown glFog setting")
    S.fog[key] = tuple((v + [1.0])[:4]) if key == "color" else int(v[0]) if key == "mode" else float(v[0])
    S.dirty = True


for _name in ("glLight", "glLightModel", "glMaterial", "glFog"):
    for _suffix in ("", "f", "i", "iv"):
        _api[_name + _suffix] = _api[_name + "fv"]


@_listed
def glShadeModel(mode):
    _context()
    S.shade, S.dirty = mode, True


@_listed
def glAlphaFunc(func, ref):
    _context()
    S.alpha, S.dirty = (func, float(ref)), True


@_listed
def glPointSize(size):
    _context()
    S.point, S.dirty = float(size), True


@_listed
def glPolygonMode(_face, mode):
    _context()
    S.polygon = mode


_EMULATED = {C.LIGHTING, C.COLOR_MATERIAL, C.FOG, C.NORMALIZE, C.RESCALE_NORMAL, C.ALPHA_TEST, C.TEXTURE_2D,
             *range(_LIGHT0, _LIGHT0 + 8)}
_NATIVE = {C.DEPTH_TEST, C.BLEND, C.CULL_FACE, C.SCISSOR_TEST, C.STENCIL_TEST, C.POLYGON_OFFSET_FILL, C.DITHER,
           C.SAMPLE_COVERAGE, C.SAMPLE_ALPHA_TO_COVERAGE, C.RASTERIZER_DISCARD}
# The browser always smooths edges and always lets shaders set the point size.
_ALWAYS = {C.MULTISAMPLE, C.LINE_SMOOTH, C.POINT_SMOOTH, C.POLYGON_SMOOTH, C.PROGRAM_POINT_SIZE}


def _switch(cap, on):
    _context()
    if cap in _EMULATED:
        (S.on.add if on else S.on.discard)(cap)
        S.dirty = True
    elif cap in _NATIVE:
        (_gl.enable if on else _gl.disable)(cap)
    elif cap not in _ALWAYS and on:
        name = next((key for key, value in _api.items() if value == cap and key.isupper()), hex(cap))
        raise NotImplementedError(f"glEnable({name}) is not supported in Game Studio")


@_listed
def glEnable(cap):
    _switch(cap, True)


@_listed
def glDisable(cap):
    _switch(cap, False)


@_public
def glIsEnabled(cap):
    _context()
    return cap in S.on if cap in _EMULATED else bool(_gl.isEnabled(cap)) if cap in _NATIVE else cap in _ALWAYS


@_listed
def glPushAttrib(_mask=0):
    _context()
    S.attribs.append((set(S.on), {cap: bool(_gl.isEnabled(cap)) for cap in _NATIVE}, S.cur, dict(S.material),
                      dict(S.fog), S.shade, S.alpha, S.env, S.point, S.polygon, S.color_material, S.mode))


@_listed
def glPopAttrib():
    _context()
    if not S.attribs:
        raise GLError("glPopAttrib was called without a matching glPushAttrib")
    (S.on, native, S.cur, S.material, S.fog, S.shade, S.alpha, S.env, S.point, S.polygon,
     S.color_material, S.mode) = S.attribs.pop()
    for cap, on in native.items():
        (_gl.enable if on else _gl.disable)(cap)
    S.dirty = True


# ---------------------------------------------------------------------------
# Calls that WebGL provides directly
# ---------------------------------------------------------------------------
def _direct(gl_name, js_name, convert=None):
    def fn(*args):
        return getattr(_context(), js_name)(*(convert(*args) if convert else args))
    fn.__name__ = gl_name
    return _listed(fn)


for _name in ("BlendColor", "BlendEquation", "BlendEquationSeparate", "BlendFunc", "BlendFuncSeparate",
              "ClearColor", "ClearStencil", "ColorMask", "CullFace", "DepthFunc", "DepthMask", "FrontFace",
              "PolygonOffset", "Scissor", "StencilFunc", "StencilFuncSeparate", "StencilMask",
              "StencilMaskSeparate", "StencilOp", "StencilOpSeparate", "Viewport", "ActiveTexture",
              "GenerateMipmap", "Flush", "Finish", "VertexAttribDivisor", "BlitFramebuffer",
              "RenderbufferStorage", "RenderbufferStorageMultisample", "CheckFramebufferStatus",
              "EnableVertexAttribArray", "DisableVertexAttribArray"):
    _direct("gl" + _name, _name[0].lower() + _name[1:])
_direct("glClear", "clear", lambda mask: (int(mask) & 0x4500,))
_direct("glClearDepth", "clearDepth")
_direct("glClearDepthf", "clearDepth")
_direct("glDepthRange", "depthRange")
_direct("glLineWidth", "lineWidth", lambda width: (float(width),))

@_public
def glHint(_target, _mode):
    """Hints are optional requests, so the browser is free to ignore them."""


@_public
def glPixelStorei(name, value):
    _context().pixelStorei(name, value)


_api["glPixelStoref"] = glPixelStorei


@_public
def glGetError():
    return int(_context().getError())


@_public
def glGetString(name):
    _context()
    return {C.VENDOR: b"Copper Cloud", C.RENDERER: b"WebGL 2", C.VERSION: b"3.3 (Copper Cloud Game Studio, WebGL 2)",
            C.SHADING_LANGUAGE_VERSION: b"3.30", C.EXTENSIONS: b""}.get(name, b"")


@_public
def glGetFloatv(name):
    _context()
    stacks = {C.MODELVIEW_MATRIX: C.MODELVIEW, C.PROJECTION_MATRIX: C.PROJECTION, C.TEXTURE_MATRIX: C.TEXTURE}
    if name in stacks:
        return _matrix_result(S.stacks[stacks[name]][-1])
    if name == C.CURRENT_COLOR:
        return list(S.cur[:4])
    if name == C.MATRIX_MODE:
        return S.mode
    if name == C.MAX_LIGHTS:
        return 8
    value = _gl.getParameter(name)
    if hasattr(value, "to_py"):
        value = value.to_py()
        return list(value)
    if value is None or value is jsnull:
        raise NotImplementedError(f"glGet with {name:#x} is not supported in Game Studio")
    return value


for _name in ("glGetDoublev", "glGetIntegerv", "glGetBooleanv"):
    _api[_name] = glGetFloatv


@_public
def glReadPixels(x, y, width, height, form, kind=0x1401):
    _context()
    if form not in (C.RGBA, C.RGB) or kind != C.UNSIGNED_BYTE:
        raise NotImplementedError("glReadPixels supports only GL_RGB or GL_RGBA with GL_UNSIGNED_BYTE in Game Studio")
    target = js.Uint8Array.new(int(width) * int(height) * 4)
    _gl.readPixels(x, y, width, height, C.RGBA, C.UNSIGNED_BYTE, target)
    data = target.to_bytes()
    if form == C.RGBA:
        return data
    out = bytearray(len(data) // 4 * 3)
    for channel in range(3):
        out[channel::3] = data[channel::4]
    return bytes(out)


# ---------------------------------------------------------------------------
# Objects: PyOpenGL uses numbers, WebGL uses objects, so keep a table
# ---------------------------------------------------------------------------
def _objects(plural, kind, create_name, delete_name):
    def generate(count=1, _out=None):
        numbers = []
        for _ in range(int(count)):
            number, S.next_id = S.next_id, S.next_id + 1
            S.objects[kind][number] = getattr(_context(), create_name)()
            numbers.append(number)
        return numbers[0] if len(numbers) == 1 else numbers

    def delete(*args):
        for number in _flat(args[-1]):
            item = S.objects[kind].pop(int(number), None)
            if item is not None:
                getattr(_context(), delete_name)(item)
            if kind == "buffer":
                S.element_data.pop(int(number), None)
            if kind == "vao":
                S.elements.pop(int(number), None)

    _api["glGen" + plural], _api["glDelete" + plural] = generate, delete


_objects("Buffers", "buffer", "createBuffer", "deleteBuffer")
_objects("Textures", "texture", "createTexture", "deleteTexture")
_objects("VertexArrays", "vao", "createVertexArray", "deleteVertexArray")
_objects("Framebuffers", "framebuffer", "createFramebuffer", "deleteFramebuffer")
_objects("Renderbuffers", "renderbuffer", "createRenderbuffer", "deleteRenderbuffer")


def _find(kind, number, create_name=None):
    number = int(number)
    if number == 0:
        return None
    item = S.objects[kind].get(number)
    if item is None:
        if create_name is None:
            raise GLError(f"There is no {kind} number {number}")
        item = S.objects[kind][number] = getattr(_gl, create_name)()
        S.next_id = max(S.next_id, number + 1)
    return item


@_public
def glBindBuffer(target, number):
    item = _find("buffer", number, "createBuffer") if _context() else None
    _gl.bindBuffer(target, item)
    if target == C.ARRAY_BUFFER:
        S.array_buffer = int(number)
    elif target == C.ELEMENT_ARRAY_BUFFER:
        S.elements[S.vao] = int(number)


@_public
def glBindBufferBase(target, index, number):
    _context().bindBufferBase(target, index, _find("buffer", number))


@_public
def glBufferData(target, *args):
    """Accept (size, data, usage) and PyOpenGL's shorter (data, usage)."""
    _context()
    size, data, usage = args if len(args) == 3 else (None, *args)
    if data is None or (isinstance(data, int) and size is None):
        _gl.bufferData(target, int(size if data is None else data), usage)
        return
    raw = _raw(data)
    if size is not None:
        raw = raw[:int(size)]
    _gl.bufferData(target, to_js(raw), usage)
    if target == C.ELEMENT_ARRAY_BUFFER:
        S.element_data[S.elements.get(S.vao, 0)] = raw


@_public
def glBufferSubData(target, offset, *args):
    _context()
    size, data = args if len(args) == 2 else (None, args[0])
    raw = _raw(data)
    raw = raw if size is None else raw[:int(size)]
    _gl.bufferSubData(target, int(offset), to_js(raw))
    if target == C.ELEMENT_ARRAY_BUFFER:
        number = S.elements.get(S.vao, 0)
        old = S.element_data.get(number, b"")
        S.element_data[number] = old[:offset] + raw + old[offset + len(raw):]


@_public
def glBindVertexArray(number):
    _context()
    _gl.bindVertexArray(_find("vao", number, "createVertexArray"))
    S.vao = int(number)
    S.elements.setdefault(S.vao, 0)


@_public
def glVertexAttribPointer(index, size, kind, normalized, stride, pointer=None):
    _context()
    offset = _offset(pointer)
    if offset is None or not S.array_buffer:
        raise NotImplementedError("glVertexAttribPointer needs a buffer in Game Studio. Use glBindBuffer(GL_ARRAY_BUFFER, …) first.")
    if kind == C.DOUBLE:
        raise NotImplementedError("GL_DOUBLE vertex data is not supported in Game Studio. Use float32 and GL_FLOAT.")
    _gl.vertexAttribPointer(index, size, kind, bool(normalized), int(stride), offset)


@_public
def glVertexAttribIPointer(index, size, kind, stride, pointer=None):
    _context().vertexAttribIPointer(index, size, kind, int(stride), _offset(pointer) or 0)


for _count in (1, 2, 3, 4):
    def _vertex_attrib(index, *values, _n=_count):
        getattr(_context(), f"vertexAttrib{_n}f")(index, *_flat(values)[:_n])
    _api[f"glVertexAttrib{_count}f"] = _api[f"glVertexAttrib{_count}fv"] = _vertex_attrib


# ---------------------------------------------------------------------------
# glDrawArrays, glDrawElements and classic vertex arrays
# ---------------------------------------------------------------------------
_SLOTS = {C.VERTEX_ARRAY: 0, C.COLOR_ARRAY: 1, C.NORMAL_ARRAY: 2, C.TEXTURE_COORD_ARRAY: 3}


@_public
def glEnableClientState(name):
    _context()
    S.client_on.add(_SLOTS[name])


@_public
def glDisableClientState(name):
    _context()
    S.client_on.discard(_SLOTS[name])


def _pointer(slot, size, kind, stride, pointer):
    _context()
    S.client[slot] = (int(size), kind, int(stride), pointer, S.array_buffer)


@_public
def glVertexPointer(size, kind, stride, pointer):
    _pointer(0, size, kind, stride, pointer)


@_public
def glColorPointer(size, kind, stride, pointer):
    _pointer(1, size, kind, stride, pointer)


@_public
def glNormalPointer(kind, stride, pointer):
    _pointer(2, 3, kind, stride, pointer)


@_public
def glTexCoordPointer(size, kind, stride, pointer):
    _pointer(3, size, kind, stride, pointer)


def _pointer_f(slot, fallback):
    def fn(data):
        size = data.shape[-1] if hasattr(data, "shape") else len(data[0]) if hasattr(data[0], "__len__") else fallback
        _pointer(slot, size, C.FLOAT, 0, data)
    return fn


_api["glVertexPointerf"], _api["glColorPointerf"] = _pointer_f(0, 3), _pointer_f(1, 3)
_api["glNormalPointerf"], _api["glTexCoordPointerf"] = _pointer_f(2, 3), _pointer_f(3, 2)


def _classic_arrays():
    return 0 in S.client_on and 0 in S.client


def _bind_classic_arrays():
    _use_fixed()
    _gl.bindVertexArray(S.client_vao)
    for slot in range(4):
        if slot not in S.client_on or slot not in S.client:
            _gl.disableVertexAttribArray(slot)
            _set_constant(slot, S.cur[_PARTS[slot - 1][4]] if slot else ())
            continue
        size, kind, stride, pointer, number = S.client[slot]
        offset = _offset(pointer)
        if offset is not None and number:
            _gl.bindBuffer(C.ARRAY_BUFFER, _find("buffer", number))
        elif offset is not None:
            raise GLError("A vertex array has no data. Pass a list or bind a buffer first.")
        else:
            raw, offset = _raw(pointer, kind), 0
            if kind == C.DOUBLE:
                if stride:
                    raise NotImplementedError("GL_DOUBLE arrays with a stride are not supported in Game Studio")
                raw, kind = array.array("f", array.array("d", raw)).tobytes(), C.FLOAT
            _gl.bindBuffer(C.ARRAY_BUFFER, S.client_buffers[slot])
            _gl.bufferData(C.ARRAY_BUFFER, to_js(raw), C.STREAM_DRAW)
        _gl.enableVertexAttribArray(slot)
        _gl.vertexAttribPointer(slot, size, kind, slot == 1 and kind != C.FLOAT, stride, offset)


@_public
def glDrawArrays(mode, first, count):
    _context()
    if _classic_arrays():
        _bind_classic_arrays()
    elif not S.program:
        raise GLError("glDrawArrays needs a shader program (glUseProgram) or glEnableClientState(GL_VERTEX_ARRAY)")
    _draw_range(mode, int(first), int(count))
    _restore()


@_public
def glDrawArraysInstanced(mode, first, count, instances):
    _context()
    _draw_range(mode, int(first), int(count), int(instances))
    _restore()


def _draw_elements(mode, count, kind, indices, instances=None):
    _context()
    if _classic_arrays():
        _bind_classic_arrays()
    elif not S.program:
        raise GLError("glDrawElements needs a shader program (glUseProgram) or glEnableClientState(GL_VERTEX_ARRAY)")
    offset = _offset(indices)
    number = S.elements.get(S.vao, 0)
    if offset is not None and not number:
        raise GLError("glDrawElements needs indices: bind a GL_ELEMENT_ARRAY_BUFFER or pass a list")
    if mode > C.TRIANGLE_FAN or (S.polygon != C.FILL and mode >= C.TRIANGLES):
        raw = S.element_data.get(number, b"")[offset:] if offset is not None else _raw(indices, kind)
        code = _CODES[kind]
        size = array.array(code).itemsize
        mode, values = _convert(mode, list(array.array(code, raw[:int(count) * size])))
        raw, kind, count, offset = array.array("I", values).tobytes(), C.UNSIGNED_INT, len(values), None
    elif offset is None:
        raw = _raw(indices, kind)
    if offset is None:
        _gl.bindBuffer(C.ELEMENT_ARRAY_BUFFER, S.index_stream)
        _gl.bufferData(C.ELEMENT_ARRAY_BUFFER, to_js(raw), C.STREAM_DRAW)
        offset = 0
    else:
        _gl.bindBuffer(C.ELEMENT_ARRAY_BUFFER, _find("buffer", number))
    if instances is None:
        _gl.drawElements(mode, int(count), kind, offset)
    else:
        _gl.drawElementsInstanced(mode, int(count), kind, offset, int(instances))
    _restore()


@_public
def glDrawElements(mode, count, kind, indices=None):
    _draw_elements(mode, count, kind, indices)


@_public
def glDrawElementsInstanced(mode, count, kind, indices, instances):
    _draw_elements(mode, count, kind, indices, instances)


_api["glDrawElementsui"] = lambda mode, indices: _draw_elements(mode, len(_flat(indices)), C.UNSIGNED_INT, indices)


# ---------------------------------------------------------------------------
# Textures and framebuffers
# ---------------------------------------------------------------------------
_CHANNELS = {C.RGBA: 4, C.RGB: 3, C.BGRA: 4, C.BGR: 3, C.LUMINANCE: 1, C.LUMINANCE_ALPHA: 2, C.ALPHA: 1, C.RED: 1}


@_listed
def glBindTexture(target, number):
    _context()
    if target == C.TEXTURE_1D:
        raise NotImplementedError("GL_TEXTURE_1D is not supported in Game Studio. Use GL_TEXTURE_2D.")
    _gl.bindTexture(target, _find("texture", number, "createTexture"))
    if target == C.TEXTURE_2D:
        S.bound_texture, S.dirty = int(number), True


def _pixels(form, kind, width, height, data):
    """Return (format, JavaScript bytes, tightly packed) for a texture upload."""
    if data is None:
        return (C.RGBA if form == C.BGRA else C.RGB if form == C.BGR else form), None, False
    raw = _raw(data, kind)
    channels = _CHANNELS.get(form, 0)
    if form in (C.BGRA, C.BGR):
        swapped = bytearray(raw)
        swapped[0::channels], swapped[2::channels] = raw[2::channels], raw[0::channels]
        raw, form = bytes(swapped), C.RGBA if channels == 4 else C.RGB
    code = {C.FLOAT: "f", C.UNSIGNED_SHORT: "H", C.UNSIGNED_INT: "I"}.get(kind)
    packed = len(raw) == width * height * channels * array.array(code or "B").itemsize
    return form, to_js(array.array(code, raw)) if code else to_js(raw), packed


@_public
def glTexImage2D(target, level, internal, width, height, _border, form, kind, data=None):
    _context()
    width, height = int(width), int(height)
    form, pixels, packed = _pixels(form, kind, width, height, data)
    internal = {1: C.LUMINANCE, 2: C.LUMINANCE_ALPHA, 3: C.RGB, 4: C.RGBA, C.BGRA: C.RGBA, C.BGR: C.RGB}.get(internal, internal)
    if kind == C.UNSIGNED_BYTE and internal in (C.RGB, C.RGBA) and form != internal:
        internal = form
    elif kind == C.FLOAT:
        internal = {C.RGB: C.RGB32F, C.RGBA: C.RGBA32F, C.RED: C.R32F}.get(internal, internal)
    elif internal == C.DEPTH_COMPONENT:
        internal, kind = C.DEPTH_COMPONENT24, C.UNSIGNED_INT
    alignment = _gl.getParameter(C.UNPACK_ALIGNMENT)
    if packed:
        _gl.pixelStorei(C.UNPACK_ALIGNMENT, 1)
    _gl.texImage2D(target, int(level), internal, width, height, 0, form, kind, pixels)
    _gl.pixelStorei(C.UNPACK_ALIGNMENT, alignment)
    if S.bound_texture in S.mipmap and level == 0:
        _gl.generateMipmap(target)


@_public
def glTexSubImage2D(target, level, x, y, width, height, form, kind, data):
    _context()
    form, pixels, packed = _pixels(form, kind, int(width), int(height), data)
    alignment = _gl.getParameter(C.UNPACK_ALIGNMENT)
    if packed:
        _gl.pixelStorei(C.UNPACK_ALIGNMENT, 1)
    _gl.texSubImage2D(target, int(level), int(x), int(y), int(width), int(height), form, kind, pixels)
    _gl.pixelStorei(C.UNPACK_ALIGNMENT, alignment)


@_listed
def glTexParameterf(target, name, value):
    _context()
    if name == C.GENERATE_MIPMAP:
        (S.mipmap.add if value else S.mipmap.discard)(S.bound_texture)
        return
    if value in (C.CLAMP, C.CLAMP_TO_BORDER):
        value = C.CLAMP_TO_EDGE
    _gl.texParameteri(target, name, int(value))


_api["glTexParameteri"] = _api["glTexParameter"] = _api["glTexParameterf"]


@_listed
def glTexEnvf(_target, name, value):
    _context()
    if name != C.TEXTURE_ENV_MODE or value not in (C.MODULATE, C.REPLACE, C.DECAL):
        raise NotImplementedError("glTexEnv supports only GL_TEXTURE_ENV_MODE with GL_MODULATE, GL_REPLACE or GL_DECAL in Game Studio")
    S.env, S.dirty = int(value), True


_api["glTexEnvi"] = _api["glTexEnv"] = _api["glTexEnvf"]


@_public
def glBindFramebuffer(target, number):
    _context().bindFramebuffer(target, _find("framebuffer", number, "createFramebuffer"))


@_public
def glBindRenderbuffer(target, number):
    _context().bindRenderbuffer(target, _find("renderbuffer", number, "createRenderbuffer"))


@_public
def glFramebufferTexture2D(target, attachment, texture_target, number, level):
    _context().framebufferTexture2D(target, attachment, texture_target, _find("texture", number), level)


@_public
def glFramebufferRenderbuffer(target, attachment, renderbuffer_target, number):
    _context().framebufferRenderbuffer(target, attachment, renderbuffer_target, _find("renderbuffer", number))


@_public
def glDrawBuffers(*args):
    _context().drawBuffers(to_js([int(value) for value in _flat(args[-1])]))


@_public
def glDrawBuffer(buffer):
    _context().drawBuffers(to_js([int(buffer)]))


@_public
def glReadBuffer(buffer):
    _context().readBuffer(buffer)


# Pixel drawing is a common way to put pygame text on top of a 3D scene.
@_listed
def _window_position(x, y):
    S.raster = (float(x), float(y))


@_listed
def _raster_position(x, y, z=0.0, w=1.0):
    clip = _transform(S.stacks[C.PROJECTION][-1], _transform(S.stacks[C.MODELVIEW][-1], (x, y, z, w)))
    vx, vy, vw, vh = _gl.getParameter(C.VIEWPORT).to_py()
    divisor = clip[3] or 1.0
    S.raster = (vx + (clip[0] / divisor + 1) * vw / 2, vy + (clip[1] / divisor + 1) * vh / 2)


for _count in (2, 3, 4):
    for _suffix in "fdis":
        for _vector in ("", "v"):
            _api[f"glRasterPos{_count}{_suffix}{_vector}"] = lambda *v: _raster_position(*_flat(v))
            if _count < 4:
                _api[f"glWindowPos{_count}{_suffix}{_vector}"] = lambda *v: _window_position(*_flat(v)[:2])


@_public
def glDrawPixels(width, height, form, kind, data):
    _context()
    texture = _gl.createTexture()
    _gl.activeTexture(C.TEXTURE0)
    _gl.bindTexture(C.TEXTURE_2D, texture)
    form, pixels, packed = _pixels(form, kind, int(width), int(height), data)
    alignment = _gl.getParameter(C.UNPACK_ALIGNMENT)
    if packed:
        _gl.pixelStorei(C.UNPACK_ALIGNMENT, 1)
    _gl.texImage2D(C.TEXTURE_2D, 0, form, int(width), int(height), 0, form, kind, pixels)
    _gl.pixelStorei(C.UNPACK_ALIGNMENT, alignment)
    for name in (C.TEXTURE_MIN_FILTER, C.TEXTURE_MAG_FILTER):
        _gl.texParameteri(C.TEXTURE_2D, name, C.NEAREST)
    saved = S.stacks, S.on, S.program, S.env, S.cur, S.polygon, S.bound_texture
    vx, vy, vw, vh = _gl.getParameter(C.VIEWPORT).to_py()
    x, y = S.raster[0] - vx, S.raster[1] - vy
    projection = (2 / vw, 0, 0, 0, 0, 2 / vh, 0, 0, 0, 0, -1, 0, -1, -1, 0, 1)
    S.stacks = {C.MODELVIEW: [_IDENTITY], C.PROJECTION: [projection], C.TEXTURE: [_IDENTITY]}
    S.on, S.program, S.env, S.polygon, S.bound_texture, S.dirty = {C.TEXTURE_2D}, 0, C.REPLACE, C.FILL, -1, True
    verts = []
    for u, v in ((0, 0), (1, 0), (0, 1), (1, 1)):
        verts += (x + u * width, y + v * height, 0, 1, 1, 1, 1, 1, 0, 0, 1, u, v)
    _gl.bindBuffer(C.ARRAY_BUFFER, S.stream)
    _gl.bufferData(C.ARRAY_BUFFER, to_js(array.array("f", verts)), C.STREAM_DRAW)
    _draw_batch(C.TRIANGLE_STRIP, S.stream, 4, "cnt")
    S.stacks, S.on, S.program, S.env, S.cur, S.polygon, S.bound_texture = saved
    S.dirty = True
    _gl.useProgram(S.objects["program"].get(S.program))
    _gl.bindTexture(C.TEXTURE_2D, S.objects["texture"].get(S.bound_texture))
    _gl.deleteTexture(texture)


# ---------------------------------------------------------------------------
# Shaders
# ---------------------------------------------------------------------------
_LEGACY_VERTEX = {
    "gl_Vertex": "in vec4 cc_Vertex;", "gl_Color": "in vec4 cc_Color;", "gl_Normal": "in vec3 cc_Normal;",
    "gl_MultiTexCoord0": "in vec4 cc_MultiTexCoord0;", "gl_FrontColor": "out vec4 cc_FrontColor;",
    "gl_TexCoord": "out vec4 cc_TexCoord[1];",
}
_LEGACY_BOTH = {
    "gl_ModelViewProjectionMatrix": "uniform mat4 cc_ModelViewProjectionMatrix;",
    "gl_ModelViewMatrix": "uniform mat4 cc_ModelViewMatrix;", "gl_ProjectionMatrix": "uniform mat4 cc_ProjectionMatrix;",
}


def _translate(source, kind):
    """Convert desktop GLSL to the GLSL ES 3.00 used by browsers."""
    version = re.search(r"^[ \t]*#[ \t]*version[ \t]+(\d+)([^\n]*)$", source, re.M)
    if version and "es" in version[2]:
        return source.lstrip()
    # Keep the line so compiler messages still match the student's file.
    body = source[:version.start()] + source[version.end():] if version else source
    body = re.sub(r"^[ \t]*#[ \t]*extension[^\n]*$", "", body, flags=re.M)
    vertex = kind == C.VERTEX_SHADER
    head = []
    if not version or int(version[1]) < 130 or "gl_FragColor" in body:
        body = re.sub(r"\battribute\b", "in", body)
        body = re.sub(r"\bvarying\b", "out" if vertex else "in", body)
        body = re.sub(r"\btexture(2D|Cube)\b", "texture", body)
        body = re.sub(r"\bftransform\s*\(\s*\)", "(gl_ModelViewProjectionMatrix * gl_Vertex)", body)
        body = re.sub(r"\bgl_NormalMatrix\b", "transpose(inverse(mat3(gl_ModelViewMatrix)))", body)
        if not vertex:
            if re.search(r"\bgl_Color\b", body):
                body = re.sub(r"\bgl_Color\b", "cc_FrontColor", body)
                head.append("in vec4 cc_FrontColor;")
            if re.search(r"\bgl_TexCoord\b", body):
                head.append("in vec4 cc_TexCoord[1];")
                body = re.sub(r"\bgl_TexCoord\b", "cc_TexCoord", body)
            if re.search(r"\bgl_FragColor\b", body):
                head.append("out vec4 cc_FragColor;")
                body = re.sub(r"\bgl_FragColor\b", "cc_FragColor", body)
        for name, declaration in {**(_LEGACY_VERTEX if vertex else {}), **_LEGACY_BOTH}.items():
            body, used = re.subn(rf"\b{name}\b", "cc_" + name[3:], body)
            if used:
                head.append(declaration)
    return ("#version 300 es\nprecision highp float; precision highp int; precision highp sampler2D;\n"
            + "\n".join(head) + "\n#line 1\n" + body)


@_public
def glCreateShader(kind):
    _context()
    if kind not in (C.VERTEX_SHADER, C.FRAGMENT_SHADER):
        raise NotImplementedError("Game Studio supports only vertex and fragment shaders")
    number, S.next_id = S.next_id, S.next_id + 1
    S.objects["shader"][number], S.kinds[number] = _gl.createShader(kind), kind
    return number


@_public
def glShaderSource(shader, source, *_ignored):
    _context()
    parts = [source] if isinstance(source, (str, bytes)) else source
    text = "".join(part.decode() if isinstance(part, bytes) else part for part in parts)
    S.sources[int(shader)] = text
    _gl.shaderSource(_find("shader", shader), _translate(text, S.kinds[int(shader)]))


@_public
def glCompileShader(shader):
    _context().compileShader(_find("shader", shader))


@_public
def glGetShaderiv(shader, name):
    value = _context().getShaderParameter(_find("shader", shader), name) if name != 0x8B84 else len(glGetShaderInfoLog(shader))
    return int(value)


@_public
def glGetShaderInfoLog(shader):
    log = str(_context().getShaderInfoLog(_find("shader", shader)) or "")
    if "ERROR" in log and re.search(r"convert|operand|dimension mismatch|no matching", log):
        log += "\nTip: browsers do not turn whole numbers into decimals in shaders. Write 1.0 instead of 1."
    return log


@_public
def glCreateProgram():
    number, S.next_id = S.next_id, S.next_id + 1
    S.objects["program"][number] = _context().createProgram()
    return number


@_public
def glAttachShader(program, shader):
    _context().attachShader(_find("program", program), _find("shader", shader))


@_public
def glDetachShader(program, shader):
    _context().detachShader(_find("program", program), _find("shader", shader))


@_public
def glBindAttribLocation(program, index, name):
    _context().bindAttribLocation(_find("program", program), index, name.decode() if isinstance(name, bytes) else name)


@_public
def glLinkProgram(program):
    item = _find("program", program) if _context() else None
    for index, name in enumerate(("cc_Vertex", "cc_Color", "cc_Normal", "cc_MultiTexCoord0")):
        _gl.bindAttribLocation(item, index, name)
    _gl.linkProgram(item)
    names = ("cc_ModelViewMatrix", "cc_ProjectionMatrix", "cc_ModelViewProjectionMatrix")
    S.legacy_programs[int(program)] = {name: _gl.getUniformLocation(item, name) for name in names} if _gl.getProgramParameter(item, C.LINK_STATUS) else {}


@_public
def glValidateProgram(program):
    _context().validateProgram(_find("program", program))


@_public
def glGetProgramiv(program, name):
    return int(_context().getProgramParameter(_find("program", program), name)) if name != 0x8B84 else len(glGetProgramInfoLog(program))


@_public
def glGetProgramInfoLog(program):
    return str(_context().getProgramInfoLog(_find("program", program)) or "")


@_public
def glUseProgram(program):
    _context()
    _gl.useProgram(_find("program", program or 0))
    S.program, S.dirty = int(program or 0), True


@_public
def glDeleteShader(shader):
    item = S.objects["shader"].pop(int(shader), None)
    if item is not None:
        _context().deleteShader(item)


@_public
def glDeleteProgram(program):
    item = S.objects["program"].pop(int(program), None)
    if item is not None:
        _context().deleteProgram(item)


@_public
def glGetAttribLocation(program, name):
    return int(_context().getAttribLocation(_find("program", program), name.decode() if isinstance(name, bytes) else name))


@_public
def glGetUniformLocation(program, name):
    name = name.decode() if isinstance(name, bytes) else name
    key = (int(program), name)
    if key not in S.uniform_ids:
        location = _context().getUniformLocation(_find("program", program), name)
        if not location:
            return -1
        S.uniform_ids[key] = len(S.uniforms)
        S.uniforms[S.uniform_ids[key]] = location
    return S.uniform_ids[key]


@_public
def glGetUniformBlockIndex(program, name):
    return int(_context().getUniformBlockIndex(_find("program", program), name))


@_public
def glUniformBlockBinding(program, index, binding):
    _context().uniformBlockBinding(_find("program", program), index, binding)


def _uniforms():
    for count in (1, 2, 3, 4):
        for suffix, convert in (("f", float), ("i", int), ("ui", int)):
            def single(location, *values, _js=f"uniform{count}{suffix}", _c=convert):
                if location is not None and location >= 0:
                    getattr(_context(), _js)(S.uniforms[location], *[_c(value) for value in values])

            def many(location, _count, values=None, _js=f"uniform{count}{suffix}v", _s=suffix):
                if values is None:
                    values = _count
                if location is not None and location >= 0:
                    data = _f32(values) if _s == "f" else _i32(values) if _s == "i" else to_js(array.array("I", _flat(values)))
                    getattr(_context(), _js)(S.uniforms[location], data)
            _api[f"glUniform{count}{suffix}"], _api[f"glUniform{count}{suffix}v"] = single, many
    for size in ("2", "3", "4", "2x3", "3x2", "2x4", "4x2", "3x4", "4x3"):
        def matrix(location, _count, transpose, values, _js=f"uniformMatrix{size}fv"):
            if location is not None and location >= 0:
                getattr(_context(), _js)(S.uniforms[location], bool(transpose), _f32(values))
        _api[f"glUniformMatrix{size}fv"] = matrix


_uniforms()


class ShaderProgram(int):
    """A program number that also supports 'with program:' as in PyOpenGL."""

    def __enter__(self):
        glUseProgram(self)
        return self

    def __exit__(self, *_error):
        glUseProgram(0)


class ShaderCompilationError(RuntimeError):
    pass


class ShaderLinkError(RuntimeError):
    pass


def compileShader(source, kind):
    shader = glCreateShader(kind)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, C.COMPILE_STATUS):
        raise ShaderCompilationError(f"The shader could not be compiled:\n{glGetShaderInfoLog(shader)}")
    return shader


def compileProgram(*shaders, validate=True):
    program = glCreateProgram()
    for shader in shaders:
        glAttachShader(program, shader)
    glLinkProgram(program)
    if not glGetProgramiv(program, C.LINK_STATUS):
        raise ShaderLinkError(f"The shaders do not fit together:\n{glGetProgramInfoLog(program)}")
    for shader in shaders:
        glDeleteShader(shader)
    return ShaderProgram(program)


class VBO:
    """OpenGL.arrays.vbo.VBO, covering its usual bind/unbind use."""

    def __init__(self, data, usage=None, target=None, size=None):
        self.data, self.usage = data, usage or C.STATIC_DRAW
        self.target = {"GL_ARRAY_BUFFER": C.ARRAY_BUFFER, "GL_ELEMENT_ARRAY_BUFFER": C.ELEMENT_ARRAY_BUFFER}.get(target, target) or C.ARRAY_BUFFER
        self.buffer = None

    def bind(self):
        if self.buffer is None:
            self.buffer = _api["glGenBuffers"](1)
            glBindBuffer(self.target, self.buffer)
            glBufferData(self.target, self.data, self.usage)
        glBindBuffer(self.target, self.buffer)

    def unbind(self):
        glBindBuffer(self.target, 0)

    def set_array(self, data, size=None):
        self.data = data
        if self.buffer is not None:
            self.delete()

    def delete(self):
        if self.buffer is not None:
            _api["glDeleteBuffers"](1, [self.buffer])
            self.buffer = None

    def __add__(self, offset):
        return ctypes.c_void_p(offset)

    def __len__(self):
        return len(self.data)

    __enter__ = bind

    def __exit__(self, *_error):
        self.unbind()


# ---------------------------------------------------------------------------
# Calls people may meet in tutorials that a browser cannot do
# ---------------------------------------------------------------------------
def _unsupported(name, advice=""):
    def fn(*_args, **_kwargs):
        raise NotImplementedError(f"{name} is not supported in Game Studio.{' ' + advice if advice else ''}")
    return fn


for _name, _advice in {
    "glClipPlane": "", "glLineStipple": "", "glPolygonStipple": "", "glAccum": "", "glBitmap": "Draw text with a pygame font and glDrawPixels.",
    "glRenderMode": "", "glSelectBuffer": "", "glInitNames": "", "glPushName": "", "glLoadName": "", "glPopName": "",
    "glFeedbackBuffer": "", "glMap1f": "", "glMap2f": "", "glEvalCoord1f": "", "glEvalCoord2f": "", "glEvalMesh2": "",
    "glMapBuffer": "Use glBufferSubData.", "glMapBufferRange": "Use glBufferSubData.", "glUnmapBuffer": "",
    "glTexImage1D": "Use glTexImage2D.", "glTexImage3D": "", "glTexGeni": "", "glTexGenfv": "", "glGetTexImage": "",
    "glPatchParameteri": "", "glDispatchCompute": "", "glDrawElementsBaseVertex": "", "glMultiDrawArrays": "",
    "glInterleavedArrays": "", "glMultiTexCoord2f": "", "glPixelZoom": "", "glCopyPixels": "", "glUniform1d": "",
    "glVertexAttribLPointer": "", "glBufferStorage": "Use glBufferData.",
}.items():
    _api[_name] = _unsupported(_name, _advice)


# ---------------------------------------------------------------------------
# OpenGL.GLU
# ---------------------------------------------------------------------------
def _in_glu(fn):
    _glu[fn.__name__] = fn
    return fn


@_in_glu
def gluPerspective(fovy, aspect, near, far):
    f = 1 / math.tan(math.radians(fovy) / 2)
    _api["glMultMatrixf"]((f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1,
                           0, 0, 2 * far * near / (near - far), 0))


@_in_glu
def gluOrtho2D(left, right, bottom, top):
    _api["glOrtho"](left, right, bottom, top, -1, 1)


@_in_glu
def gluLookAt(ex, ey, ez, cx, cy, cz, ux, uy, uz):
    def unit(v):
        length = math.sqrt(sum(value * value for value in v)) or 1.0
        return [value / length for value in v]

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    f = unit((cx - ex, cy - ey, cz - ez))
    s = unit(cross(f, (ux, uy, uz)))
    u = cross(s, f)
    _api["glMultMatrixf"]((s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, 0, 0, 0, 1))
    _api["glTranslatef"](-ex, -ey, -ez)


def _projection_inputs(model, projection, view):
    _context()
    model = [float(v) for v in _flat(model)] if model is not None else S.stacks[C.MODELVIEW][-1]
    projection = [float(v) for v in _flat(projection)] if projection is not None else S.stacks[C.PROJECTION][-1]
    view = _flat(view) if view is not None else _gl.getParameter(C.VIEWPORT).to_py()
    return _mul(projection, model), view


@_in_glu
def gluProject(x, y, z, model=None, proj=None, view=None):
    matrix, view = _projection_inputs(model, proj, view)
    clip = _transform(matrix, (x, y, z, 1.0))
    if not clip[3]:
        raise ValueError("gluProject could not project this point")
    nx, ny, nz = (value / clip[3] for value in clip[:3])
    return view[0] + view[2] * (nx + 1) / 2, view[1] + view[3] * (ny + 1) / 2, (nz + 1) / 2


@_in_glu
def gluUnProject(x, y, z, model=None, proj=None, view=None):
    matrix, view = _projection_inputs(model, proj, view)
    # Solve matrix * v = point with Gauss-Jordan elimination.
    point = ((x - view[0]) / view[2] * 2 - 1, (y - view[1]) / view[3] * 2 - 1, 2 * z - 1, 1.0)
    rows = [[matrix[row + 4 * column] for column in range(4)] + [point[row]] for row in range(4)]
    for column in range(4):
        pivot = max(range(column, 4), key=lambda row: abs(rows[row][column]))
        if abs(rows[pivot][column]) < 1e-12:
            raise ValueError("gluUnProject could not reverse the current matrices")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        rows[column] = [value / rows[column][column] for value in rows[column]]
        for row in range(4):
            if row != column:
                rows[row] = [a - rows[row][column] * b for a, b in zip(rows[row], rows[column])]
    result = [row[4] for row in rows]
    if not result[3]:
        raise ValueError("gluUnProject could not reverse the current matrices")
    return tuple(value / result[3] for value in result[:3])


@_in_glu
def gluErrorString(code):
    return next((key.encode() for key, value in _api.items() if value == code and "INVALID" in key), b"no error" if not code else b"unknown error")


@_in_glu
def gluBuild2DMipmaps(target, internal, width, height, form, kind, data):
    glTexImage2D(target, 0, internal, width, height, 0, form, kind, data)
    _gl.generateMipmap(target)
    return 0


class _Quadric:
    def __init__(self):
        self.style, self.textured, self.sign = 100012, False, 1.0


_glu.update(GLU_POINT=100010, GLU_LINE=100011, GLU_FILL=100012, GLU_SILHOUETTE=100013, GLU_SMOOTH=100000,
            GLU_FLAT=100001, GLU_NONE=100002, GLU_OUTSIDE=100020, GLU_INSIDE=100021, gluNewQuadric=_Quadric,
            gluDeleteQuadric=lambda _q: None, gluQuadricNormals=lambda _q, _n: None)


@_in_glu
def gluQuadricTexture(quadric, on):
    quadric.textured = bool(on)


@_in_glu
def gluQuadricDrawStyle(quadric, style):
    quadric.style = style


@_in_glu
def gluQuadricOrientation(quadric, side):
    quadric.sign = -1.0 if side == 100021 else 1.0


def _shape(key, style, sign, textured, grid):
    """Draw a grid of (position, normal, uv) rows as quads, reusing its buffer."""
    if key not in S.shapes:
        if len(S.shapes) > 128:
            for buffer, _count in S.shapes.values():
                _gl.deleteBuffer(buffer)
            S.shapes.clear()
        rows, verts = grid(), []
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a) - 1):
                corners = (a[i], b[i], b[i + 1], a[i + 1])
                for position, normal, uv in corners if sign > 0 else reversed(corners):
                    verts += (*position, 1.0, 1.0, 1.0, 1.0, 1.0, *[value * sign for value in normal], *uv)
        S.shapes[key] = (_upload(verts), len(verts) // 13)
    buffer, count = S.shapes[key]
    saved = S.polygon
    S.polygon = {100010: C.POINT, 100011: C.LINE, 100013: C.LINE}.get(style, saved)
    _draw_batch(C.QUADS, buffer, count, "nt" if textured else "n")
    S.polygon = saved


@_listed
def _sphere(radius, slices, stacks, style=100012, sign=1.0, textured=False):
    _context()

    def grid():
        rows = []
        for j in range(stacks + 1):
            polar = math.pi * j / stacks
            row = []
            for i in range(slices + 1):
                around = math.tau * i / slices
                n = (-math.sin(around) * math.sin(polar), math.cos(around) * math.sin(polar), math.cos(polar))
                row.append(((n[0] * radius, n[1] * radius, n[2] * radius), n, (i / slices, 1 - j / stacks)))
            rows.append(row)
        return rows
    _shape(("sphere", radius, slices, stacks, sign), style, sign, textured, grid)


@_listed
def _cylinder(base, top, height, slices, stacks, style=100012, sign=1.0, textured=False):
    _context()

    def grid():
        slope = (base - top) / height if height else 0.0
        length = math.sqrt(1 + slope * slope)
        rows = []
        for j in range(stacks, -1, -1):
            t = j / stacks
            radius = base + (top - base) * t
            row = []
            for i in range(slices + 1):
                around = math.tau * i / slices
                x, y = math.sin(around), math.cos(around)
                row.append(((x * radius, y * radius, height * t), (x / length, y / length, slope / length), (i / slices, t)))
            rows.append([(p, n, uv) for p, n, uv in reversed(row)])
        return rows
    _shape(("cylinder", base, top, height, slices, stacks, sign), style, sign, textured, grid)


@_listed
def _disk(inner, outer, slices, loops, style=100012, sign=1.0, textured=False):
    _context()

    def grid():
        rows = []
        for j in range(loops + 1):
            radius = inner + (outer - inner) * j / loops
            row = []
            for i in range(slices + 1):
                around = math.tau * i / slices
                x, y = math.cos(around) * radius, math.sin(around) * radius
                row.append(((x, y, 0.0), (0.0, 0.0, 1.0), (x / outer / 2 + 0.5, y / outer / 2 + 0.5)))
            rows.append(row)
        return rows
    _shape(("disk", inner, outer, slices, loops, sign), style, sign, textured, grid)


@_in_glu
def gluSphere(quadric, radius, slices, stacks):
    _sphere(float(radius), int(slices), int(stacks), quadric.style, quadric.sign, quadric.textured)


@_in_glu
def gluCylinder(quadric, base, top, height, slices, stacks):
    _cylinder(float(base), float(top), float(height), int(slices), int(stacks), quadric.style, quadric.sign, quadric.textured)


@_in_glu
def gluDisk(quadric, inner, outer, slices, loops):
    _disk(float(inner), float(outer), int(slices), int(loops), quadric.style, quadric.sign, quadric.textured)


# ---------------------------------------------------------------------------
# OpenGL.GLUT: pygame opens the window, so only the shapes are useful
# ---------------------------------------------------------------------------
@_listed
def _cube(size, style):
    _context()
    key = ("cube", size)
    if key not in S.shapes:
        h, verts = size / 2, []
        for axis in range(3):
            for sign in (1.0, -1.0):
                normal = [0.0, 0.0, 0.0]
                normal[axis] = sign
                corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
                for a, b in corners if sign > 0 else reversed(corners):
                    p = [0.0, 0.0, 0.0]
                    p[axis], p[(axis + 1) % 3], p[(axis + 2) % 3] = sign * h, a * h, b * h
                    verts += (*p, 1.0, 1.0, 1.0, 1.0, 1.0, *normal, (a + 1) / 2, (b + 1) / 2)
        S.shapes[key] = (_upload(verts), 24)
    buffer, count = S.shapes[key]
    saved, S.polygon = S.polygon, C.LINE if style == 100011 else S.polygon
    _draw_batch(C.QUADS, buffer, count, "n")
    S.polygon = saved


_glut.update(
    glutInit=lambda *_args: None, glutInitDisplayMode=lambda *_args: None,
    glutSolidCube=lambda size: _cube(float(size), 100012), glutWireCube=lambda size: _cube(float(size), 100011),
    glutSolidSphere=lambda radius, slices, stacks: _sphere(float(radius), int(slices), int(stacks)),
    glutWireSphere=lambda radius, slices, stacks: _sphere(float(radius), int(slices), int(stacks), 100011),
)
for _name in ("glutCreateWindow", "glutMainLoop", "glutDisplayFunc", "glutIdleFunc", "glutSwapBuffers", "glutPostRedisplay"):
    _glut[_name] = _unsupported(_name, "Use pygame for the window, events and display.flip().")
for _name in ("glutSolidTeapot", "glutWireTeapot", "glutSolidTorus", "glutWireTorus", "glutSolidCone", "glutWireCone", "glutBitmapCharacter", "glutBitmapString"):
    _glut[_name] = _unsupported(_name)
_glut.update(GLUT_RGB=0, GLUT_RGBA=0, GLUT_DOUBLE=2, GLUT_DEPTH=16)


# ---------------------------------------------------------------------------
# Make "from OpenGL.GL import *" work
# ---------------------------------------------------------------------------
def _module(name, members, package=False):
    module = types.ModuleType(name)
    module.__dict__.update(members)

    def missing(attribute):
        if attribute.startswith("__"):
            raise AttributeError(attribute)
        raise AttributeError(f"{attribute} is not available in Game Studio's {name}")
    module.__getattr__ = missing
    if package:
        module.__path__ = []
    sys.modules[name] = module
    parent, _, child = name.rpartition(".")
    if parent:
        setattr(sys.modules[parent], child, module)


def install():
    # The table holds the recordable versions, so let internal calls use them too.
    for name in list(_api):
        if name in globals():
            globals()[name] = _api[name]
    _module("OpenGL", dict(ERROR_CHECKING=True, ERROR_LOGGING=True, __version__="3.1 (Game Studio)"), package=True)
    _module("OpenGL.error", dict(GLError=GLError, Error=GLError, NullFunctionError=NotImplementedError))
    _module("OpenGL.GL", dict(_api, GLError=GLError), package=True)
    _module("OpenGL.GL.shaders", dict(_api, compileShader=compileShader, compileProgram=compileProgram, ShaderProgram=ShaderProgram,
                                      ShaderCompilationError=ShaderCompilationError, ShaderLinkError=ShaderLinkError))
    _module("OpenGL.GLU", _glu)
    _module("OpenGL.GLUT", _glut)
    _module("OpenGL.arrays", {}, package=True)
    _module("OpenGL.arrays.vbo", dict(VBO=VBO))
