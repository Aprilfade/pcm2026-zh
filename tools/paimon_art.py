#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Pillow 绘制一只派蒙风格的二次元小指导（同人原创画风，非商用）。

返回 RGBA 透明背景图片，供 Tkinter 启动器显示。
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

WHITE = (255, 255, 255, 255)
HAIR = (250, 251, 255, 255)
HAIR_SHADOW = (206, 216, 240, 255)
HAIR_LINE = (150, 168, 205, 255)
HAIR_TIP = (140, 196, 244, 255)
SKIN = (255, 238, 228, 255)
SKIN_SHADOW = (248, 216, 202, 255)
BLUSH = (255, 176, 176, 150)
EYE_WHITE = (255, 255, 255, 255)
EYE = (92, 176, 238, 255)
EYE_DEEP = (44, 108, 190, 255)
EYE_HL = (255, 255, 255, 255)
GOLD = (247, 207, 112, 255)
GOLD_DEEP = (223, 168, 66, 255)
OUTLINE = (120, 136, 170, 255)
DRESS = (252, 253, 255, 255)
DRESS_BLUE = (146, 192, 236, 255)
DRESS_BLUE_DEEP = (108, 158, 214, 255)
PINK = (246, 160, 176, 255)


def _sparkle(d: ImageDraw.ImageDraw, x: int, y: int, r: int, color) -> None:
    d.polygon(
        [(x, y - r), (x + r // 3, y - r // 3), (x + r, y), (x + r // 3, y + r // 3),
         (x, y + r), (x - r // 3, y + r // 3), (x - r, y), (x - r // 3, y - r // 3)],
        fill=color,
    )


def draw_paimon(size: int = 250) -> Image.Image:
    S = 4
    W = H = size * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W // 2
    unit = W / 250.0

    def u(v: float) -> int:
        return int(v * unit)

    # 背景柔光
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - u(118), u(18), cx + u(118), u(242)], fill=(160, 208, 248, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(u(14)))
    img.alpha_composite(glow)

    # 小翅膀/披风
    for sx in (-1, 1):
        d.polygon([(cx + sx * u(56), u(158)), (cx + sx * u(104), u(196)),
                   (cx + sx * u(58), u(204)), (cx + sx * u(38), u(176))],
                  fill=(198, 228, 252, 240), outline=HAIR_LINE, width=u(2))

    # 身体
    d.rounded_rectangle([cx - u(44), u(168), cx + u(44), u(236)], radius=u(24),
                        fill=DRESS, outline=OUTLINE, width=u(2))
    d.polygon([(cx - u(44), u(212)), (cx + u(44), u(212)), (cx + u(58), u(240)),
               (cx - u(58), u(240))], fill=DRESS_BLUE, outline=OUTLINE)
    d.ellipse([cx - u(19), u(160), cx + u(19), u(186)], fill=DRESS_BLUE_DEEP, outline=OUTLINE, width=u(1))
    d.line([(cx, u(186)), (cx, u(216))], fill=DRESS_BLUE_DEEP, width=u(2))
    # 手臂
    for sx in (-1, 1):
        d.rounded_rectangle([cx + sx * u(56) - u(9), u(172), cx + sx * u(56) + u(9), u(206)],
                            radius=u(9), fill=SKIN, outline=OUTLINE, width=u(1))

    # 头发（后层，带描边，便于在浅色背景上分辨）
    d.ellipse([cx - u(90), u(26), cx + u(90), u(190)], fill=HAIR_SHADOW,
              outline=HAIR_LINE, width=u(3))
    # 双马尾
    for sx in (-1, 1):
        d.ellipse([cx + sx * u(107) - u(20), u(112), cx + sx * u(107) + u(20), u(192)],
                  fill=HAIR, outline=HAIR_LINE, width=u(2))
        d.ellipse([cx + sx * u(107) - u(14), u(168), cx + sx * u(107) + u(14), u(206)],
                  fill=HAIR_TIP, outline=HAIR_LINE)
        # 发带
        d.ellipse([cx + sx * u(96) - u(9), u(126), cx + sx * u(96) + u(9), u(144)],
                  fill=PINK, outline=OUTLINE, width=u(1))

    # 脸
    d.ellipse([cx - u(60), u(56), cx + u(60), u(168)], fill=SKIN,
              outline=SKIN_SHADOW, width=u(2))

    # 刘海
    d.pieslice([cx - u(86), u(26), cx + u(86), u(150)], 180, 360, fill=HAIR,
               outline=HAIR_LINE, width=u(2))
    d.polygon([(cx - u(86), u(96)), (cx - u(56), u(60)), (cx - u(42), u(100)),
               (cx - u(20), u(58)), (cx + u(2), u(100)), (cx + u(24), u(60)),
               (cx + u(46), u(100)), (cx + u(86), u(88)), (cx + u(86), u(116)),
               (cx - u(86), u(116))], fill=HAIR, outline=HAIR_LINE, width=u(2))
    # 刘海发丝
    for fx in (-60, -30, 0, 30, 60):
        d.line([(cx + u(fx), u(70)), (cx + u(fx * 0.8), u(112))], fill=HAIR_SHADOW, width=u(2))
    # 蓝色发梢
    d.polygon([(cx - u(86), u(128)), (cx - u(62), u(152)), (cx - u(72), u(110))], fill=HAIR_TIP)
    d.polygon([(cx + u(86), u(128)), (cx + u(62), u(152)), (cx + u(72), u(110))], fill=HAIR_TIP)

    # 眼睛
    for sx in (-1, 1):
        ex = cx + sx * u(27)
        d.ellipse([ex - u(18), u(104), ex + u(18), u(146)], fill=EYE_WHITE,
                  outline=OUTLINE, width=u(2))
        d.ellipse([ex - u(14), u(107), ex + u(14), u(143)], fill=EYE)
        d.ellipse([ex - u(9), u(112), ex + u(9), u(140)], fill=EYE_DEEP)
        d.ellipse([ex - u(11), u(110), ex - u(1), u(122)], fill=EYE_HL)
        d.ellipse([ex + u(3), u(127), ex + u(9), u(134)], fill=EYE_HL)
        # 上睫毛
        d.arc([ex - u(19), u(100), ex + u(19), u(136)], 190, 350, fill=OUTLINE, width=u(4))

    # 腮红
    for sx in (-1, 1):
        bx = cx + sx * u(42)
        d.ellipse([bx - u(13), u(138), bx + u(13), u(150)], fill=BLUSH)

    # 嘴
    d.arc([cx - u(12), u(140), cx, u(154)], 350, 160, fill=OUTLINE, width=u(2))
    d.arc([cx, u(140), cx + u(12), u(154)], 20, 190, fill=OUTLINE, width=u(2))

    # 金色光环 + 小星冠
    d.ellipse([cx - u(30), u(2), cx + u(30), u(30)], outline=GOLD_DEEP, width=u(5))
    _sparkle(d, cx, u(15), u(10), GOLD)
    for sx in (-1, 1):
        d.polygon([(cx + sx * u(30), u(12)), (cx + sx * u(38), u(24)), (cx + sx * u(24), u(24))],
                  fill=GOLD, outline=GOLD_DEEP)

    # 星光
    for (px, py, r) in ((cx - u(102), u(48), 6), (cx + u(98), u(58), 5),
                        (cx - u(92), u(216), 5), (cx + u(100), u(208), 6),
                        (cx - u(116), u(150), 4)):
        _sparkle(d, px, py, u(r), GOLD)

    return img.resize((size, size), Image.LANCZOS)
