# -*- coding: utf-8 -*-
"""把 tools/make_templates.py 生成的空白表填一遍（全部虚构数据）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import engine as S

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(BASE, "templates")
OUT = os.path.join(BASE, "filled")
os.makedirs(OUT, exist_ok=True)

NAME = "王小明"
ID = "610000200001011234"
TEL = "13800138000"
MAIL = "wangxiaoming@example.com"
HK = "河南省洛阳市涧西区中州西路 66 号"
LIVE = "广东省广州市天河区体育西路 12 号"
COMPANY = "郑州明远科技有限公司"

DATA = {
    "student": dict(values={
        "姓名": NAME, "性别": "男", "出生日期": "2000年1月1日", "民族": "汉族",
        "身份证件号": ID, "就读学校": "洛阳市第一高级中学", "年级班级": "高一（3）班",
        "户籍地址": HK, "现居住地址": LIVE, "联系电话": TEL, "监护人": "王建国",
        "填表日期": "2026年12月10日",
    }, signs=("家长签字",)),
    "housing": dict(values={
        "姓名": NAME, "性别": "男", "身份证号": ID,
        "户籍地址": HK, "现居住地址": LIVE, "工作单位": COMPANY,
        "月均收入": "4200 元", "联系电话": TEL, "家庭人口": "3 人",
        "申请事由": "在本地稳定就业，无自有住房，申请公租房一间",
        "日期": "2026年12月10日",
    }, signs=("申请人签名",)),
    "job": dict(values={
        "姓名": NAME, "性别": "男", "出生年月": "2000年1月", "民族": "汉族",
        "政治面貌": "共青团员", "婚姻状况": "未婚", "身份证号": ID,
        "手机号码": TEL, "电子邮箱": MAIL, "最高学历": "本科",
        "毕业院校": "郑州轻工业大学", "所学专业": "计算机科学与技术",
        "工作年限": "1 年", "现居住地址": LIVE, "日期": "2026年12月10日",
    }, signs=("本人签名",)),
    "onboard": dict(values={
        "姓名": NAME, "性别": "男", "出生日期": "2000年1月1日", "身份证号": ID,
        "户籍地址": HK, "现居住地址": LIVE, "联系电话": TEL,
        "紧急联系人": "王建国 13900139000", "所属部门": "研发中心",
        "工作岗位": "软件工程师", "入职日期": "2026年12月15日",
        "试用期限": "3 个月", "日期": "2026年12月10日",
    }, signs=("本人签名",)),
    "signup": dict(values={
        "姓名": NAME, "性别": "男", "年龄": "26", "联系电话": TEL, "电子邮箱": MAIL,
        "单位或学校": COMPANY, "报名项目": "城市长跑 10 公里", "参加人数": "1 人",
        "个人特长": "长跑、编程", "日期": "2026年12月10日",
    }, signs=("本人签名",)),
}

names = {
    "student": "学生基本信息采集表",
    "housing": "住房申请表",
    "job": "应聘登记表",
    "onboard": "员工入职登记表",
    "signup": "活动报名表",
}

for key, cfg in DATA.items():
    src = os.path.join(TPL, key + ".pdf")
    dst = os.path.join(OUT, key + "_已填.pdf")
    filled, out, _ = S.fill(src, cfg["values"], dst, signs=cfg["signs"])
    print(f"== {names[key]}: {len(filled)} 处 -> {os.path.basename(out)}")
