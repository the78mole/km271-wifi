# openEMS build recipe (for a generic `docker-images` image)

Verified on 2026-12-24 in an Ubuntu 24.04 container (4 cores, 16 GB RAM). Ubuntu 24.04 ships no openEMS package, so it is built from source.

## Versions

| Component | Commit / version |
|---|---|
| openEMS-Project (super repo) | `dc75b9eb13d82b5acb95c2c71a68cbba84ba9970` |
| openEMS | `234dbb610ee87b565366067f6f82f7a6af555f31` (v0.37.0-114) |
| CSXCAD | `4f37125e0ef3425178401383365a9db6a87d1e8c` (v0.8.0-alpha1-23) |
| fparser | `4b9c845b449b520c4b8c5f23c74cd04820084f81` |
| CTB / QCSXCAD / AppCSXCAD / hyp2mat | not needed (`--disable-GUI`) |
| Compiler / CMake | gcc 13.3, cmake 3.28 |
| Python | 3.13 (venv); numpy 2.5.5, h5py 3.16, matplotlib 3.11, shapely 2.2, scipy 1.18 |

## Packages (Ubuntu 24.04, headless)

```
build-essential cmake git ca-certificates
libhdf5-dev libvtk9-dev libboost-all-dev libcgal-dev libtinyxml-dev
python3-dev python3-venv
```
(For the test I also installed qtbase5-dev/libvtk9-qt-dev, which `--disable-GUI` does not need. `libboost-all-dev` can be cut down to thread, program-options, system, date-time, serialization and chrono.)

## Build

```bash
git clone --recursive https://github.com/thliebig/openEMS-Project.git
cd openEMS-Project && git checkout dc75b9e && git submodule update --init --recursive
./update_openEMS.sh /opt/openEMS --disable-GUI --python --njobs=$(nproc)
# creates /opt/openEMS/{bin,lib} and a venv at /opt/openEMS/venv with CSXCAD + openEMS
/opt/openEMS/venv/bin/pip install shapely scipy matplotlib h5py
```
Build time: about 8 minutes on 4 cores, apt step excluded. The python step pulls cython/setuptools from PyPI, so it needs network access.

Image notes:
- `ENV PATH=/opt/openEMS/venv/bin:/opt/openEMS/bin:$PATH` and `LD_LIBRARY_PATH=/opt/openEMS/lib`. The rpath is set, but this is safer.
- Run as non-root and use `OMP`/`--numThreads` with the runner's core count.
- KiCad is not needed: `pcbgeo.py` parses `.kicad_pcb` (KiCad 10 format) directly.
- Generic: `pcbgeo.py` (read board), `raster.py` (raster traces onto the FDTD grid), `model.py` (build model and run), `post.py` (superposition/termination). Project-specific: the config module (`km271_usb.py`) and the analysis script (`analyze_usb.py`).

## Runtime and memory per run (KM271 USB pair, full board)

| Mesh | Cells | Timesteps to −40 dB | Time (4 threads) | RAM |
|---|---|---|---|---|
| 0.2 mm (used) | 2.09 million | 40,000–53,000 | 10–13 min, 140–160 MC/s | ~0.5 GB |
| 0.1 mm (only tested) | 6.5 million | ~80,000 (estimated) | ~1.5 h (estimated) | ~1.5 GB |

Each port needs one run. 4 ports × 5 FR4 variants = 20 runs ≈ 4 h serially. In GitHub Actions the 20 runs can run as a matrix job in parallel, one runner each (4 cores/16 GB in public repos). The analysis (`analyze_usb.py`) then runs in a final job over all `result.pkl` files, which are small, about 1 MB each. Only `result.pkl` and `geom.pkl` need to be uploaded as artifacts; the field dumps (`nf2ff_*.h5`) are not needed after `CalcNF2FF`.
