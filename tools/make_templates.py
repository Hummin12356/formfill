# -*- coding: utf-8 -*-
"""生成五份自绘空白表（无第三方版权），用于演示。"""
import os
import pymupdf

FONT = "/usr/share/fonts/truetype/arphic/uming.ttc"
W, H = 595, 842
M = 56


def text(page, rect, s, size=10.5, align="center", color=(0.1, 0.1, 0.1)):
    f = pymupdf.Font(fontfile=FONT)
    fs = size
    while fs > 6 and f.text_length(s, fontsize=fs) > rect.width - 8:
        fs -= 0.2
    tw = f.text_length(s, fontsize=fs)
    if align == "center":
        x = rect.x0 + (rect.width - tw) / 2
    elif align == "left":
        x = rect.x0 + 6
    else:
        x = rect.x1 - 6 - tw
    y = rect.y0 + rect.height / 2 + fs * 0.35
    page.insert_text(pymupdf.Point(x, y), s, fontsize=fs, fontfile=FONT,
                     fontname="F", color=color)


def build(name, title, subtitle, bands, row_h=None, head_h=96):
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    page.insert_font(fontname="F", fontfile=FONT)
    text(page, pymupdf.Rect(M, 46, W - M, 74), title, 19)
    if subtitle:
        text(page, pymupdf.Rect(M, 76, W - M, 96), subtitle, 9, color=(0.35, 0.35, 0.35))
    y = head_h + 10
    total_w = W - 2 * M
    if row_h is None:
        tall = sum(1 for b in bands if len(b[0]) > 2)
        base = (H - 110 - head_h - 10 - tall * 34) / (len(bands) - tall or 1)
        row_h = min(72, base)
    for band in bands:
        weights = [c[0] for c in band]
        s = sum(weights)
        xs, acc = [M], 0.0
        for w in weights:
            acc += w
            xs.append(M + total_w * acc / s)
        h = band[0][2] if len(band[0]) > 2 else row_h
        page.draw_line((M, y), (W - M, y), color=(0, 0, 0), width=0.8)
        for i, cell in enumerate(band):
            r = pymupdf.Rect(xs[i], y, xs[i + 1], y + h)
            if i:
                page.draw_line((xs[i], y), (xs[i], y + h), color=(0, 0, 0), width=0.8)
            if cell[1]:
                text(page, r, cell[1], 10.5, "center")
        y += h
        page.draw_line((M, y), (W - M, y), color=(0, 0, 0), width=0.8)
    page.draw_line((M, head_h + 10), (M, y), color=(0, 0, 0), width=0.8)
    page.draw_line((W - M, head_h + 10), (W - M, y), color=(0, 0, 0), width=0.8)
    text(page, pymupdf.Rect(M, y + 18, W - M, y + 40),
         "本表信息仅用于本次业务办理，请如实填写。", 9, color=(0.4, 0.4, 0.4))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, name + ".pdf")
    try:
        doc.subset_fonts()
    except Exception:
        pass
    doc.save(dst, garbage=4, deflate=True)
    return dst


FORMS = {}

FORMS["student"] = ("学生基本信息采集表", "编号：__________", [
    [(1.6, "姓　　名"), (2.2, ""), (1.4, "性　　别"), (2.2, "")],
    [(1.6, "出生日期"), (2.2, ""), (1.4, "民　　族"), (2.2, "")],
    [(1.6, "身份证件号"), (5.8, "")],
    [(1.6, "就读学校"), (2.2, ""), (1.4, "年级班级"), (2.2, "")],
    [(1.6, "户籍地址"), (5.8, "")],
    [(1.6, "现居住地址"), (5.8, "")],
    [(1.6, "联系电话"), (2.2, ""), (1.4, "监护人"), (2.2, "")],
    [(1.6, "家长签字"), (2.2, ""), (1.4, "填表日期"), (2.2, "")],
])

FORMS["housing"] = ("住房申请表", "申请编号：__________", [
    [(1.4, "姓　　名"), (2.0, ""), (1.2, "性　　别"), (2.0, ""), (1.4, "身份证号"), (2.6, "")],
    [(1.4, "户籍地址"), (8.2, "")],
    [(1.4, "现居住地址"), (8.2, "")],
    [(1.4, "工作单位"), (3.4, ""), (1.4, "月均收入"), (2.2, "")],
    [(1.4, "联系电话"), (3.4, ""), (1.4, "家庭人口"), (2.2, "")],
    [(1.4, "申请事由"), (8.2, "", 64)],
    [(1.4, "申请人签名"), (3.4, ""), (1.4, "日　　期"), (2.2, "")],
])

FORMS["job"] = ("应聘登记表", "应聘岗位：__________", [
    [(1.4, "姓　　名"), (2.0, ""), (1.2, "性　　别"), (1.6, ""), (1.4, "出生年月"), (2.4, "")],
    [(1.4, "民　　族"), (2.0, ""), (1.2, "政治面貌"), (1.6, ""), (1.4, "婚姻状况"), (2.4, "")],
    [(1.4, "身份证号"), (8.2, "")],
    [(1.4, "手机号码"), (3.4, ""), (1.4, "电子邮箱"), (2.6, "")],
    [(1.4, "最高学历"), (3.4, ""), (1.4, "毕业院校"), (2.6, "")],
    [(1.4, "所学专业"), (3.4, ""), (1.4, "工作年限"), (2.2, "")],
    [(1.4, "现居住地址"), (8.2, "")],
    [(1.4, "本人签名"), (3.4, ""), (1.4, "日　　期"), (2.2, "")],
])

FORMS["onboard"] = ("员工入职登记表", "部门：__________", [
    [(1.4, "姓　　名"), (2.0, ""), (1.2, "性　　别"), (1.6, ""), (1.4, "出生日期"), (2.4, "")],
    [(1.4, "身份证号"), (8.2, "")],
    [(1.4, "户籍地址"), (8.2, "")],
    [(1.4, "现居住地址"), (8.2, "")],
    [(1.4, "联系电话"), (3.4, ""), (1.4, "紧急联系人"), (2.6, "")],
    [(1.4, "所属部门"), (3.4, ""), (1.4, "工作岗位"), (2.6, "")],
    [(1.4, "入职日期"), (3.4, ""), (1.4, "试用期限"), (2.2, "")],
    [(1.4, "本人签名"), (3.4, ""), (1.4, "日　　期"), (2.2, "")],
])

FORMS["signup"] = ("活动报名表", "活动名称：__________", [
    [(1.4, "姓　　名"), (2.0, ""), (1.2, "性　　别"), (1.6, ""), (1.4, "年　　龄"), (2.0, "")],
    [(1.4, "联系电话"), (3.4, ""), (1.4, "电子邮箱"), (3.0, "")],
    [(1.4, "单位或学校"), (8.2, "")],
    [(1.4, "报名项目"), (3.4, ""), (1.4, "参加人数"), (2.2, "")],
    [(1.4, "个人特长"), (8.2, "")],
    [(1.4, "备　　注"), (8.2, "", 64)],
    [(1.4, "本人签名"), (3.4, ""), (1.4, "日　　期"), (2.2, "")],
])

if __name__ == "__main__":
    for key, (t, sub, bands) in FORMS.items():
        print(build(key, t, sub, bands))
