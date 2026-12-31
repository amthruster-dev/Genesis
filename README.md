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

Run `genesis list` to see available modules, `genesis run <module> --param key=value ...`
to generate a design.

## Status

Early scaffold, growing one module at a time. Still to add: battery,
structural/mechanical.

## Downloads

Windows builds are published automatically to the
[Releases](../../releases) page every time changes are pushed to `main`.
Download the latest `Genesis-windows.zip` from there.

## Development

```
pip install -e .[dev]
pytest
```
