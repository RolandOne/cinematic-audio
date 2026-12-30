"""Advisory diagnostics. Quiet passages are often intentional."""

import numpy as np
from scipy.signal import welch


def inspect_audio(x, sr=48000):
    left, right = x.astype("d").T
    energy = np.linalg.norm(left) * np.linalg.norm(right)
    corr = float(left @ right / energy) if energy else None
    block = sr // 20
    rms = np.sqrt(
        np.mean(x[: len(x) // block * block].reshape(-1, block, 2) ** 2, axis=(1, 2))
    )
    levels = 20 * np.log10(np.maximum(rms, 1e-9))
    active = levels[levels > -60]
    span = float(np.ptp(np.percentile(active, [5, 95]))) if len(active) else 0
    edges = np.flatnonzero(np.diff(np.r_[False, levels <= -60, False])).reshape(-1, 2)
    gaps = [[i / 20, j / 20] for i, j in edges.tolist() if j - i >= 5]
    f, p = welch(x, sr, nperseg=min(8192, len(x)), axis=0)
    mass = p.sum(1)
    bands = np.bincount(np.searchsorted([160, 4000], f), weights=mass, minlength=3)
    shares = bands / max(mass.sum(), 1e-20)
    flags = []
    if corr is not None and corr < 0:
        flags.append("Check mono cancellation")
    if max(shares) > 0.93:
        flags.append("Energy concentrated in one band")
    if span < 3:
        flags.append("Low level variation")
    if gaps:
        flags.append("Review quiet regions")
    return dict(
        phase_correlation=corr,
        active_range_db=span,
        quiet_seconds=gaps,
        low_mid_high_fraction=shares.tolist(),
        review=flags,
    )
