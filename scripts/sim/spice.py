"""Minimal driver for the ngspice.dll that ships with KiCad 7 (no separate install, no windows)."""
import os, ctypes as C
import numpy as np
BIN = r'C:\Program Files\KiCad\7.0\bin'


class _Vec(C.Structure):
    _fields_ = [('name', C.c_char_p), ('type', C.c_int), ('flags', C.c_short), ('re', C.POINTER(C.c_double)),
                ('cx', C.c_void_p), ('n', C.c_int)]


log = []
_S = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
_E = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
_D = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_void_p)
_B = C.CFUNCTYPE(C.c_int, C.c_bool, C.c_int, C.c_void_p)
_cb = (_S(lambda s, i, u: log.append(s.decode(errors='replace')) or 0), _S(lambda s, i, u: 0),
       _E(lambda *a: 0), _D(lambda *a: 0), _D(lambda *a: 0), _B(lambda *a: 0))
os.add_dll_directory(BIN)
_ng = C.CDLL(os.path.join(BIN, 'ngspice.dll'))
_ng.ngGet_Vec_Info.restype = C.POINTER(_Vec)
_ng.ngSpice_Init(*_cb, None)


def cmd(s):
    return _ng.ngSpice_Command(s.encode())


def run(netlist, *vecs):
    """netlist: body without title / .end.  Returns the wanted vectors as arrays (first: time)."""
    cmd('destroy all')
    del log[:]
    lines = ['* sim'] + [l.strip() for l in netlist.strip().split('\n') if l.strip()] + ['.end']
    arr = (C.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    if _ng.ngSpice_Circ(arr):
        raise RuntimeError('\n'.join(log[-15:]))
    cmd('run')
    out = []
    for v in ('time',) + vecs:
        p = _ng.ngGet_Vec_Info(v.encode())
        if not p:
            raise RuntimeError('no vector %s\n%s' % (v, '\n'.join(log[-15:])))
        out.append(np.ctypeslib.as_array(p.contents.re, (p.contents.n,)).copy())
    return out
