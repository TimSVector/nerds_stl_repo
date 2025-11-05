# nerds_stl_repo
STL Model Support Generator for Nerd Gummy Cluster


## Known Issues

- Needing trimesh, Ubuntu 24 seems to be required
- Supports aren't connected to the raft
- Gummy center isn't filled causing print failures

## API

vcp -m nerds_support_builder.main --help
usage: nerds_support_builder [-h] [--out OUT] [--support {light,medium,dense,heavy}] [--raft {simple,thin,medium,thick}] [--tilt {none,low,medium,high}] [--verbose] input_stl

Generate angled raft + tree-style supports for resin prints (fuzzy options).

positional arguments:
  input_stl             Input ASCII STL (your cluster model).

optional arguments:
  -h, --help            show this help message and exit
  --out OUT             Output STL filename (default: <input>_supported.stl)
  --support {light,medium,dense,heavy}
                        Support density (default: medium)
  --raft {simple,thin,medium,thick}
                        Raft style and thickness (default: medium)
  --tilt {none,low,medium,high}
                        Tilt level along the long axis (default: medium)
  --verbose             Verbose output (debug + pretty JSON)
