from __future__ import annotations

from collections.abc import Sequence
from math import isfinite, nextafter
from typing import overload

from ._dependencies import Colormap, ListedColormap


def _rescaled_positions(size: int, center: float, center_bin: int | None = None) -> list[float]:
    if size == 0:
        raise ValueError("Cannot rescale an empty colormap")
    if size == 1:
        return [0.5]

    positions = []
    if center_bin is None:
        center_bin = int(center * size)
    for index in range(size):
        point = index / (size - 1)
        # Both linear mappers select a lookup-table bin at the center.
        if 0 < index < size - 1 and index == center_bin:
            point = center
        if point < center:
            position = 0.5 * point / center
        elif point > center:
            position = 0.5 + 0.5 * (point - center) / (1 - center)
        else:
            position = 0.5
        positions.append(position)
    return positions


@overload
def rescale_cmap(
    cmap: Sequence[str], vmin: float, vcenter: float, vmax: float
) -> list[str]: ...


@overload
def rescale_cmap(
    cmap: Colormap, vmin: float, vcenter: float, vmax: float
) -> Colormap: ...


def rescale_cmap(
    cmap: Sequence[str] | Colormap, vmin: float, vcenter: float, vmax: float
) -> list[str] | Colormap:
    """Resample a palette or colormap so that a linear mapper centers it on a data value.

    Use a Bokeh color sequence or a Matplotlib colormap as ``cmap``.
    The resulting palette or colormap has the same number of colors.
    The lookup table limits how precisely the resulting map can place the center.
    When the center and a limit share an entry, the endpoint color takes priority.

    Set the mapper limits to ``vmin`` and ``vmax``. If the center is outside these
    limits, extend the nearer limit to ``vcenter`` and use that extended range
    when configuring the mapper. Values outside the mapping use the endpoint colors.
    """
    if not isinstance(cmap, Colormap):
        if not isinstance(cmap, Sequence) or isinstance(cmap, (str, bytes)):
            raise TypeError("Expected a Bokeh palette or a Matplotlib colormap")
        # Bokeh serializes mapper limits as JavaScript numbers.
        vmin, vcenter, vmax = map(float, (vmin, vcenter, vmax))

    if not all(isfinite(value) for value in (vmin, vcenter, vmax)) or vmin >= vmax:
        raise ValueError("The limits must be finite and increasing, and the center finite")

    low, high = min(vmin, vcenter), max(vmax, vcenter)
    width = high - low
    if not isfinite(width):
        raise ValueError("The expanded range must be finite")
    center = (vcenter - low) / width
    if low < vcenter < high and center in (0.0, 1.0):
        center = nextafter(center, 0.5)

    if isinstance(cmap, Colormap):
        positions = _rescaled_positions(cmap.N, center)
        rescaled = ListedColormap([cmap(value) for value in positions], name=f"{cmap.name}_rescaled")
        red, green, blue, alpha = map(float, cmap.get_bad())
        return rescaled.with_extremes(bad=(red, green, blue, alpha))

    size = len(cmap)
    center_bin = None
    if size:
        # Match the arithmetic used by Bokeh's linear color mapper.
        index = (vcenter - low) * (1.0 / width) / (1.0 / size)
        if isfinite(index):
            center_bin = int(index)
    positions = _rescaled_positions(size, center, center_bin)
    return [cmap[min(int(value * size), size - 1)] for value in positions]
