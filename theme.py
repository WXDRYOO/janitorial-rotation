"""theme.py - colors for the app. One calm green and soft neutrals."""


class _Theme:
    pass


T = _Theme()

_LIGHT = dict(
    bg=(0.965, 0.969, 0.965, 1), surface=(1, 1, 1, 1), surface2=(0.935, 0.945, 0.938, 1),
    ink=(0.075, 0.12, 0.10, 1), mute=(0.40, 0.44, 0.42, 1), faint=(0.66, 0.69, 0.67, 1),
    line=(0.90, 0.91, 0.905, 1),
    accent=(0.12, 0.42, 0.31, 1), accent_text=(0.12, 0.42, 0.31, 1),
    accent_soft=(0.89, 0.945, 0.915, 1), on_accent=(1, 1, 1, 1),
    amber_soft=(0.985, 0.945, 0.86, 1), amber_ink=(0.52, 0.38, 0.08, 1),
    slate_soft=(0.91, 0.925, 0.955, 1), slate_ink=(0.28, 0.33, 0.42, 1),
    danger_soft=(0.985, 0.915, 0.90, 1), danger_ink=(0.70, 0.25, 0.18, 1),
    shadow=(0, 0, 0, 0.05), overlay=(0, 0, 0, 0.40),
    toast_bg=(0.075, 0.12, 0.10, 1), toast_fg=(1, 1, 1, 1),
    avatars=[((0.89, 0.945, 0.915, 1), (0.12, 0.42, 0.31, 1)),
             ((0.985, 0.945, 0.86, 1), (0.52, 0.38, 0.08, 1)),
             ((0.91, 0.925, 0.955, 1), (0.28, 0.33, 0.42, 1)),
             ((0.97, 0.91, 0.925, 1), (0.60, 0.25, 0.36, 1)),
             ((0.93, 0.915, 0.965, 1), (0.36, 0.29, 0.58, 1))],
)

for _k, _v in _LIGHT.items():
    setattr(T, _k, _v)


def alpha(color, a):
    return (color[0], color[1], color[2], a)