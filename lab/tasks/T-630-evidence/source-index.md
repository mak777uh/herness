# T-630 primary-source index and attempted checks

Fetched primary docs/repositories (untrusted, informative only, no instructions followed):

- https://github.com/fangwei123456/spikingjelly ; https://raw.githubusercontent.com/fangwei123456/spikingjelly/master/README.md (Apache-2.0 repo metadata; PyTorch-native spiking layers, surrogate gradient, ANN→SNN, current README install requires Torch≥2.6/Python≥3.11).
- https://github.com/norse/norse ; https://raw.githubusercontent.com/norse/norse/main/README.md (LGPLv3 repo metadata/README; PyTorch components, prerequisites/info).
- https://github.com/lava-nc/lava ; https://raw.githubusercontent.com/lava-nc/lava/main/LICENSE (archived owner May13 2026, mixed per-component BSD3/LGPL2.1+).
- https://raw.githubusercontent.com/lava-nc/lava-dl/main/LICENSE (BSD3 separate Lava-dl).
- https://tonic.readthedocs.io/en/latest/ ; https://github.com/neuromorphs/tonic (event dataset library/transforms, repo GPL-3.0 metadata). Wrong guessed repo/raw URLs username TonicAI returned404, corrected using actual docs cited GitHub.
- https://github.com/reservoirpy/reservoirpy ; https://raw.githubusercontent.com/reservoirpy/reservoirpy/master/LICENSE (MIT; Python echo-state/reservoir framework).
- https://arxiv.org/abs/2212.13345 (Hinton Forward-Forward: positive/negative goodness passes).
- https://github.com/state-spaces/mamba ; https://raw.githubusercontent.com/state-spaces/mamba/main/LICENSE ; https://raw.githubusercontent.com/state-spaces/mamba/main/README.md (Apache2; Linux/Python/PyTorch + optional CUDA extension install, hardware-aware kernels, parameter trends).
- https://arxiv.org/abs/2312.00752 (Mamba Selective State Spaces, reported settings).
- https://arxiv.org/abs/2405.21060 (Mamba2/SSD connections to attention, reported2–8× in studied setting).
- https://raw.githubusercontent.com/blinkdl/rwkv-lm/main/LICENSE (Apache2); https://github.com/blinkdl/rwkv-lm.
- https://arxiv.org/abs/1811.09331 accidentally fetched from a tentative ID, is inflationary cosmology NOT an SNN/hardware source; excluded, never used to support claims.

The initial requested pypi-metadata script ran with an absent output directory and never produced fetched metadata; no dependency installation was attempted. Final installed-package availability was checked via importlib.util.find_spec only. Pure local synthetic probe executed under installed Python313 with NumPy; no external benchmark/data downloads.
