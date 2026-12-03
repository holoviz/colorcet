import pytest

import colorcet as cc


def test_rescale_bokeh_palette():
    palette = cc.coolwarm
    rescaled = cc.rescale_cmap(palette, vmin=-20, vcenter=0, vmax=50)
    zero_bin = int(20 / 70 * len(palette))

    assert len(rescaled) == len(palette)
    assert rescaled[0] == palette[0]
    assert rescaled[zero_bin] == palette[len(palette) // 2]
    assert rescaled[-1] == palette[-1]
    assert palette[zero_bin] != rescaled[zero_bin]


@pytest.mark.parametrize(
    "palette, vmax, center_bin",
    [
        (["#163050", "#446699", "#f0eee5", "#962d37"], 49, 1),
        (cc.coolwarm, 147, 63),
    ],
)
def test_bokeh_uses_the_actual_bin_at_rounding_boundaries(palette, vmax, center_bin):
    result = cc.rescale_cmap(palette, vmin=-49, vcenter=0, vmax=vmax)
    assert result[center_bin] == palette[len(palette) // 2]
    assert (result[0], result[-1]) == (palette[0], palette[-1])


@pytest.mark.parametrize("limits, center_bin", [((-49, 0, 49), 1), ((-3e38, 0, 3e38), 2)])
def test_bokeh_float32_limits_are_mapped_in_double_precision(limits, center_bin):
    np = pytest.importorskip("numpy")
    palette = ["#163050", "#446699", "#f0eee5", "#962d37"]
    result = cc.rescale_cmap(palette, *np.asarray(limits, dtype=np.float32))
    assert result[center_bin] == palette[len(palette) // 2]
    assert (result[0], result[-1]) == (palette[0], palette[-1])


@pytest.mark.parametrize(
    "vcenter, first, last",
    [(-30, 128, 255), (-20, 128, 255), (50, 0, 128), (60, 0, 128)],
)
def test_center_at_or_outside_the_limits(vcenter, first, last):
    result = cc.rescale_cmap(cc.coolwarm, vmin=-20, vcenter=vcenter, vmax=50)
    assert (result[0], result[-1]) == (cc.coolwarm[first], cc.coolwarm[last])


def test_rescale_matplotlib_colormap():
    colors = pytest.importorskip("matplotlib.colors")
    cmap = cc.cm.coolwarm.with_extremes(bad="grey", under="black", over="white")
    rescaled = cc.rescale_cmap(cmap, vmin=-20, vcenter=0, vmax=50)
    norm = colors.Normalize(vmin=-20, vmax=50)

    assert isinstance(rescaled, colors.Colormap)
    assert rescaled.N == cmap.N
    assert rescaled(norm(0)) == cmap(0.5)
    assert rescaled(norm(-30)) == cmap(0.0)
    assert rescaled(norm(60)) == cmap(1.0)
    assert rescaled(float("nan")) == tuple(cmap.get_bad())


def test_single_color_palette():
    assert cc.rescale_cmap(["red"], vmin=-20, vcenter=0, vmax=50) == ["red"]


@pytest.mark.parametrize("limits", [(-1e16, 8.0, 9.0), (0.0, 5e-324, 1e16)])
def test_interior_center_preserves_endpoints_when_normalization_rounds(limits):
    result = cc.rescale_cmap(cc.coolwarm, *limits)
    assert (result[0], result[-1]) == (cc.coolwarm[0], cc.coolwarm[-1])


def test_rescale_invalid_inputs():
    with pytest.raises(ValueError, match="increasing"):
        cc.rescale_cmap(cc.coolwarm, vmin=1, vcenter=0, vmax=1)
    with pytest.raises(ValueError, match="finite"):
        cc.rescale_cmap(cc.coolwarm, vmin=-20, vcenter=float("nan"), vmax=50)
    with pytest.raises(ValueError, match="empty"):
        cc.rescale_cmap([], vmin=-20, vcenter=0, vmax=50)
    with pytest.raises(TypeError, match="palette"):
        cc.rescale_cmap("coolwarm", vmin=-20, vcenter=0, vmax=50)
