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

## Status

Early scaffold. Framework skeleton first, then one module at a time:

1. Framework skeleton (parameters -> geometry -> file export)
2. Muffler / exhaust flow module
3. Battery module
4. Heat exchanger module
5. Structural / mechanical module

## Downloads

Windows builds are published automatically to the
[Releases](../../releases) page every time changes are pushed to `main`.
Download the latest `Genesis-windows.zip` from there.

## Development

```
pip install -e .[dev]
pytest
```
