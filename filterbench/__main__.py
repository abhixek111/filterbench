import argparse
import csv
import json
import math
from pathlib import Path
from .core import RCFilter, select, sweep

def describe(f):
    return dict(kind=f.kind,r_ohm=f.r,c_farad=f.c,cutoff_hz=f.cutoff,gain=f.gain)

def cli():
    parser=argparse.ArgumentParser(description="FilterBench: educational ideal, loaded RC analysis in SI units.")
    sub=parser.add_subparsers(dest="cmd",required=True)
    for name in ("analyze","select","sweep","spice"):
        p=sub.add_parser(name); p.add_argument("kind",choices=["lowpass","highpass"])
        p.add_argument("--source",type=float,default=0,help="source resistance in ohms")
        p.add_argument("--load",type=float,help="load resistance in ohms (default ideal open)")
        if name=="select":
            p.add_argument("--target",type=float,required=True);p.add_argument("--series",type=int,choices=[12,24],default=12);p.add_argument("--count",type=int,default=5)
            for arg,default in (("r-min",100),("r-max",100000),("c-min",100e-12),("c-max",100e-6)):
                p.add_argument("--"+arg,type=float,default=default)
        else:
            p.add_argument("--r",type=float,required=True);p.add_argument("--c",type=float,required=True)
        if name=="analyze":
            p.add_argument("--rtol",type=float,default=.05);p.add_argument("--ctol",type=float,default=.1)
            p.add_argument("--freq",type=float,nargs="*",default=[])
        if name in ("sweep","spice"):
            p.add_argument("--start",type=float,required=True);p.add_argument("--stop",type=float,required=True)
            p.add_argument("--points",type=int,default=100,help="total rows for sweep; points/decade for spice")
            p.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    try:
        if a.cmd=="select":
            fs=select(a.kind,a.target,a.source,a.load,a.series,a.count,a.r_min,a.r_max,a.c_min,a.c_max)
            print(json.dumps([dict(describe(f),error_pct=100*(f.cutoff/a.target-1)) for f in fs],indent=2));return
        f=RCFilter(a.kind,a.r,a.c,a.source,a.load)
        if a.cmd=="analyze":
            corners=f.corners(a.rtol,a.ctol)
            out=describe(f);out["cutoff_corner_hz"]=[min(c.cutoff for c in corners),max(c.cutoff for c in corners)]
            out["gain_corner"]=[min(c.gain for c in corners),max(c.gain for c in corners)]
            out["response"]=[dict(frequency_hz=x,magnitude=abs(f.response(x)),phase_deg=math.degrees(math.atan2(f.response(x).imag,f.response(x).real))) for x in a.freq]
            print(json.dumps(out,indent=2))
        elif a.cmd=="sweep":
            rows=list(sweep(f,a.start,a.stop,a.points))
            with a.out.open("x",newline="") as file:
                w=csv.writer(file);w.writerow(["frequency_hz","magnitude","gain_db","phase_deg"]);w.writerows(rows)
        else:
            netlist=f.netlist(a.start,a.stop,a.points)
            with a.out.open("x") as file:file.write(netlist)
    except (ValueError,OSError) as error:
        parser.error(str(error))

if __name__=="__main__":
    cli()
