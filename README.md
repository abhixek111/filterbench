# FilterBench

A small, dependency-free Python toolkit for learning, designing and checking
**ideal first-order passive RC filters** before grabbing resistors and
capacitors from a student electronics lab.

Unlike a simple cutoff-frequency calculator, FilterBench includes source and
load resistance, standard component series, component tolerance corners,
frequency sweeps and an exportable SPICE netlist.

## Quick start

Python 3.10+ is required. No external packages or network connection are needed.

From the repository directory:

    python -m filterbench analyze lowpass --r 1000 --c 1e-6 --freq 10 159.154943 1000
    python -m filterbench select lowpass --target 1000 --series 12 --count 5
    python -m filterbench analyze highpass --r 1000 --c 100e-9 --source 50 --load 10000
    python -m filterbench sweep lowpass --r 1000 --c 1e-6 --start 10 --stop 10000 --points 80 --out response.csv
    python -m filterbench spice highpass --r 1000 --c 1e-6 --start 10 --stop 10000 --out filter.cir

All inputs are SI units: ohms, farads and hertz. Thus 4.7 kΩ is 4700, and
100 nF is 100e-9. Output files must not already exist, preventing accidental
overwrites. CSV output has frequency, voltage magnitude, gain in dB and phase.
The netlist uses AC 1 V at the input, is suitable for educational SPICE AC
sweeps, and can be inspected with a simulator such as ngspice (optional; not
needed to run FilterBench). With ngspice installed, try `ngspice -b filter.cir`.

### Example: pick components from stock

    python -m filterbench select lowpass --target 1000 --r-min 1000 --r-max 47000 --c-min 1e-9 --c-max 1e-6 --series 24

Results are ranked by the absolute logarithmic cutoff error (relative frequency
ratio), then higher passband gain, then component values. The JSON reports the
actual cutoff, passband voltage gain and signed frequency error. E12 and E24
nominal values are used as preferred parts lists, **not as a guarantee of
stock, tolerance, capacitor voltage rating, or manufacturer availability**.

## Theory

For low-pass, the source sees a series resistor and a shunt capacitor. A
resistive load is connected in parallel with the capacitor. With source
resistance Rs and load RL, define the gain K = RL/(Rs+R+RL) and time constant
τ = ((Rs+R) || RL) C; an open load produces K=1 and τ=(Rs+R)C.

For high-pass, the capacitor is in series and R is shunted by RL.
Let Rp=R || RL, where an open load gives Rp=R. K=Rp/(Rs+Rp) and τ=(Rs+Rp)C.

The cutoff is 1/(2πτ); transfer functions are K/(1+jωτ) (low-pass) and
Kjωτ/(1+jωτ) (high-pass). Cutoff is -3.0103 dB **relative to the passband**, not
necessarily relative to the input. Tolerance analysis evaluates all four
combinations of R ± tolerance and C ± tolerance, holding source and load
fixed, and reports extrema. Defaults are 5% and 10%; override with
`--rtol 0.01 --ctol 0.05`.

## Python API

    from filterbench import RCFilter, sweep, select
    f = RCFilter("lowpass", 1000, 1e-6, source=50, load=10000)
    print(f.cutoff, f.gain)
    print(f.response(1000))
    print([corner.cutoff for corner in f.corners(.01, .05)])
    print(list(sweep(f, 10, 10000, 4)))

## Development

    python -m unittest discover -s tests -v

The tests cover nominal cutoff/phase, loaded circuits, corners, component
selection, frequency sweep, netlist structure, invalid input, and exact CLI
invocations including no-overwrite exports. GitHub Actions runs tests when
the repository is hosted on GitHub.

## Limits and safety

This is **educational low-voltage, small-signal analysis**, not a certified
design or simulator. It assumes ideal lumped R and C, linear resistive source
and load, no parasitic elements, no ESR, no noise, and no temperature drift.
The tolerance calculation is not Monte Carlo and does not include source
or load variability. SPICE netlist generation is tested structurally; no
claim is made that it was independently run in a simulator. Verify physical
measurements in a current-limited low-voltage lab and follow component
ratings. Not intended for mains, high-voltage, medical, automotive,
or safety-critical designs. No measurements or hardware validation claim.

## License

MIT.
