"""Ideal, loaded first-order passive RC filters, using SI units."""
import cmath
import itertools
import math
from dataclasses import dataclass

E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
E24 = (10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91)


def positive(name, x):
    if not math.isfinite(x) or x <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return x


def preferred_values(series, minimum, maximum):
    positive("minimum", minimum)
    positive("maximum", maximum)
    if minimum > maximum:
        raise ValueError("minimum exceeds maximum")
    if series not in (12, 24):
        raise ValueError("use E12 or E24")
    vals = E12 if series == 12 else E24
    return sorted({round(v * 10.0**e, 14) for e in range(math.floor(math.log10(minimum))-2,
        math.ceil(math.log10(maximum))+1) for v in vals if minimum <= v * 10.0**e <= maximum})


@dataclass(frozen=True)
class RCFilter:
    kind: str
    r: float
    c: float
    source: float = 0.0
    load: float | None = None

    def __post_init__(self):
        if self.kind not in ("lowpass", "highpass"):
            raise ValueError("kind must be lowpass or highpass")
        positive("R", self.r)
        positive("C", self.c)
        if not math.isfinite(self.source) or self.source < 0:
            raise ValueError("source must be finite and nonnegative")
        if self.load is not None:
            positive("load", self.load)

    @property
    def equivalent_r(self):
        base = self.source + self.r if self.kind == "lowpass" else self.r
        parallel = base if self.load is None else 1 / (1/base + 1/self.load)
        return parallel if self.kind == "lowpass" else self.source + parallel

    @property
    def gain(self):
        if self.kind == "lowpass":
            return 1.0 if self.load is None else self.load / (self.source+self.r+self.load)
        effective = self.r if self.load is None else 1/(1/self.r+1/self.load)
        return effective/(self.source+effective)

    @property
    def cutoff(self):
        return 1/(2*math.pi*self.equivalent_r*self.c)

    def response(self, frequency):
        if not math.isfinite(frequency) or frequency < 0:
            raise ValueError("frequency must be finite and nonnegative")
        x = 1j * frequency/self.cutoff
        return self.gain * (1 if self.kind == "lowpass" else x)/(1+x)

    def corners(self, r_tolerance=0.05, c_tolerance=0.10):
        for name, t in (("R",r_tolerance),("C",c_tolerance)):
            if not math.isfinite(t) or not 0 <= t < 1:
                raise ValueError(f"{name} tolerance must be between 0 and 1 (exclusive)")
        return [RCFilter(self.kind,self.r*(1+s*r_tolerance),self.c*(1+t*c_tolerance),
                         self.source,self.load) for s,t in itertools.product((-1,1),repeat=2)]

    def netlist(self, start, stop, points=100):
        positive("start",start); positive("stop",stop)
        if stop <= start or not 1 <= points <= 1000:
            raise ValueError("stop must exceed start; points/decade must be 1..1000")
        node = "n1" if self.source else "in"
        lines = ["* FilterBench first-order passive educational RC", "Vin in 0 AC 1"]
        if self.source:
            lines.append(f"Rsource in n1 {self.source:.12g}")
        if self.kind == "lowpass":
            lines.extend([f"R1 {node} out {self.r:.12g}",f"C1 out 0 {self.c:.12g}"])
        else:
            lines.extend([f"C1 {node} out {self.c:.12g}",f"R1 out 0 {self.r:.12g}"])
        if self.load is not None:
            lines.append(f"Rload out 0 {self.load:.12g}")
        lines.extend([f".ac dec {points} {start:.12g} {stop:.12g}",
                      ".print ac vm(out) vp(out)",".end"])
        return "\n".join(lines)+"\n"


def select(kind, target, source=0, load=None, series=12, count=5,
           r_min=100, r_max=100000, c_min=100e-12, c_max=100e-6):
    positive("target", target)
    if not 1 <= count <= 50:
        raise ValueError("count must be 1..50")
    rs = preferred_values(series,r_min,r_max)
    cs = preferred_values(series,c_min,c_max)
    pairs = [RCFilter(kind,r,c,source,load) for r,c in itertools.product(rs,cs)]
    return sorted(pairs,key=lambda f:(abs(math.log(f.cutoff/target)), -f.gain, f.r, f.c))[:count]


def sweep(filter_, start, stop, points):
    positive("start",start); positive("stop",stop)
    if not start < stop or not 2 <= points <= 10000:
        raise ValueError("stop must exceed start; points must be 2..10000")
    for i in range(points):
        hz = start * (stop/start)**(i/(points-1))
        h = filter_.response(hz)
        yield hz, abs(h), 20*math.log10(abs(h)), math.degrees(cmath.phase(h))
