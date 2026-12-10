# 用法

## 安装

交给 AI 助手完成（豆包、WorkBuddy 这类都行），把仓库地址给它即可。它需要装 PyMuPDF 与 numpy，其余按提示走。

手动安装：

    pip install -r requirements.txt

## 三个命令

    python formfill.py detect  表.pdf
    python formfill.py fill    表.pdf --data 数据.json --out 结果.pdf
    python formfill.py enhance 表.pdf --out 清晰版.pdf

`detect` 只识别，不改文件，输出每个填写位的文字、坐标与尺寸，用来核对该表能不能自动定位。
`fill` 按 JSON 填，输出新文件，原表不动。
`enhance` 处理发灰的扫描件，默认彩色保留（红章仍是红色），加 `--gray` 输出灰度版。

## 数据文件

`示例数据.json` 是完整例子。三个键都可省：

- `values`：字段名到值的映射，字段名取表上的标签文字，空格会被忽略
- `ticks`：要打勾的选项文字，勾画在方框内部
- `signs`：签字处的标签文字，落手写体

同一个字段在表上出现多次时，值可以写成数组，按出现顺序依次使用：

    {"values": {"姓名": ["王小明", "王建国", "王丽"]}}

## 增强

    python formfill.py enhance 原表.pdf --out 原表_清晰版.pdf            # 彩色保留
    python formfill.py enhance 原表.pdf --out 原表_清晰版.pdf --gray     # 灰度，体积更小

`--dpi 300` 是重采样精度，`--gamma 1.5` 控制笔画深浅，1.3 到 1.8 之间调。

## 示例

    python formfill.py demo

按 `tools/make_templates.py` 里的定义生成五份空白表，再跑 `tools/fill_templates.py` 填一遍，输出在 `filled/`。表格字段想改，直接改模板脚本里的行定义。

## 字体

打印体默认取系统的宋体族（`FORMFILL_PRINT_FONT` 可指定路径），手写体用马善政毛笔楷（OFL 授权）。字体二进制不入库，第一次用之前跑一次：

    python tools/get_font.py

下到 `fonts/MaShanZheng-Regular.ttf`，之后离线可用。