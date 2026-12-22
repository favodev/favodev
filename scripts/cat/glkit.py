"""Mini motor: corre un fragment shader fuera de pantalla y devuelve cuadros RGBA (con supersampling)."""
import os

os.environ.setdefault("SHIM_MCCOMPAT", "0x800000001")  # en notebooks con dos GPU, pide la NVIDIA
import moderngl
import numpy as np

VS = "#version 330\nin vec2 v;void main(){gl_Position=vec4(v,0,1);}"


class Shader:
    def __init__(self, frag, w, h, ss=2, strips=6, outs=1):
        self.c = moderngl.create_standalone_context()
        self.w, self.h, self.ss, self.strips = w, h, ss, strips
        self.p = self.c.program(vertex_shader=VS, fragment_shader="#version 330\nlayout(location=0) out vec4 O;uniform vec2 R;\n" + frag)
        vb = self.c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.va = self.c.vertex_array(self.p, [(vb, "2f", "v")])
        self.outs = outs
        self.f = self.c.framebuffer([self.c.texture((w * ss, h * ss), 4, dtype="f2") for _ in range(outs)])
        if "R" in self.p:
            self.p["R"].value = (w * ss, h * ss)

    def tex(self, name, arr, unit=0, linear=True, repeat=(False, False)):
        arr = np.ascontiguousarray(arr.astype("f4"))
        t = self.c.texture((arr.shape[1], arr.shape[0]), 1 if arr.ndim == 2 else arr.shape[2], arr.tobytes(), dtype="f4")
        t.filter = (moderngl.LINEAR, moderngl.LINEAR) if linear else (moderngl.NEAREST, moderngl.NEAREST)
        t.repeat_x, t.repeat_y = repeat
        t.use(unit)
        self.p[name].value = unit

    def render(self, **u):
        """Devuelve float32 HxWx4, fila 0 arriba."""
        for k, v in u.items():
            if k in self.p:
                self.p[k].value = v
        self.f.use()
        H = self.h * self.ss
        step = -(-H // self.strips)
        for y in range(0, H, step):  # por franjas: ningún draw largo bloquea la GPU
            self.f.scissor = (0, y, self.w * self.ss, min(step, H - y))
            self.va.render(moderngl.TRIANGLES, vertices=3)
            self.c.finish()
        self.f.scissor = None
        s, r = self.ss, []
        for k in range(self.outs):
            a = np.frombuffer(self.f.read(components=4, attachment=k, dtype="f2"), "f2").reshape(H, self.w * s, 4).astype("f4")[::-1]
            r.append(a.reshape(self.h, s, self.w, s, 4).mean((1, 3)) if s > 1 else a)
        return r[0] if self.outs == 1 else r


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype("u1")
