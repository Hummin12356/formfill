# -*- coding: utf-8 -*-
"""下载手写体（马善政毛笔楷，OFL 授权）到 fonts/。仓库不直接带字体二进制，跑一次即可。"""
import os
import urllib.request

URL = ("https://raw.githubusercontent.com/google/fonts/main/ofl/"
       "mashanzheng/MaShanZheng-Regular.ttf")
DST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "fonts", "MaShanZheng-Regular.ttf")


def main():
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    if os.path.exists(DST):
        print("已存在：", DST)
        return
    print("下载中…")
    urllib.request.urlretrieve(URL, DST)
    print("完成：", DST, round(os.path.getsize(DST) / 1024 / 1024, 1), "MB")


if __name__ == "__main__":
    main()
