# Genesis

Genesis is a parametric computational-engineering tool for Windows: define
input parameters for a part, and Genesis generates 3D geometry, runs
theoretical physics predictions (flow, thermal, acoustic, structural,
electrical — depending on the module), and exports files ready for
3D-printing and manufacturing.

Same pipeline for every module:

```
parameters -> geometry -> simulation (theoretical) -> output (model + report)
```

## Modules

- `muffler` — exhaust flow/acoustic design (backpressure + transmission loss)
- `rocket_motor` — converging-diverging nozzle design (thrust, Isp, exit Mach)
- `actuator` — electromagnetic solenoid actuator (turns, force, power)
- `heat_exchanger` — shell-and-tube design (effectiveness-NTU thermal performance)
- `magnetism` — permanent-magnet pair design (attraction/repulsion force, field strength)
- `battery` — cell-pack design (voltage, capacity, energy density, runtime)
- `structural_bracket` — cantilever bracket design (bending stress, deflection, safety factor)
- `pump` — centrifugal impeller design (flow rate, head, hydraulic power)
- `propeller` — propeller/fan blade design (thrust, torque, power via momentum theory)
- `gear` — spur gear design (ratio, tooth bending stress via Lewis equation)
- `spring` — helical compression spring design (spring rate, stress, life)
- `antenna` — half-wave dipole design (element length, gain, impedance)
- `piping` — pipe/manifold design (pressure drop, flow velocity, fittings)
- `heatsink` — finned heatsink design (thermal resistance, temp rise)
- `bearing` — ball bearing design (dynamic load rating, L10 life)

Run `genesis list` to see available modules, `genesis run <module> --param key=value ...`
to generate a design.

## Status

15 modules built, each theoretical (uncalibrated against real test
data — see each module's output warnings/notes). Not included:
perpetual motion (violates conservation of energy, not a real
engineering domain) and a standalone "gravity" module (not a
buildable device on its own).

## Downloads

Windows builds are published automatically to the
[Releases](../../releases) page every time changes are pushed to `main`.
Download the latest `Genesis-windows.zip` from there.

## Development

```
pip install -e .[dev]
pytest
```

## License, Terms & Disclaimer

This is proprietary software — see [LICENSE.md](LICENSE.md). Before
using Genesis or any design it generates, read
[TERMS_AND_DISCLAIMER.md](TERMS_AND_DISCLAIMER.md).
