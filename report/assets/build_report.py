"""Dựng báo cáo BTL dạng .docx từ kết quả trong outputs/.
Chạy:  .venv\\Scripts\\python report\\assets\\build_report.py
"""
import json
import os
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]            # thư mục gốc repo
OUT = ROOT / "outputs"
FIG = OUT / "figures"
ASSET = ROOT / "report" / "assets"
BENCH = OUT / "benchmark"
DST = ROOT / "report" / "BAO_CAO_BTL.docx"

FONT = "Times New Roman"


# ----------------------------------------------------------------- tiện ích
def fmt(x, n=3):
    if isinstance(x, str):
        return x
    if pd.isna(x):
        return "–"
    return f"{x:.{n}f}".replace(".", ",")


def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def add_field(paragraph, instr, placeholder=""):
    """Chèn field Word (TOC, SEQ...). Word cập nhật khi mở/In hoặc qua COM."""
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    r._r.append(b)
    r = paragraph.add_run()
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = f" {instr} "
    r._r.append(t)
    r = paragraph.add_run()
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    r._r.append(s)
    paragraph.add_run(placeholder)
    r = paragraph.add_run()
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    r._r.append(e)


def set_font(style, size, bold=None, italic=None, color=None):
    style.font.name = FONT
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = RGBColor.from_string(color)


# ----------------------------------------------------------------- tài liệu
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.0)
sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)

st = doc.styles
set_font(st["Normal"], 13)
pf = st["Normal"].paragraph_format
pf.line_spacing = 1.3
pf.space_after = Pt(6)
for name, size, before, after in (("Heading 1", 16, 18, 10), ("Heading 2", 14, 12, 6), ("Heading 3", 13, 10, 4)):
    set_font(st[name], size, bold=True, color="000000")
    st[name].paragraph_format.space_before = Pt(before)
    st[name].paragraph_format.space_after = Pt(after)
    st[name].paragraph_format.keep_with_next = True
    st[name].paragraph_format.line_spacing = 1.15
st["Heading 1"].paragraph_format.page_break_before = True
set_font(st["Title"], 20, bold=True, color="000000")
set_font(st["Caption"], 12, bold=False, italic=True, color="000000")
st["Caption"].paragraph_format.space_after = Pt(10)
for lst in ("List Bullet", "List Number"):
    set_font(st[lst], 13)
    st[lst].paragraph_format.line_spacing = 1.3
    st[lst].paragraph_format.space_after = Pt(3)

# đánh số trang ở chân trang
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_field(fp, "PAGE", "1")

fig_no = [0]
tab_no = [0]


def H1(t): doc.add_heading(t, level=1)
def H2(t): doc.add_heading(t, level=2)
def H3(t): doc.add_heading(t, level=3)


def P(t, align="justify", italic=False, size=None, bold=False, space_after=None):
    p = doc.add_paragraph()
    r = p.add_run(t)
    r.italic = italic
    r.bold = bold
    if size:
        r.font.size = Pt(size)
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def N(i, t):
    p = doc.add_paragraph()
    p.add_run(f"{i}.	{t}")
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
    p.paragraph_format.space_after = Pt(3)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def B(t, style="List Bullet"):
    p = doc.add_paragraph(style=style)
    p.add_run(t)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def caption(kind, text):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"{kind} ")
    cnt = fig_no if kind == "Hình" else tab_no
    cnt[0] += 1
    add_field(p, f"SEQ {kind} \\* ARABIC", str(cnt[0]))
    p.add_run(f". {text}")
    return cnt[0]


def FIGURE(path, text, width_cm=15.5):
    path = Path(path)
    if not path.exists():
        P(f"[Thiếu hình: {path.name}]", italic=True)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    return caption("Hình", text)


def TABLE(header, rows, text, widths=None, font=11, bold_rows=()):
    n = caption("Bảng", text)
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(font)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_bg(c, "D9E2F3")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            r = para.add_run(str(v)); r.font.size = Pt(font)
            r.bold = ri in bold_rows
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for c in row.cells:
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].paragraph_format.line_spacing = 1.1
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return n


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------- dữ liệu
cmp_df = pd.read_csv(OUT / "comparison_test.csv")
pc50 = pd.read_csv(OUT / "per_class_map50_test.csv", index_col=0)
split = pd.read_csv(OUT / "split_report.csv")
size_df = pd.read_csv(OUT / "object_size_distribution.csv", index_col=0)
rb_size = pd.read_csv(OUT / "recall_by_size.csv")
rb_light = pd.read_csv(OUT / "recall_by_brightness.csv")
rb_cls = pd.read_csv(OUT / "recall_by_class.csv")
conf_df = pd.read_csv(OUT / "class_confusions.csv")
best = json.load(open(OUT / "best_model.json", encoding="utf-8"))
NAMES = list(pc50.index)

META = {  # số epoch thực tế, epoch tốt nhất, thời gian train (phút): đọc từ results.csv
}
for e in cmp_df["Cấu hình"]:
    d = pd.read_csv(OUT / "runs" / e / "results.csv"); d.columns = d.columns.str.strip()
    fit = 0.1 * d["metrics/mAP50(B)"] + 0.9 * d["metrics/mAP50-95(B)"]
    META[e] = (len(d), int(d.epoch[fit.idxmax()]), d.time.iloc[-1] / 60)

E = cmp_df.set_index("Cấu hình")
e3 = E.loc["E3_yolo26s_960"]

# thí nghiệm làm giàu dữ liệu (scripts/enrich_dataset.py, scripts/run_enriched.py)
ES = pd.read_csv(OUT / "enriched_summary.csv", encoding="utf-8-sig").set_index(["Cấu hình", "Dữ liệu"])
EPC = pd.read_csv(OUT / "enriched_per_class_map50.csv", encoding="utf-8-sig").set_index(["Cấu hình", "Dữ liệu"])
EAC = pd.read_csv(OUT / "enriched_aircon.csv", encoding="utf-8-sig").set_index(["Cấu hình", "Dữ liệu"])
ENR = {v: pd.read_csv(OUT / f"enrich_summary_{v}.csv", encoding="utf-8-sig", index_col=0) for v in ("aug", "swap", "full")}
D0, D1, D2, D3 = "D0 gốc", "D1 nhân bản biến đổi", "D2 hoán đổi điều hòa", "D3 kết hợp"
E3K = "E3_yolo26s_960"
e3d0, e3d3 = ES.loc[(E3K, D0)], ES.loc[(E3K, D3)]


def emsd(cfg, var, col):
    r = ES.loc[(cfg, var)]
    return f"{fmt(r[col + ' mean'])} ± {fmt(r[col + ' std'])}"

# ======================================================================
# TRANG BÌA
# ======================================================================
for t, sz, b in (("TRƯỜNG ĐẠI HỌC GIAO THÔNG VẬN TẢI", 14, True), ("[TÊN KHOA / VIỆN]", 13, True)):
    P(t, align="center", size=sz, bold=b, space_after=2)
P("", space_after=60)
P("BÁO CÁO BÀI TẬP LỚN", align="center", size=22, bold=True, space_after=6)
P("Học phần: Thị giác máy tính", align="center", size=14, space_after=40)
P("ĐỀ TÀI", align="center", size=14, bold=True, space_after=4)
P("PHÁT HIỆN TRẠNG THÁI BẬT/TẮT CỦA THIẾT BỊ ĐIỆN TRONG PHÒNG HỌC BẰNG YOLO",
  align="center", size=17, bold=True, space_after=60)
P("Giảng viên hướng dẫn: [ĐIỀN]", align="left", size=13, space_after=4)
P("Nhóm sinh viên thực hiện:", align="left", size=13, space_after=4)
t = doc.add_table(rows=4, cols=3); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, h in enumerate(("STT", "Họ và tên", "MSSV")):
    t.rows[0].cells[i].text = h
    t.rows[0].cells[i].paragraphs[0].runs[0].bold = True
for r in range(1, 4):
    t.rows[r].cells[0].text = str(r)
    t.rows[r].cells[1].text = "[ĐIỀN]"
    t.rows[r].cells[2].text = "[ĐIỀN]"
for row in t.rows:
    for i, w in enumerate((1.5, 8, 4)):
        row.cells[i].width = Cm(w)
P("", space_after=50)
P("Hà Nội, tháng 11 năm 2026", align="center", italic=True)

# ======================================================================
# TÓM TẮT
# ======================================================================
H1("Tóm tắt")
P("Thiết bị điện trong phòng học thường bị bỏ quên khi không còn ai sử dụng. Nhóm xây dựng một hệ thống "
  "nhận ảnh chụp phòng học và phát hiện bốn loại thiết bị (điều hòa, quạt trần, đèn, bảng chiếu) cùng trạng thái "
  "bật hoặc tắt của từng thiết bị. Bộ dữ liệu do nhóm tự chụp và gán nhãn, gồm 139 ảnh từ 18 phòng học ở 5 tòa nhà "
  "và một bộ ảnh chụp liên tiếp, với 1.565 đối tượng thuộc 8 lớp. Dữ liệu được chia theo phòng để ảnh của cùng một "
  "phòng không xuất hiện ở cả tập huấn luyện lẫn tập kiểm tra. Khi chia ngẫu nhiên, mAP@0.5 trên tập kiểm tra cao "
  "hơn 0,158 so với chia theo phòng, nên con số đó không phản ánh đúng khả năng của mô hình. Nhóm so sánh 5 cấu hình "
  "YOLO (YOLO26n, YOLO26s, YOLO11n; kích thước đầu vào 640 và 960; có và không có tăng cường dữ liệu) và benchmark "
  "thêm 11 mô hình thuộc các thế hệ YOLOv5 đến YOLO26 và RT-DETR. "
  "Trong 5 cấu hình, mỗi cấu hình train 3 lần, tốt nhất là YOLO26s với ảnh đầu vào 960, đạt mAP@0.5 = 0,785 ± 0,040 và "
  "mAP@0.5:0.95 = 0,648 ± 0,035 trên 3 phòng chưa xuất hiện khi huấn luyện; lần train tốt nhất, dùng cho ứng dụng, "
  f"đạt mAP@0.5 = {fmt(e3['mAP@0.5'])}. Mô hình này chạy khoảng 15 ảnh/giây trên GPU RTX 5060 Laptop. Trong benchmark, "
  "RT-DETR-l đạt cao nhất (mAP@0.5 = 0,884) nhưng chậm hơn YOLO26s khoảng 3 lần. Lỗi chủ yếu là nhận nhầm quạt và điều hòa đang bật thành đang tắt. "
  "Phân tích sâu hơn cho thấy với điều hòa, mô hình đã học một lối tắt: gần như mọi máy Casper treo tường trong tập "
  "huấn luyện đều đang tắt, nên mô hình coi \"máy Casper\" là \"tắt\". Nhóm làm giàu tập huấn luyện bằng hai cách, "
  "nhân bản có biến đổi các ảnh có thiết bị đang bật và hoán đổi điều hòa bật/tắt giữa các ảnh, rồi huấn luyện lại "
  "cả 5 cấu hình với 3 seed. Với YOLO26s, mAP@0.5 tăng từ "
  f"{fmt(e3d0['mAP@0.5 mean'])} lên {fmt(e3d3['mAP@0.5 mean'])} ± {fmt(e3d3['mAP@0.5 std'])} và recall của điều hòa "
  f"đang bật tăng từ {fmt(e3d0['recall_on mean'], 2)} lên {fmt(e3d3['recall_on mean'], 2)}. Mô hình này được dùng trong "
  "hệ thống cảnh báo: sinh viên chụp ảnh hoặc quay video phòng học bằng ứng dụng Android, server nhận diện thiết bị, "
  "tra lịch học của phòng và gửi cảnh báo qua Telegram nếu phòng không có ca học mà vẫn còn thiết bị bật. Nhóm cũng "
  "giữ ứng dụng demo bằng Gradio nhận ảnh, video hoặc webcam.")

# ======================================================================
# MỤC LỤC
# ======================================================================
H = doc.add_paragraph(); r = H.add_run("MỤC LỤC"); r.bold = True; r.font.size = Pt(16); H.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.paragraph_format.page_break_before = True
add_field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "[Nhấn chuột phải → Update Field để cập nhật mục lục]")
H = doc.add_paragraph(); r = H.add_run("DANH MỤC HÌNH"); r.bold = True; r.font.size = Pt(16); H.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.paragraph_format.page_break_before = True
add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Hình"', "[Cập nhật danh mục hình]")
H = doc.add_paragraph(); r = H.add_run("DANH MỤC BẢNG"); r.bold = True; r.font.size = Pt(16); H.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.paragraph_format.page_break_before = True
add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Bảng"', "[Cập nhật danh mục bảng]")

# ======================================================================
# 1. GIỚI THIỆU
# ======================================================================
H1("1. Giới thiệu bài toán")
H2("1.1. Lý do chọn đề tài và bối cảnh ứng dụng")
P("Ở các tòa giảng đường, điều hòa, quạt, đèn và máy chiếu thường vẫn chạy sau khi lớp học kết thúc. Một chiếc "
  "điều hòa 1 kW bị quên bật 10 giờ sẽ tiêu thụ khoảng 10 kWh. Muốn biết phòng nào còn thiết bị bật, bộ phận quản lý "
  "tòa nhà hiện phải đi kiểm tra từng phòng. Nhiều phòng học đã có camera, nên nếu máy tính tự đọc được trạng thái "
  "thiết bị từ ảnh camera thì có thể cảnh báo ngay khi phòng trống mà thiết bị còn bật, và thống kê được điện năng "
  "theo thời gian.")
H2("1.2. Mục tiêu")
N(1, "Phát hiện 4 loại thiết bị (điều hòa, quạt trần, đèn, bảng chiếu) và trạng thái bật/tắt của chúng, đạt "
  "mAP@0.5 từ 0,8 trở lên trên tập kiểm tra.")
N(2, "Đánh giá trên các phòng mà mô hình chưa thấy khi huấn luyện, để kết quả phản ánh đúng tình huống dùng thật "
  "ở một phòng mới.")
N(3, "Xây dựng ứng dụng demo nhận ảnh, video hoặc webcam, thống kê thiết bị đang bật và cảnh báo lãng phí điện.")
N(4, "Xây dựng hệ thống cảnh báo dùng được thực tế: ứng dụng Android để sinh viên chụp hoặc quay thiết bị, server "
  "đối chiếu kết quả với lịch học của phòng và gửi cảnh báo qua Telegram cho người quản lý khi phòng không có ca "
  "học mà thiết bị vẫn bật.")
H2("1.3. Phạm vi")
P("Đề tài xét ảnh tĩnh và video chụp trong phòng học ở các tòa A2, A3, A4, A5 và A7, ban ngày hoặc khi có đèn. "
  "Bốn loại thiết bị được xét là điều hòa (treo tường và âm trần), quạt trần, đèn huỳnh quang và bảng chiếu "
  "(bảng tương tác hoặc màn chiếu). Đề tài không xét ổ cắm, máy tính, loa và ảnh chụp ban đêm khi tắt hết đèn. "
  "Nhóm không có lịch học thật của trường, nên hệ thống cảnh báo dùng một cơ sở dữ liệu lịch học giả lập cho các "
  "tòa A2 đến A9 và một tòa hành chính 15 tầng (mục 6.2).")
H2("1.4. Đầu vào và đầu ra")
B("Đầu vào: một ảnh RGB chụp phòng học. Ảnh gốc trong bộ dữ liệu có kích thước 4032×2268 điểm ảnh. Với video "
  "hoặc webcam, mỗi khung hình được xử lý như một ảnh.")
B("Đầu ra: danh sách các khung giới hạn (bounding box). Mỗi khung gồm tọa độ (x1, y1, x2, y2), một nhãn thuộc 8 lớp "
  "{aircon, board, fan, light} × {on, off} và độ tin cậy trong khoảng [0, 1]. Ứng dụng tổng hợp thêm số thiết bị "
  "bật và tắt theo từng loại, công suất ước tính và cảnh báo.")

# ======================================================================
# 2. CƠ SỞ LÝ THUYẾT
# ======================================================================
H1("2. Cơ sở lý thuyết và phương pháp liên quan")
H2("2.1. Mạng nơ-ron tích chập")
P("Mạng nơ-ron tích chập (CNN) [1] trích xuất đặc trưng ảnh bằng các lớp tích chập: mỗi bộ lọc nhỏ trượt trên ảnh "
  "và cho ra một bản đồ đặc trưng. Các lớp đầu học cạnh và góc, các lớp sâu hơn học các bộ phận rồi cả vật thể. "
  "Pooling hoặc tích chập bước 2 làm giảm kích thước không gian, nhờ đó các lớp sau nhìn được vùng rộng hơn của ảnh. "
  "Mọi mô hình phát hiện đối tượng dùng trong đề tài đều có phần xương sống (backbone) là một CNN.")
H2("2.2. Bài toán phát hiện đối tượng")
P("Phát hiện đối tượng phải trả lời hai câu hỏi cho mỗi vật thể: nó ở đâu (khung giới hạn) và là gì (nhãn lớp). "
  "Các bộ phát hiện hai giai đoạn như Faster R-CNN [2] trước hết sinh các vùng đề xuất, sau đó phân loại và tinh "
  "chỉnh từng vùng. Cách này chính xác nhưng chậm. Các bộ phát hiện một giai đoạn như SSD [3] và YOLO [4] dự đoán "
  "trực tiếp khung và lớp trên lưới đặc trưng trong một lần chạy mạng, nên nhanh hơn nhiều và phù hợp với video. "
  "Các mô hình đời đầu dùng anchor (các khung mẫu có kích thước định sẵn); YOLOv8 trở về sau là anchor-free, dự "
  "đoán trực tiếp khoảng cách từ tâm ô lưới tới bốn cạnh của khung.")
H2("2.3. Họ mô hình YOLO")
P("YOLO (You Only Look Once) do Redmon và cộng sự đề xuất năm 2016 [4]. Các phiên bản hiện nay có chung ba phần. "
  "Backbone trích xuất đặc trưng ở nhiều tỉ lệ. Neck dạng FPN/PAN [5], [6] trộn đặc trưng giữa các tỉ lệ để phát "
  "hiện cả vật thể lớn lẫn nhỏ. Head dự đoán khung và lớp. Bộ thư viện Ultralytics [7] hiện hỗ trợ YOLOv5, v8, v9 [8], "
  "v10 [9], YOLO11, YOLO12 và YOLO26 với cùng một giao diện huấn luyện, nên có thể so sánh các thế hệ trên cùng "
  "dữ liệu và cùng siêu tham số. Mô hình RT-DETR [10] dựa trên Transformer cũng có trong thư viện và được nhóm dùng "
  "làm đối chứng.")
H2("2.4. YOLO26")
P("YOLO26 [11] là mô hình chính của đề tài. Theo tài liệu của Ultralytics, YOLO26 suy luận end-to-end, không cần "
  "bước hậu xử lý NMS (non-maximum suppression) để loại các khung trùng nhau. Ý tưởng này đã có từ YOLOv10 [9]. "
  "YOLO26 cũng bỏ Distribution Focal Loss (DFL) ở đầu hồi quy khung. Trong log huấn luyện của nhóm, YOLO26 chỉ có ba "
  "thành phần loss là box_loss, cls_loss và l1_loss, trong khi YOLO11 có box_loss, cls_loss và dfl_loss. Việc bỏ NMS "
  "giúp thời gian hậu xử lý gần như bằng 0 và dễ xuất sang ONNX hoặc TensorRT để chạy trên thiết bị nhúng.")
H2("2.5. Chỉ số đánh giá")
B("IoU (Intersection over Union) giữa khung dự đoán A và khung thật B bằng diện tích phần giao chia cho diện tích "
  "phần hợp: IoU = |A ∩ B| / |A ∪ B|.")
B("Một dự đoán là đúng (TP) nếu đúng lớp và có IoU ≥ ngưỡng với một khung thật chưa được ghép. Dự đoán không ghép "
  "được là FP, khung thật không được ghép là FN. Precision = TP / (TP + FP), Recall = TP / (TP + FN).")
B("AP của một lớp là diện tích dưới đường Precision–Recall khi thay đổi ngưỡng độ tin cậy. Ultralytics tính AP bằng "
  "nội suy 101 điểm theo cách của COCO [12]. mAP là trung bình AP của 8 lớp.")
B("mAP@0.5 dùng ngưỡng IoU 0,5 như PASCAL VOC [13]. mAP@0.5:0.95 là trung bình mAP ở 10 ngưỡng IoU từ 0,5 đến 0,95, "
  "bước 0,05, theo chuẩn COCO [12]; chỉ số này đòi hỏi khung phải khớp chặt hơn.")
H2("2.6. Học chuyển giao và lý do chọn YOLO")
P("Với 97 ảnh huấn luyện, nếu huấn luyện từ đầu thì mô hình sẽ overfit rất nhanh. Nhóm dùng trọng số đã huấn luyện "
  "trên COCO [12] rồi tinh chỉnh (fine-tune) trên dữ liệu của mình. Nhóm chọn YOLO vì ba lý do. Thứ nhất, mô hình "
  "chạy được thời gian thực trên GPU phổ thông. Thứ hai, có sẵn trọng số pretrained cho nhiều kích cỡ, nên có thể "
  "thử cả bản nano và small. Thứ ba, Ultralytics có sẵn công cụ đánh giá, xuất ONNX và suy luận video, giúp nhóm "
  "tập trung vào dữ liệu và phân tích. Faster R-CNN [2] thường chính xác hơn trên vật thể nhỏ nhưng chậm hơn nhiều "
  "lần, không phù hợp với yêu cầu xử lý webcam.")

# ======================================================================
# 3. DỮ LIỆU
# ======================================================================
H1("3. Dữ liệu và quy trình xử lý")
H2("3.1. Nguồn dữ liệu và gán nhãn")
P("Nhóm tự chụp ảnh bằng điện thoại tại các phòng học thuộc 5 tòa A2, A3, A4, A5, A7, mỗi phòng chụp từ vài góc "
  "khác nhau, cộng thêm 34 ảnh chụp liên tiếp ngày 30/09/2026. Ảnh được gán nhãn khung giới hạn trên Roboflow [14] và "
  "xuất theo định dạng YOLO (mỗi ảnh có một tệp .txt, mỗi dòng gồm lớp và tọa độ tâm, chiều rộng, chiều cao đã chuẩn "
  "hóa). Tên ảnh đặt theo quy ước <Tòa>_<Phòng>_<STT>, ví dụ A5_P1_03, để biết ảnh thuộc phòng nào.")
P("Bộ dữ liệu có 139 ảnh và 1.565 đối tượng thuộc 8 lớp. Bảng 1 cho thấy dữ liệu mất cân bằng nặng: fan_off có 437 "
  "đối tượng trong khi board_on chỉ có 19 và fan_on có 82. Nguyên nhân là phần lớn ảnh được chụp khi quạt đã tắt, và "
  "mỗi phòng thường chỉ có một bảng chiếu.")
tot = split.set_index("split")[NAMES].sum()
TABLE(["Lớp"] + NAMES, [["Số đối tượng"] + [int(tot[c]) for c in NAMES]],
      "Số đối tượng của từng lớp trong toàn bộ dữ liệu", font=10)
FIGURE(FIG / "class_distribution.png", "Phân bố số đối tượng theo lớp trên các tập train, val, test", 15)
FIGURE(FIG / "dataset_samples.png", "Một số ảnh huấn luyện kèm nhãn", 16)
H2("3.2. Kích thước đối tượng")
P("Kích thước đối tượng được đo bằng căn bậc hai của tỉ lệ diện tích khung trên diện tích ảnh. Bảng 2 và Hình 3 cho "
  "thấy đèn là lớp nhỏ nhất: 250 trên 810 đèn có cạnh nhỏ hơn 6% cạnh ảnh. Ảnh gốc 4032×2268 khi thu về 640 thì "
  "một đèn ở cuối phòng chỉ còn vài điểm ảnh, đây là lý do nhóm thử thêm kích thước đầu vào 960.")
TABLE(["Lớp", "Nhỏ (<6%)", "Vừa (6–12%)", "Lớn (>12%)"],
      [[c] + [int(v) for v in size_df.loc[c].values] for c in NAMES],
      "Phân bố kích thước đối tượng theo lớp", widths=[4, 3, 3, 3])
FIGURE(FIG / "object_size_hist.png", "Histogram kích thước đối tượng", 13)
H2("3.3. Chia tập theo phòng để tránh rò rỉ dữ liệu")
P("Roboflow mặc định chia ảnh ngẫu nhiên. Vì mỗi phòng có nhiều ảnh gần giống nhau (chụp cách nhau vài giây, chỉ "
  "lệch góc một chút), cách chia này đưa ảnh của cùng một phòng vào cả tập huấn luyện lẫn tập kiểm tra. Mô hình khi "
  "đó chỉ cần nhớ phòng là đã đoán đúng, và kết quả trên tập kiểm tra cao hơn thực tế. Ở phiên bản dữ liệu v3 chia "
  "ngẫu nhiên, mô hình đạt mAP@0.5 = 0,98 trên tập test nhưng chỉ 0,80 trên tập val.")
P("Nhóm viết script scripts/split_by_room.py để gom ảnh theo tiền tố tên tệp (A5_P1_* là phòng P1 tòa A5) và gán mỗi phòng "
  "vào đúng một tập. Bộ ảnh chụp liên tiếp ngày 30/09 được coi là một nhóm và luôn nằm trong tập huấn luyện. Script "
  "thử ngẫu nhiên nhiều cách gán phòng (seed cố định bằng 0) và chọn cách có chi phí nhỏ nhất. Chi phí gồm độ lệch tỉ "
  "lệ số ảnh so với 70/15/15, độ lệch phân bố lớp so với toàn bộ dữ liệu, và một khoản phạt lớn nếu tập val hoặc test "
  "thiếu lớp nào. Kết quả ở Bảng 3: cả 8 lớp đều có mặt trong val và test.")
rows = []
for _, r in split.iterrows():
    nobj = int(r[NAMES].sum())
    rows.append([r["split"], ", ".join(g.replace("SESSION_0930", "bộ ảnh 30/09") for g in r["groups"].split()), int(r["images"]), nobj]
                + [int(r[c]) for c in NAMES])
TABLE(["Tập", "Phòng", "Ảnh", "Đối tượng"] + [c.replace("_", " ") for c in NAMES], rows,
      "Kết quả chia tập theo phòng", widths=[1.2, 4.6, 1, 1.4] + [1.1] * 8, font=8)
P("Để đo mức chênh lệch do rò rỉ, nhóm huấn luyện lại đúng cấu hình E2 (YOLO26n, ảnh 960, có tăng cường dữ liệu) "
  "trên cách chia ngẫu nhiên của Roboflow và đánh giá trên tập test của chính cách chia đó (Bảng 4). Cùng mô hình và "
  "siêu tham số, chia ngẫu nhiên cho mAP@0.5 cao hơn 0,158. Phần chênh lệch này đến từ việc mô hình đã thấy phòng "
  "đó khi huấn luyện, nên mọi kết quả trong báo cáo đều dùng cách chia theo phòng.")
TABLE(["Cách chia", "mAP@0.5 (test)", "mAP@0.5:0.95 (test)"],
      [["Ngẫu nhiên (Roboflow)", "0,856", "0,659"], ["Theo phòng (split_by_room.py)", "0,698", "0,572"],
       ["Chênh lệch", "+0,158", "+0,087"]],
      "Ảnh hưởng của rò rỉ dữ liệu, cấu hình E2", widths=[6, 4, 4])
H2("3.4. Tiền xử lý và tăng cường dữ liệu")
P("Khi huấn luyện và suy luận, ảnh được thu nhỏ giữ nguyên tỉ lệ rồi đệm viền (letterbox) về kích thước vuông 640 "
  "hoặc 960, giá trị điểm ảnh chuẩn hóa về [0, 1]. Tăng cường dữ liệu chỉ áp dụng cho tập huấn luyện, gồm: lật ngang "
  "với xác suất 0,5; xoay ±5°; phóng to/thu nhỏ ±50%; dịch ±10%; thay đổi màu HSV (h 0,015, s 0,7, v 0,4); "
  "mosaic [15] với xác suất 1,0, tắt ở 10 epoch cuối; mixup [16] với xác suất 0,1. Lật dọc giữ mặc định tắt của "
  "Ultralytics, phù hợp vì quạt và đèn luôn ở trên trần.")

# ======================================================================
# 4. THIẾT KẾ
# ======================================================================
H1("4. Thiết kế và triển khai phương pháp")
H2("4.1. Sơ đồ hệ thống")
P("Hình 4 là luồng xử lý từ đầu vào tới đầu ra. Hàng trên là phần suy luận bằng mô hình YOLO, hàng dưới là phần "
  "ứng dụng nhóm tự viết trong app/gradio_app.py.")
FIGURE(ASSET / "pipeline.png", "Sơ đồ hệ thống từ đầu vào đến đầu ra", 16)
H2("4.2. Mô hình và cấu hình huấn luyện")
P(f"Mô hình dùng trong ứng dụng là YOLO26s ({fmt(e3['Tham số (M)'], 2)} triệu tham số), khởi tạo từ trọng số "
  "pretrained trên COCO, kích thước đầu vào 960×960. Phiên bản hiện tại được huấn luyện lại trên tập dữ liệu đã làm "
  "giàu, với cùng cấu hình (mục 5.7). Các mô hình nano dùng để so sánh là YOLO26n (2,54 triệu tham số) "
  "và YOLO11n (2,61 triệu tham số). Cấu hình huấn luyện chung cho mọi thực nghiệm được tóm tắt trong Bảng 5.")
TABLE(["Tham số", "Giá trị"],
      [["Số epoch tối đa", "100"], ["Early stopping", "patience = 30 epoch (theo fitness = 0,1·mAP@0.5 + 0,9·mAP@0.5:0.95 trên val)"],
       ["Optimizer", "auto → Ultralytics chọn AdamW [17], lr = 0,000833, momentum 0,9, weight decay 0,0005"],
       ["Batch", "16 với ảnh 640; 8 với ảnh 960"], ["Seed", "0, chế độ deterministic"],
       ["Độ chính xác số", "AMP (tự động trộn FP16/FP32)"],
       ["Phần cứng", "NVIDIA GeForce RTX 5060 Laptop GPU 8 GB"],
       ["Phần mềm", "Ultralytics 8.4.218, PyTorch 2.11 (CUDA 12.8), Python 3.12"]],
      "Cấu hình huấn luyện", widths=[4, 11])
P("Hàm mất mát của YOLO26 là tổng có trọng số của ba thành phần. box_loss đo độ lệch vị trí khung dựa trên IoU. "
  "cls_loss là binary cross-entropy cho 8 lớp. l1_loss là sai số L1 trên tọa độ khung. YOLO11 dùng dfl_loss thay "
  "cho l1_loss. Chi tiết công thức theo tài liệu Ultralytics [7], [11].")
H2("4.3. Phần nhóm tự triển khai")
B("Thu thập và gán nhãn toàn bộ 139 ảnh, đặt tên ảnh theo phòng.")
B("Thuật toán chia tập theo phòng (scripts/split_by_room.py) mô tả ở mục 3.3.")
B("Notebook thực nghiệm chạy 5 cấu hình, đánh giá trên cùng tập test và sinh toàn bộ bảng, hình cho báo cáo.")
B("Module phân tích lỗi: với mỗi ảnh test, ghép dự đoán với nhãn thật theo IoU ≥ 0,5 (ghép tham lam theo độ tin "
  "cậy giảm dần), phân loại từng dự đoán là TP, FP hay nhầm lớp, từng nhãn thật là được phát hiện hay bị bỏ sót, "
  "rồi tính recall theo kích thước, theo độ sáng ảnh và theo lớp.")
B("Script scripts/run_seeds.py lặp lại 5 cấu hình với seed 1 và 2, đánh giá cả 3 seed và tính trung bình ± độ lệch chuẩn.")
B("Notebook benchmark 11 mô hình với 3 seed, đo độ chính xác, tốc độ trên GPU, CPU và ONNX Runtime.")
B("Làm giàu dữ liệu huấn luyện (scripts/enrich_dataset.py) và thí nghiệm ablation 21 lần huấn luyện "
  "(scripts/run_enriched.py), mục 5.7.")
B("Ứng dụng demo app/gradio_app.py.")
B("Hệ thống cảnh báo (chương 6): server FastAPI (app/server/), cơ sở dữ liệu lịch học giả lập trên PostgreSQL, "
  "gom kết quả video theo track, gửi Telegram, trang web lịch sử cảnh báo, và ứng dụng Android viết bằng Kotlin "
  "(app/android/).")
H2("4.4. Ứng dụng demo")
P("Ứng dụng viết bằng Gradio [18], có ba tab. Tab Ảnh nhận ảnh tải lên, dán từ clipboard hoặc chụp từ webcam. Tab "
  "Video xử lý cả video, mỗi N khung hình lấy một khung để tăng tốc, và trả về video đã vẽ khung. Tab Webcam chạy "
  "trực tiếp, cập nhật khoảng 3 lần mỗi giây và dùng ảnh đầu vào 640 để nhanh hơn. Người dùng chỉnh ngưỡng độ tin cậy bằng thanh trượt (mặc định 0,25) "
  "và có thể đánh dấu \"Phòng hiện không có người\".")
P("Sau khi phát hiện, ứng dụng đếm số thiết bị bật và tắt theo từng loại và nhân số thiết bị đang bật với công suất "
  "ước tính: điều hòa 1000 W, bảng chiếu hoặc máy chiếu 250 W, quạt trần 60 W, đèn 36 W. Các giá trị này khai báo trong "
  "app/devices.py và có thể sửa theo thực tế. Nếu phòng được đánh dấu là không có người mà còn thiết bị bật, ứng dụng "
  "hiện cảnh báo. Với video, thống kê lấy tại khung hình có nhiều thiết bị nhất.")
P("Hình 5 là kết quả chạy thử trên ảnh test A2_P1_01 (phòng chưa có trong tập huấn luyện), chụp với phiên bản mô "
  "hình đầu tiên, trước khi làm giàu dữ liệu. Mô hình tìm thấy 6 quạt "
  "tắt, 2 đèn tắt, 2 điều hòa tắt và 1 điều hòa bật. Ứng dụng báo 1 thiết bị đang bật, khoảng 1.000 W, và hiện cảnh "
  "báo vì ô \"phòng không có người\" đã được chọn. Thời gian chạy mô hình hiển thị trên màn hình là 297 ms; lúc "
  "chụp, GPU đang đồng thời chạy benchmark nên con số này cao hơn bình thường.")
FIGURE(ASSET / "app_result.png", "Ứng dụng demo, tab Ảnh: kết quả phát hiện, bảng thống kê và cảnh báo", 15.5)
FIGURE(ASSET / "app_video_tab.png", "Ứng dụng demo, tab Video", 13)

# ======================================================================
# 5. THỰC NGHIỆM
# ======================================================================
H1("5. Thực nghiệm, kết quả và thảo luận")
H2("5.1. Tổ chức thực nghiệm")
P("Nhóm chạy 5 cấu hình (Bảng 6). Mỗi cặp cấu hình chỉ khác nhau một yếu tố, để tách riêng ảnh hưởng của kích thước "
  "đầu vào, kích cỡ mô hình, thế hệ mô hình và tăng cường dữ liệu. Mọi cấu hình dùng cùng tập train/val/test chia theo "
  "phòng, cùng số epoch tối đa và cùng cách tính chỉ số, và được train 3 lần với seed 0, 1, 2. Mô hình được chọn theo "
  "epoch tốt nhất trên tập val, sau đó đánh giá trên tập test gồm 20 ảnh, 274 đối tượng.")
TABLE(["ID", "Mô hình", "imgsz", "Augment", "Mục đích so sánh"],
      [["E1", "YOLO26n", "640", "có", "baseline"], ["E2", "YOLO26n", "960", "có", "ảnh hưởng của độ phân giải đầu vào"],
       ["E3", "YOLO26s", "960", "có", "mô hình lớn hơn"], ["E4", "YOLO11n", "960", "có", "so với thế hệ YOLO trước"],
       ["E5", "YOLO26n", "960", "không", "ảnh hưởng của tăng cường dữ liệu"]],
      "Các cấu hình thực nghiệm", widths=[1.2, 2.5, 1.5, 1.8, 7.5])
H2("5.2. Kết quả trên tập kiểm tra")
LBL = {"E1_yolo26n_640": "E1 YOLO26n 640", "E2_yolo26n_960": "E2 YOLO26n 960", "E3_yolo26s_960": "E3 YOLO26s 960",
       "E4_yolo11n_960": "E4 YOLO11n 960", "E5_yolo26n_960_noaug": "E5 YOLO26n 960, không aug"}
SR = pd.read_csv(OUT / "seeds_raw.csv")
_g = SR.drop(columns="seed").groupby("Cấu hình", sort=False)
SM, SS = _g.mean(), _g.std()
def msd(e, c): return f"{fmt(SM.loc[e, c])} ± {fmt(SS.loc[e, c])}"
rows = []
for e in SM.index:
    rows.append([LBL[e], fmt(SM.loc[e, "Precision"]), fmt(SM.loc[e, "Recall"]), msd(e, "mAP@0.5"), msd(e, "mAP@0.5:0.95"),
                 fmt(E.loc[e, "mAP@0.5"]), fmt(E.loc[e, "Tham số (M)"], 2), fmt(SM.loc[e, "Epoch chạy"], 0) + f" ({fmt(SM.loc[e, 'Best epoch'], 0)})"])
TABLE(["Cấu hình", "P", "R", "mAP@0.5", "mAP@0.5:0.95", "mAP@0.5 seed 0", "Tham số (M)", "Epoch (best)"],
      rows, "So sánh 5 cấu hình trên tập test (trung bình ± độ lệch chuẩn, 3 seed)",
      widths=[3.4, 1.3, 1.3, 2.5, 2.5, 1.8, 1.6, 1.6], font=9, bold_rows=(2,))
P("Mỗi cấu hình được train 3 lần với seed 0, 1, 2; P, R và hai cột mAP đầu là trung bình ± độ lệch chuẩn trên 3 lần. "
  "Cột mAP@0.5 seed 0 là kết quả của lần train đầu tiên, cũng là lần dùng cho phân tích lỗi ở mục 5.3, 5.4 và cho phiên "
  "bản đầu của ứng dụng demo (ứng dụng hiện dùng mô hình ở mục 5.7). Cột Epoch là số epoch trung bình trước khi early stopping dừng, trong ngoặc là epoch tốt nhất trên val. "
  "Thời gian suy luận không đưa vào bảng này vì số đo bằng hàm val dao động mạnh giữa các lần chạy; mục 5.6 đo lại "
  "tốc độ cẩn thận hơn.", italic=True, size=11)
FIGURE(FIG / "seeds_comparison_bar.png", "So sánh Precision, Recall, mAP của 5 cấu hình trên tập test (3 seed)", 15.5)
P("Lần chạy đầu chỉ dùng seed 0 và cho ra một số kết luận không đứng vững khi lặp lại. Vì vậy nhóm train thêm seed 1 "
  "và seed 2 cho cả 5 cấu hình (script scripts/run_seeds.py, cùng cấu hình, chỉ khác seed). Kết quả seed 0 lặp lại đúng "
  "từng chữ số so với lần chạy đầu, nên phép đo ổn định; chênh lệch giữa các seed là do bản thân quá trình huấn luyện.")
P("E1 và E2 cho thấy ảnh hưởng của kích thước đầu vào. Tăng từ 640 lên 960 làm mAP@0.5:0.95 tăng từ 0,532 lên 0,583 và "
  "mAP@0.5 từ 0,684 lên 0,720. E2 cao hơn E1 ở cả 3 seed và ở cả hai chỉ số. Lớp light_off, lớp có nhiều đối tượng "
  "nhỏ nhất như đã nêu ở mục 3.2, tăng từ 0,817 lên 0,856.")
P("E2 và E3 cho thấy ảnh hưởng của kích cỡ mô hình, và đây là mức cải thiện lớn nhất: mAP@0.5 tăng từ 0,720 lên 0,785, "
  "mAP@0.5:0.95 từ 0,583 lên 0,648, Precision từ 0,692 lên 0,802. E3 cao hơn E2 ở cả 3 seed. Hai lớp \"đang bật\" khó "
  "nhất được lợi nhiều nhất: aircon_on từ 0,261 lên 0,457 và fan_on từ 0,231 lên 0,468. Đổi lại, số tham số tăng gần "
  "4 lần; chi phí về tốc độ được đo ở mục 5.6. Lần seed 0 của E3 đạt mAP@0.5 = 0,829, là lần cao nhất trong 3 seed; "
  "hai seed còn lại đạt 0,750 và 0,775.")
P("E2 và E4 so sánh YOLO26n với YOLO11n. mAP@0.5 gần bằng nhau (0,720 và 0,712). Trung bình mAP@0.5:0.95 của YOLO26n cao "
  "hơn (0,583 so với 0,544), nhưng khoảng cách này chủ yếu đến từ seed 0, lần E4 dừng rất sớm ở epoch 46 và chỉ đạt "
  "0,491. Ở seed 1, YOLO11n lại cao hơn (0,577 so với 0,568). Độ lệch chuẩn của E4 (0,046) lớn hơn khoảng cách giữa "
  "hai mô hình, và benchmark ở mục 5.6 (batch 16 thay vì 8) còn cho thứ tự ngược lại. Nhóm kết luận rằng trên dữ liệu "
  "này chưa phân biệt được YOLO26n và YOLO11n.")
P("E2 và E5 cho thấy tác dụng của tăng cường dữ liệu. Khi tắt augmentation, mAP@0.5 giảm từ 0,720 xuống 0,663, và giảm "
  "ở cả 3 seed. mAP@0.5:0.95 giảm từ 0,583 xuống 0,541, nhưng chỉ giảm ở 2 trong 3 seed. Hình 8 (seed 0) cho thấy E5 "
  "overfit rõ: train box_loss giảm xuống 0,23, thấp hơn nhiều so với các cấu hình khác (khoảng 0,9 đến 1,1), trong khi "
  "mAP trên val dừng ở khoảng 0,66. Với 97 ảnh huấn luyện, tăng cường dữ liệu có ích, nhất là cho mAP@0.5.")
FIGURE(FIG / "training_curves.png", "Đường cong huấn luyện (seed 0): mAP@0.5 trên val, box_loss trên train và val", 16)
P("Ở các cấu hình 960 với seed 0, mAP trên val đạt đỉnh trong khoảng epoch 16 đến 54 rồi đi ngang, nên early stopping dừng "
  "trước epoch 100. Với E3, val cls_loss thấp nhất ở epoch 40 (0,87) rồi tăng lại lên 0,98 ở epoch cuối, trong khi "
  "train box_loss vẫn giảm (1,59 xuống 0,91). Đây là dấu hiệu overfit; trọng số được giữ lại là của epoch tốt nhất "
  "nên không bị ảnh hưởng.")
H2("5.3. Kết quả theo từng lớp")
SPC = pd.read_csv(OUT / "seeds_per_class_map50.csv", index_col=0)
rows = [[c] + [fmt(SPC.loc[e, c]) for e in SPC.index] for c in NAMES]
TABLE(["Lớp", "E1", "E2", "E3", "E4", "E5"], rows, "mAP@0.5 theo lớp trên tập test (trung bình 3 seed)",
      widths=[3.5, 2, 2, 2, 2, 2])
FIGURE(FIG / "seeds_per_class_map50.png", "mAP@0.5 theo lớp của 5 cấu hình (trung bình 3 seed)", 15)
P("Các lớp board_off, board_on, fan_off và light_on đạt mAP@0.5 từ 0,88 trở lên ở E3. Hai lớp bảng đạt 0,995 ở hầu hết "
  "cấu hình, nhưng tập test chỉ có 6 board_off và 4 board_on nên con số này có độ tin cậy thống kê thấp. Hai lớp yếu "
  "nhất là aircon_on và fan_on: E3 chỉ đạt 0,457 và 0,468, còn các mô hình nano đều dưới 0,34.")
FIGURE(FIG / "confusion_matrix_best.png", "Ma trận nhầm lẫn chuẩn hóa của E3 trên tập test (cột là nhãn thật)", 13)
P("Ma trận nhầm lẫn của E3 seed 0 (Hình 10) cho thấy lỗi nằm ở cặp bật/tắt của cùng một thiết bị. 75% điều hòa đang bật bị đoán là "
  "đang tắt và 62% quạt đang quay bị đoán là quạt tắt. Chiều ngược lại rất hiếm: không quạt tắt nào bị đoán "
  "thành quạt quay, và chỉ 6% điều hòa tắt bị đoán thành bật. Cột background cho biết các phát hiện thừa: 42% trong số đó là light_off và 24% là fan_off.")
H2("5.4. Phân tích lỗi")
P("Nhóm ghép từng dự đoán của E3 (ngưỡng độ tin cậy 0,25) với nhãn thật theo IoU ≥ 0,5 trên 20 ảnh test. Bảng 9 liệt "
  "kê các cặp lớp bị nhầm. Lỗi hầu như luôn theo một chiều, từ \"đang bật\" sang \"đang tắt\".")
TABLE(["Nhãn thật", "Dự đoán thành", "Số lần"], conf_df.values.tolist(), "Các cặp lớp bị nhầm (E3, tập test)",
      widths=[4, 4, 3])
P("Có hai nguyên nhân. Một là trong ảnh tĩnh, quạt đang quay chỉ khác quạt tắt ở chỗ cánh hơi mờ, còn điều hòa đang "
  "bật chỉ khác ở đèn báo nhỏ hoặc cánh đảo gió mở. Hai là dữ liệu huấn luyện nghiêng về lớp \"tắt\": 280 fan_off so "
  "với 62 fan_on, 69 aircon_off so với 39 aircon_on. Khi không chắc chắn, mô hình đoán theo lớp chiếm đa số. Bảng 10 "
  "cho thấy recall của aircon_on chỉ 0,167 (2 trên 12) và fan_on 0,308 (4 trên 13), trong khi fan_off đạt 0,940.")
TABLE(["Lớp", "Số đối tượng", "Recall"], [[r["class"], int(r["Số đối tượng"]), fmt(r["Recall"])] for _, r in rb_cls.iterrows()],
      "Recall theo lớp (E3, tập test, IoU ≥ 0,5, đúng lớp)", widths=[4, 3.5, 3])
P("Recall theo kích thước (Bảng 11) giảm rõ với đối tượng nhỏ: 0,725 với đối tượng có cạnh dưới 6% ảnh, so với 0,870 "
  "với đối tượng lớn. Phần lớn đối tượng nhỏ là đèn ở cuối phòng.")
TABLE(["Kích thước", "Số đối tượng", "Recall"],
      [[r.iloc[0], int(r["Số đối tượng"]), fmt(r["Recall"])] for _, r in rb_size.iterrows()],
      "Recall theo kích thước đối tượng (E3, tập test)", widths=[4, 3.5, 3])
P("Kết quả theo độ sáng (Bảng 12) ngược với dự đoán ban đầu: ảnh sáng nhất lại có recall thấp nhất (0,738), ảnh tối "
  "đạt 0,885. Độ sáng ở đây là độ sáng trung bình của cả ảnh, chia thành 3 nhóm bằng nhau. Các ảnh sáng nhất phần lớn "
  "thuộc phòng A5_P2, là phòng có nhiều đối tượng nhất trong tập test (17 đến 26 đối tượng mỗi ảnh) và chụp hướng lên "
  "trần trắng. Vì vậy chưa thể kết luận độ sáng là nguyên nhân; nhiều khả năng mức độ đông đối tượng của phòng này "
  "mới là yếu tố chính.")
TABLE(["Độ sáng ảnh", "Số đối tượng", "Recall"],
      [[r.iloc[0], int(r["Số đối tượng"]), fmt(r["Recall"])] for _, r in rb_light.iterrows()],
      "Recall theo độ sáng ảnh (E3, tập test)", widths=[4, 3.5, 3])
P("Hình 11 và Hình 12 là hai trường hợp điển hình. Quy ước màu: xanh dương là dự đoán đúng, đỏ là dự đoán sai (FP hoặc "
  "nhầm lớp, có ghi [FP] hoặc [CLS]), xanh lá là nhãn thật bị bỏ sót (MISS).")
FIGURE(FIG / "error_analysis" / "good_A3_P1_08_jpeg.rf.586.jpg",
       "Trường hợp tốt (A3_P1_08): 15/15 đối tượng đúng, kể cả bảng tương tác đang bật và quạt đang quay ở góc ảnh", 15.5)
P("Ở ảnh A3_P1_08, các thiết bị nằm tách nhau, kích thước vừa phải và mô hình đúng cả 15 đối tượng. Ảnh này có cả "
  "board_on (bảng tương tác đang hiển thị) và một fan_on ở góc trên bên phải, nơi cánh quạt bị nhòe rõ do chuyển động. "
  "Khi vệt nhòe đủ rõ như vậy, mô hình nhận được trạng thái đang quay.")
FIGURE(FIG / "error_analysis" / "bad_A5_P2_01_jpeg.rf.6c6.jpg",
       "Trường hợp sai (A5_P2_01): 16 lỗi trên 23 đối tượng, tập trung ở dãy đèn cuối phòng", 15.5)
P("Ảnh A5_P2_01 có 16 lỗi (9 FP, 4 bỏ sót, 3 nhầm lớp). Phần lớn lỗi nằm ở dãy đèn xa phía cuối phòng. Ở đó các máng "
  "đèn nhỏ, nằm sát nhau và chồng lên cánh quạt, nên mô hình vừa tạo nhiều khung trùng hoặc lệch (FP), vừa nhầm "
  "giữa đèn bật và đèn tắt. Điều hòa âm trần ở mép trên ảnh bị cắt mất một phần và bị bỏ sót; một quạt ở mép phải cũng bị khoanh "
  "sai vị trí. Ảnh A5_P2_02 có lỗi tương tự: một dãy đèn dài bị tách thành nhiều khung nhỏ chồng lên nhau.")
P("Tóm lại, mô hình làm tốt khi thiết bị ở gần, tách rời nhau và trạng thái thể hiện rõ (đèn sáng, màn hình bảng sáng). "
  "Mô hình làm kém ở ba trường hợp: thiết bị nhỏ ở xa, thiết bị bị cắt ở mép ảnh, và trạng thái bật chỉ thể hiện qua "
  "chi tiết nhỏ như cánh quạt mờ hoặc đèn báo điều hòa.")
H2("5.5. Tốc độ")
P("Trên GPU RTX 5060 Laptop, E3 xử lý một ảnh mất trung bình 64 đến 66 ms qua hai lần đo, tức khoảng 15 ảnh mỗi "
  "giây. Con số này tính toàn bộ quá trình gồm đọc ảnh 4K từ ổ đĩa, tiền xử lý, chạy mạng và hậu xử lý, với batch 1 và "
  "ảnh 960. Khi ảnh đã nạp sẵn trong bộ nhớ và GPU đã khởi động, tiền xử lý, chạy mạng và hậu xử lý "
  "của YOLO26s chỉ mất khoảng 16 ms (mục 5.6), nên phần lớn thời gian còn lại nằm ở khâu đọc và giải mã ảnh. Giám sát phòng học chỉ cần khoảng 1 ảnh mỗi giây, nên tốc độ này dư cho một camera và có "
  "thể dùng một GPU cho nhiều phòng.")

# ---- benchmark
H2("5.6. Benchmark các phiên bản YOLO")
try:
    import importlib.util
    spec = importlib.util.spec_from_file_location("bench_text", ASSET / "bench_text.py")
    bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)
    bt.write(globals())
except FileNotFoundError:
    P("[Benchmark đang chạy, phần này sẽ được bổ sung.]", italic=True)

# ---- làm giàu dữ liệu
H2("5.7. Làm giàu dữ liệu để giảm nhầm điều hòa bật thành tắt")
H3("5.7.1. Nguyên nhân thật của lỗi điều hòa")
P("Mục 5.4 cho thấy điều hòa đang bật thường bị đoán là đang tắt. Khi đưa mô hình vào ứng dụng chụp thật, lỗi này "
  "lặp lại thường xuyên. Đo trên cả tập val và test (22 điều hòa đang bật), mô hình E3 seed 0 chỉ nhận đúng 5 cái, "
  "15 cái bị đoán là tắt. Nhóm cắt riêng từng điều hòa trong ba tập để xem mô hình nên dựa vào dấu hiệu gì.")
B("Dấu hiệu \"đang bật\" thật sự là cánh đảo gió mở thành các khe tối ở mép dưới và đèn số nhiệt độ màu cam.")
B("Trong 39 điều hòa đang bật của tập train, 12 cái là máy âm trần, phần lớn còn lại là máy treo tường đời cũ màu "
  "kem. Chỉ 1 cái là máy treo tường trắng hãng Casper đang mở cánh gió.")
B("Ngược lại, gần như mọi máy Casper trong tập train đều đang tắt, còn trong tập test phần lớn điều hòa đang bật "
  "lại chính là máy Casper.")
P("Mô hình vì thế đã học một lối tắt (shortcut learning [19]): \"máy Casper trắng thì là tắt\", thay vì nhìn vào "
  "cánh gió và đèn số. Đây là lệch phân bố giữa các phòng chứ không đơn thuần là thiếu dữ liệu. Nhóm không chụp "
  "thêm ảnh được nữa, nên chỉ có thể làm giàu tập train từ chính các ảnh đã có.")
H3("5.7.2. Phương pháp")
P("Chỉ tập train được làm giàu; tập val và test giữ nguyên để kết quả vẫn so sánh được với các mục trước. Toàn bộ "
  "do script scripts/enrich_dataset.py thực hiện, seed cố định bằng 0. Nhóm dùng hai kỹ thuật:")
B("Nhân bản có biến đổi: mỗi ảnh train có ít nhất một thiết bị đang bật (aircon_on, board_on, fan_on) được sinh thêm "
  "2 bản. Mỗi bản cắt ngẫu nhiên 80–100% ảnh rồi phóng về kích thước cũ (bỏ khung còn thấy dưới 60%), lật ngang với "
  "xác suất 0,5, đổi độ tương phản (×0,8–1,2), độ sáng (±25), gamma (0,8–1,25), làm mờ Gauss với xác suất 0,3 và nén "
  "lại JPEG chất lượng 60–95 như ảnh điện thoại gửi qua mạng. Không đổi sắc độ (hue), để giữ màu cam của đèn số.")
B("Hoán đổi điều hòa, một dạng cắt dán đối tượng [20], [21]: với mỗi ảnh có aircon_off, nhóm dán ảnh cắt của một "
  "aircon_on lấy từ ảnh train khác đè lên vị trí đó (mỗi khung có xác suất 0,7) và đổi nhãn thành aircon_on; làm "
  "ngược lại với ảnh có aircon_on. Ảnh dán được co về đúng kích thước khung, khớp độ sáng trung bình với vùng cũ và "
  "làm mềm viền. Trong 8 ảnh cắt chọn ngẫu nhiên, nhóm lấy ảnh có tỉ lệ khung gần nhất, và bỏ qua nếu tỉ lệ lệch quá "
  "khoảng 35%, để hạn chế dán máy âm trần vào chỗ máy treo tường. Kỹ thuật này buộc mô hình phải nhìn chính chiếc "
  "máy, vì bối cảnh phòng và hãng máy không còn đi kèm cố định với một trạng thái.")
P("Từ hai kỹ thuật, nhóm tạo ba biến thể của tập train: D1 chỉ nhân bản biến đổi, D2 chỉ hoán đổi điều hòa, D3 kết "
  f"hợp cả hai. D0 là tập train gốc. Bảng {tab_no[0] + 1} là số ảnh và số đối tượng của từng biến thể; Hình "
  f"{fig_no[0] + 1} là một số ví dụ hoán đổi.")
rows = []
for k in ["Số ảnh"] + NAMES:
    rows.append([k, int(ENR["full"].loc[k, "Gốc"])] + [int(ENR[v].loc[k, "Sau làm giàu"]) for v in ("aug", "swap", "full")])
TABLE(["", "D0 gốc", "D1 nhân bản", "D2 hoán đổi", "D3 kết hợp"], rows,
      "Số ảnh và số đối tượng trong tập train của các biến thể", widths=[3.5, 2.5, 2.8, 2.8, 2.8], bold_rows=(0,))
n_swap = FIGURE(FIG / "enrich_swap_examples.png", "Ví dụ hoán đổi điều hòa: hàng trên là vùng gốc, hàng dưới là sau "
                "khi dán và đổi nhãn", 16)
P("Ảnh hoán đổi là ảnh ghép nên không hoàn toàn tự nhiên: viền dán đôi khi lộ, và bộ lọc tỉ lệ khung chưa đủ để "
  f"phân biệt máy âm trần với máy treo tường (Hình {n_swap}, cột 1 và 2). Đây là cách làm tạm khi không thể chụp thêm.")
H3("5.7.3. Tổ chức thí nghiệm")
P("Thí nghiệm gồm hai phần, mỗi lần huấn luyện lặp với 3 seed (0, 1, 2) và giữ nguyên mọi siêu tham số của mục 4.2; "
  "chỉ tập train thay đổi. Phần 1 là ablation trên E3: huấn luyện với D1, D2, D3 để tách đóng góp của từng kỹ thuật. "
  "Phần 2 kiểm tra độ tổng quát: huấn luyện D3 trên cả 5 cấu hình E1–E5. D0 dùng lại 15 lần huấn luyện của mục 5.2, "
  "được đánh giá lại cùng lúc với các biến thể bằng Ultralytics 8.4.219, nên có thể lệch khoảng 0,001 so với mục 5.2. "
  "Tổng cộng 21 lần huấn luyện mới (scripts/run_enriched.py). Ultralytics tự giảm batch khi thiếu bộ nhớ GPU; script "
  "kiểm tra batch thực tế sau mỗi lần và huấn luyện lại lần nào bị giảm, để mọi lần đều dùng đúng batch của mục 4.2.")
P("Ngoài các chỉ số trên tập test như trước, nhóm đo thêm ma trận nhầm riêng cho điều hòa trên tập val và test "
  "(22 điều hòa bật, 43 điều hòa tắt; ngưỡng độ tin cậy 0,25, IoU ≥ 0,5): mỗi điều hòa thật được ghép với dự đoán "
  "điều hòa có IoU lớn nhất và xếp vào một trong ba ô: đoán bật, đoán tắt hoặc bỏ sót. Recall điều hòa bật là tỉ lệ "
  "điều hòa bật được đoán đúng là bật.")
H3("5.7.4. Kết quả ablation trên E3")
rows = []
for v in (D0, D1, D2, D3):
    r = ES.loc[(E3K, v)]
    rows.append([v, fmt(r["Precision mean"]), fmt(r["Recall mean"]), emsd(E3K, v, "mAP@0.5"),
                 emsd(E3K, v, "mAP@0.5:0.95"), fmt(EPC.loc[(E3K, v), "aircon_on"]), emsd(E3K, v, "recall_on"),
                 fmt(r["recall_off mean"])])
n_abl = TABLE(["Dữ liệu train", "P", "R", "mAP@0.5", "mAP@0.5:0.95", "AP50 aircon_on", "Recall điều hòa bật",
               "Recall điều hòa tắt"], rows,
              "Ablation làm giàu dữ liệu trên E3 YOLO26s 960 (P, R, mAP, AP50 trên test; recall điều hòa trên val + test; "
              "trung bình ± độ lệch chuẩn 3 seed)", widths=[3.4, 1.2, 1.2, 2.3, 2.3, 1.7, 2.3, 1.7], font=9, bold_rows=(3,))
rows = []
for v in (D0, D1, D2, D3):
    a = EAC.loc[(E3K, v)]
    rows.append([v] + [int(a[k]) for k in ("on->on", "on->off", "on->miss", "off->on", "off->off", "off->miss")])
n_cm = TABLE(["Dữ liệu train", "Bật → bật", "Bật → tắt", "Bật → bỏ sót", "Tắt → bật", "Tắt → tắt", "Tắt → bỏ sót"], rows,
             "Ma trận nhầm điều hòa của E3 trên val + test, cộng dồn 3 seed (66 lượt điều hòa bật, 129 lượt điều hòa tắt)",
             widths=[3.6, 1.9, 1.9, 2.1, 1.9, 1.9, 2.1], font=10, bold_rows=(3,))
FIGURE(FIG / "enriched_comparison.png", "Kết quả làm giàu dữ liệu: (a) ablation trên E3; (b) D0 so với D3 trên 5 cấu hình", 16)
P(f"Bảng {n_abl} và Bảng {n_cm} cho thấy ba điều. Thứ nhất, hoán đổi điều hòa (D2) là kỹ thuật đóng góp chính: recall "
  f"điều hòa bật tăng từ {fmt(e3d0['recall_on mean'], 2)} lên {fmt(ES.loc[(E3K, D2), 'recall_on mean'], 2)}, số lượt "
  f"điều hòa bật bị đoán là tắt giảm từ {int(EAC.loc[(E3K, D0), 'on->off'])} xuống {int(EAC.loc[(E3K, D2), 'on->off'])} "
  "trên 66, và mAP@0.5 chung cũng tăng. Thứ hai, chỉ nhân bản biến đổi (D1) giúp một phần với điều hòa "
  f"({fmt(ES.loc[(E3K, D1), 'recall_on mean'], 2)}) nhưng mAP@0.5 chung giảm nhẹ và AP50 của fan_on giảm từ "
  f"{fmt(EPC.loc[(E3K, D0), 'fan_on'])} xuống {fmt(EPC.loc[(E3K, D1), 'fan_on'])}; nhân bản nhiều lần cùng một ảnh có "
  "thể làm mô hình học thuộc các ảnh đó. Thứ ba, kết hợp cả hai (D3) cho kết quả tốt nhất ở mọi chỉ số: mAP@0.5 = "
  f"{emsd(E3K, D3, 'mAP@0.5')}, mAP@0.5:0.95 = {emsd(E3K, D3, 'mAP@0.5:0.95')}, recall điều hòa bật = "
  f"{emsd(E3K, D3, 'recall_on')}, AP50 aircon_on từ {fmt(EPC.loc[(E3K, D0), 'aircon_on'])} lên "
  f"{fmt(EPC.loc[(E3K, D3), 'aircon_on'])}. Độ lệch chuẩn của recall điều hòa bật giảm từ "
  f"{fmt(ES.loc[(E3K, D2), 'recall_on std'], 2)} (D2) xuống {fmt(e3d3['recall_on std'], 2)} (D3), tức kết quả ổn "
  "định hơn giữa các seed.")
P(f"Cái giá phải trả là số lượt điều hòa tắt bị đoán là bật tăng từ {int(EAC.loc[(E3K, D0), 'off->on'])} lên "
  f"{int(EAC.loc[(E3K, D3), 'off->on'])} trên 129. Với ứng dụng cảnh báo, lỗi này chỉ gây thêm cảnh báo thừa, trong "
  "khi lỗi ngược lại (bỏ sót điều hòa đang bật) mới là lỗi làm hệ thống mất tác dụng.")
H3("5.7.5. Độ tổng quát trên 5 cấu hình")
CFG5 = ["E1_yolo26n_640", "E2_yolo26n_960", E3K, "E4_yolo11n_960", "E5_yolo26n_960_noaug"]
rows = []
for c in CFG5:
    a, b = ES.loc[(c, D0)], ES.loc[(c, D3)]
    rows.append([LBL[c]] + [f"{fmt(a[m + ' mean'], 3 if m.startswith('mAP') else 2)} → {fmt(b[m + ' mean'], 3 if m.startswith('mAP') else 2)}"
                            for m in ("mAP@0.5", "mAP@0.5:0.95", "recall_on", "recall_off")])
n_gen = TABLE(["Cấu hình", "mAP@0.5", "mAP@0.5:0.95", "Recall điều hòa bật", "Recall điều hòa tắt"], rows,
              "D0 → D3 trên 5 cấu hình (trung bình 3 seed)", widths=[4.2, 2.8, 2.8, 2.8, 2.8], font=10, bold_rows=(2,))
gains = [ES.loc[(c, D3), "mAP@0.5 mean"] - ES.loc[(c, D0), "mAP@0.5 mean"] for c in CFG5]
P(f"Bảng {n_gen}: mAP@0.5 và mAP@0.5:0.95 tăng ở cả 5 cấu hình, mAP@0.5 tăng từ {fmt(min(gains))} đến "
  f"{fmt(max(gains))}. Tuy vậy, chỉ E3 (YOLO26s) thật sự sửa được lỗi điều hòa bật. Với các mô hình nano, recall "
  "điều hòa bật gần như không đổi; phần tăng của chúng đến chủ yếu từ điều hòa tắt và các lớp khác. Ở E2 và E4, AP50 "
  f"của aircon_on có tăng ({fmt(EPC.loc[('E2_yolo26n_960', D0), 'aircon_on'])} → "
  f"{fmt(EPC.loc[('E2_yolo26n_960', D3), 'aircon_on'])} và {fmt(EPC.loc[('E4_yolo11n_960', D0), 'aircon_on'])} → "
  f"{fmt(EPC.loc[('E4_yolo11n_960', D3), 'aircon_on'])}), nhưng độ tin cậy của các dự đoán này vẫn thấp nên ở ngưỡng "
  "0,25 nhiều điều hòa bật vẫn bị bỏ sót. Nhóm cho rằng mô hình nano không đủ dung lượng để học các chi tiết nhỏ như "
  "khe cánh gió hay đèn số; đây là giả thuyết, chưa được kiểm chứng riêng.")
rows = [[c] + [fmt(EPC.loc[(E3K, v), c]) for v in (D0, D1, D2, D3)] for c in NAMES]
TABLE(["Lớp", "D0", "D1", "D2", "D3"], rows, "AP50 theo lớp của E3 trên tập test (trung bình 3 seed)",
      widths=[3.5, 2.2, 2.2, 2.2, 2.2])
P("Theo từng lớp, D3 cải thiện rõ hai lớp điều hòa và light_off, giữ nguyên các lớp khác. fan_on vẫn là lớp yếu "
  "nhất ở mọi biến thể: làm giàu dữ liệu không giải quyết được việc quạt quay và quạt tắt gần như giống nhau trong "
  "ảnh tĩnh.")
H3("5.7.6. Chọn mô hình cho ứng dụng")
try:
    ACR = pd.read_csv(OUT / "enriched_aircon_raw.csv", encoding="utf-8-sig")
    RAW = pd.read_csv(OUT / "enriched_raw.csv", encoding="utf-8-sig")
    rows = []
    for v, s, name in ((D0, 0, "D0 seed 0 (phiên bản đầu)"), (D3, 0, "D3 seed 0 (đang dùng)"), (D3, 1, "D3 seed 1"),
                       (D3, 2, "D3 seed 2")):
        a = ACR[(ACR["Cấu hình"] == E3K) & (ACR["Dữ liệu"] == v) & (ACR["seed"] == s)].iloc[0]
        m = RAW[(RAW["Cấu hình"] == E3K) & (RAW["Dữ liệu"] == v) & (RAW["seed"] == s)].iloc[0]
        rows.append([name, fmt(m["mAP@0.5"]), fmt(m["mAP@0.5:0.95"]), fmt(a["recall_on"], 2),
                     f"{int(a['on->off'])}/22", f"{int(a['off->on'])}/43"])
    n_sel = TABLE(["Mô hình E3", "mAP@0.5 (test)", "mAP@0.5:0.95 (test)", "Recall điều hòa bật",
                   "Bật → tắt", "Tắt → bật"], rows, "So sánh các lần huấn luyện E3 để chọn mô hình cho ứng dụng",
                  widths=[4.4, 2.2, 2.6, 2.2, 1.8, 1.8], font=10, bold_rows=(1,))
    P(f"Ứng dụng dùng E3 huấn luyện trên D3 với seed 0 (Bảng {n_sel}). So với phiên bản đầu, số điều hòa bật bị đoán là "
      "tắt giảm mạnh. Nhóm chọn lần này dựa trên kết quả có cả tập test, vì trên tập val ba seed gần như bằng nhau "
      "(mAP@0.5:0.95 0,655, 0,657 và 0,658), nên con số riêng của lần này lạc quan hơn thực tế; khi so sánh phương "
      "pháp, cần dùng trung bình 3 seed ở Bảng " + str(n_abl) + ". Trên ảnh mẫu A2_P1_01 của Hình 5, mô hình mới đếm "
      "đúng 5 quạt tắt và 3 đèn tắt nhưng vẫn chưa nhận ra 2 điều hòa đang bật ở mép ảnh: mô hình tốt hơn trên toàn "
      "tập, nhưng không phải ảnh nào cũng tốt hơn.")
except FileNotFoundError:
    P("[Thiếu outputs/enriched_aircon_raw.csv - chạy scripts/run_enriched.py --eval]", italic=True)
H3("5.7.7. Hạn chế của thí nghiệm")
B("Tập đánh giá nhỏ: test có 12 điều hòa bật, val + test có 22. Chênh lệch khoảng ±0,03 mAP có thể chỉ là dao động "
  "giữa các seed.")
B("Ma trận nhầm điều hòa tính cả trên tập val, là tập dùng để chọn epoch tốt nhất, nên có thể lạc quan hơn một chút. "
  "Sai lệch này như nhau cho mọi biến thể, nên vẫn so sánh được giữa các biến thể.")
B("Số ảnh train của các biến thể khác nhau (205, 169 và 275 ảnh), nên một phần chênh lệch có thể do số bước huấn "
  "luyện mỗi epoch khác nhau chứ không chỉ do kỹ thuật làm giàu.")
B("Ảnh hoán đổi là ảnh ghép. Chụp thêm ảnh thật của máy Casper đang bật vẫn là cách tốt nhất.")

# ======================================================================
# 6. HỆ THỐNG CẢNH BÁO
# ======================================================================
H1("6. Hệ thống cảnh báo thiết bị quên tắt")
H2("6.1. Kiến trúc")
P("Ứng dụng demo ở mục 4.4 yêu cầu người dùng tự đánh dấu phòng có người hay không. Để dùng được trong trường, nhóm "
  "xây dựng thêm một hệ thống gồm ba phần (Hình " + str(fig_no[0] + 1) + "). Sinh viên dùng ứng dụng Android chọn "
  "phòng rồi chụp ảnh hoặc quay video thiết bị. Server nhận ảnh, nhận diện thiết bị bằng mô hình ở mục 5.7, tra lịch "
  "học của phòng tại thời điểm chụp và quyết định có cảnh báo hay không. Nếu có, server gửi ảnh đã vẽ khung kèm thông "
  "tin qua Telegram cho người quản lý. Nhóm chọn xử lý trên server thay vì trên điện thoại để dùng chung một mô hình "
  "YOLO26s trên GPU, không phải chuyển đổi và thu nhỏ mô hình cho từng loại điện thoại.")
FIGURE(ASSET / "system.png", "Kiến trúc hệ thống cảnh báo", 16)
B("Server viết bằng FastAPI [22], chạy trên laptop có GPU. Mô hình được nạp một lần và dùng chung, có khóa để các yêu "
  "cầu đồng thời không chạy mô hình cùng lúc.")
B("Cơ sở dữ liệu PostgreSQL 16 [23] chạy trong Docker, lưu tòa nhà, phòng, ca học, giờ hành chính, báo cáo và cảnh báo.")
B("Điện thoại kết nối tới server qua Wi-Fi nội bộ. Khi mạng trường chặn kết nối giữa các thiết bị, server được đưa ra "
  "Internet bằng Cloudflare Quick Tunnel chạy trong Docker; người dùng nhập địa chỉ https được cấp vào ứng dụng. "
  "Địa chỉ này đổi sau mỗi lần khởi động lại tunnel.")
H2("6.2. Cơ sở dữ liệu lịch học giả lập")
P("Nhóm không có lịch học thật của trường nên tự sinh dữ liệu giả lập bằng script app/server/seed, seed cố định để "
  "kết quả lặp lại được. Dữ liệu được ghi rõ là giả lập trên mọi trang web của hệ thống.")
B("Tòa giảng đường A2 đến A9, mỗi tòa 3, 5 hoặc 7 tầng, mỗi tầng 5–6 phòng, mã phòng dạng 301-A5. Tòa hành chính T15 "
  "có 15 tầng, mỗi tầng 3–4 phòng ban. Tổng cộng 9 tòa, 261 phòng.")
B("Mỗi ngày từ thứ 2 đến thứ 7 có 5 ca: 07:00–09:25, 09:35–12:00, 12:55–15:20, 15:30–17:55 và 18:00–20:25. Ca ban "
  "ngày có lớp với xác suất 0,65, ca tối 0,35. Học kỳ giả lập 18 tuần từ 07/09/2026, tổng cộng 66.888 ca học.")
B("Phòng ban ở T15 không có ca học mà làm việc theo giờ hành chính: thứ 2 đến thứ 6, 07:30–11:30 và 13:30–17:00.")
B("Bảng ca học có ràng buộc loại trừ của PostgreSQL (EXCLUDE USING gist trên mã phòng và khoảng thời gian), nên cơ sở "
  "dữ liệu tự từ chối hai ca trùng giờ ở cùng một phòng.")
H2("6.3. Quy tắc cảnh báo")
P("Với mỗi báo cáo, server lấy danh sách thiết bị đang bật từ kết quả nhận diện rồi xét lịch của phòng tại thời điểm "
  "chụp, theo giờ Việt Nam.")
B("Phòng học được coi là đang sử dụng từ 15 phút trước giờ vào đến 15 phút sau giờ ra của mỗi ca, để không cảnh báo "
  "nhầm lúc lớp vừa vào hoặc vừa tan. Phòng ban được coi là đang sử dụng trong giờ hành chính.")
B("Cảnh báo khi có ít nhất một thiết bị đang bật và phòng không trong thời gian sử dụng.")
B("Chống gửi lặp: nếu cùng phòng, cùng tập loại thiết bị đang bật đã được gửi cảnh báo thành công trong 30 phút trước "
  "đó, báo cáo mới chỉ được lưu, không gửi Telegram lần nữa. Chỉ những cảnh báo đã gửi thành công mới được tính, nên "
  "nếu lần trước gửi lỗi thì lần sau vẫn gửi.")
B("Tin Telegram (sendPhoto [24]) gồm ảnh đã vẽ khung, tên phòng, số thiết bị đang bật theo loại, công suất ước tính, "
  "lý do (ví dụ \"Không có ca học; ca kế tiếp: ... ngày 27/11\") và đường link tới trang chi tiết của báo cáo.")
B("Chế độ demo cho phép ứng dụng gửi kèm một thời điểm giả lập, để trình diễn tình huống phòng trống vào bất kỳ lúc "
  "nào. Khi tắt chế độ demo, server luôn dùng giờ thật và bỏ qua thời điểm do ứng dụng gửi.")
H2("6.4. Xử lý video")
P("Nếu chạy mô hình trên từng khung hình rồi cộng lại, một thiết bị xuất hiện trong nhiều khung sẽ bị đếm nhiều lần. "
  "Server lấy khoảng 3 khung mỗi giây trong tối đa 15 giây đầu của video, chạy YOLO kèm bộ theo vết ByteTrack [25] để "
  "gán cùng một mã track cho cùng một thiết bị qua các khung. Track xuất hiện dưới 3 khung bị bỏ để loại phát hiện "
  "thoáng qua. Với mỗi track, loại thiết bị và trạng thái lấy theo đa số phiếu qua các khung; nếu số phiếu bật và tắt "
  "bằng nhau thì chọn bật, vì bỏ sót thiết bị đang bật là lỗi nặng hơn. Thử với video lia máy dựng từ một ảnh test, "
  "tổng số thiết bị sau khi gộp xấp xỉ số thiết bị nhiều nhất thấy được trong một khung hình, thay vì tổng số lần "
  "phát hiện qua mọi khung hình.")
P("Nhóm cũng thử một cách nhận biết quạt đang quay từ video: so độ chênh lệch giữa hai khung liên tiếp bên trong "
  "khung của quạt với một vành bao quanh nó. Chức năng này đang tắt mặc định vì nhóm chưa có video quạt quay thật để "
  "chọn ngưỡng; kiểm thử mới chỉ xác nhận nó không biến quạt tắt trong video tĩnh thành quạt quay.")
H2("6.5. Ứng dụng Android")
P("Ứng dụng viết bằng Kotlin với Jetpack Compose, dùng CameraX để chụp ảnh và quay video, OkHttp để gửi lên server. "
  "Ứng dụng có bốn màn hình:")
B("Chọn phòng: chọn tòa nhà và phòng; một thẻ cho biết lịch hiện tại của phòng (đang có lớp nào hoặc ca kế tiếp).")
B("Chụp: chế độ Ảnh hoặc Video. Video tự dừng ở 15 giây và không ghi âm, nên ứng dụng không cần quyền micro. Có thể "
  "chọn ảnh hoặc video từ thư viện; video dài hơn 15 giây bị từ chối kèm thông báo.")
B("Kết quả: ảnh đã vẽ khung, bảng thiết bị bật/tắt, công suất ước tính và một trong bốn kết luận: đã gửi cảnh báo, "
  "đã ghi nhận nhưng không gửi lại (vừa cảnh báo gần đây), cần cảnh báo nhưng chưa gửi được Telegram, hoặc không cần "
  "cảnh báo.")
B("Cài đặt: địa chỉ server (tự thêm http:// cho IP nội bộ hoặc https:// cho tên miền), mã sinh viên người báo cáo và "
  "thời điểm giả lập khi server bật chế độ demo.")
P("Server có thêm trang web /alerts liệt kê lịch sử cảnh báo kèm ảnh, trạng thái gửi Telegram, và trang lịch theo "
  "tuần của từng phòng.")
H2("6.6. Kiểm thử")
B("Server có 81 kiểm thử tự động với pytest, chạy trên một cơ sở dữ liệu kiểm thử riêng: lược đồ và ràng buộc trùng "
  "ca, sinh dữ liệu, tra lịch (các mốc nới 15 phút, giờ hành chính), quy tắc cảnh báo và chống gửi lặp, định dạng tin "
  "Telegram (giả lập Bot API), các API và trang web, và 7 kiểm thử chạy mô hình thật trên GPU (ảnh, ảnh xoay EXIF, "
  "video tĩnh không bị đếm lặp, video lia máy).")
B("Ứng dụng Android có 27 unit test: gọi API (giả lập server bằng MockWebServer), chuẩn hóa địa chỉ server, kiểm tra "
  "thời điểm giả lập, chọn kết luận hiển thị và giới hạn độ dài video.")
B("Chạy thử đầu cuối với server thật: phòng đang có lớp không bị cảnh báo; phòng trống bị cảnh báo và tin được gửi tới "
  "Telegram; gửi lại ngay thì không gửi Telegram lần hai. Ứng dụng đã được cài trên điện thoại thật và gửi báo cáo tới "
  "server thành công; server cũng được truy cập thử qua Cloudflare Tunnel.")

# ======================================================================
# 7. KẾT LUẬN
# ======================================================================
H1("7. Kết luận và hướng phát triển")
H2("7.1. Đối chiếu với mục tiêu")
N(1, "Mục tiêu mAP@0.5 ≥ 0,8 đã đạt. Với dữ liệu gốc, YOLO26s ảnh 960 chỉ đạt ở seed 0 "
  f"({fmt(e3['mAP@0.5'])}), trung bình 3 seed là {fmt(e3d0['mAP@0.5 mean'])}. Sau khi làm giàu dữ liệu, trung bình 3 "
  f"seed là {emsd(E3K, D3, 'mAP@0.5')} và cả 3 seed đều trên 0,8. RT-DETR-l với dữ liệu gốc cũng đạt (trung bình "
  "0,884). Các mô hình nano chưa đạt.")
N(2, "Mục tiêu đánh giá trên phòng chưa thấy đã đạt: tập test gồm 3 phòng A2_P1, A3_P1, A5_P2 không có trong train và "
  "val. Thí nghiệm ở mục 3.3 cho thấy nếu chia ngẫu nhiên thì mAP@0.5 bị đánh giá cao thêm 0,158.")
N(3, "Mục tiêu ứng dụng demo đã đạt: ứng dụng nhận ảnh, video, webcam, thống kê thiết bị bật/tắt, ước tính công suất và "
  "cảnh báo khi phòng không có người.")
N(4, "Mục tiêu hệ thống cảnh báo đã đạt ở mức chạy được đầu cuối: ứng dụng Android gửi ảnh hoặc video, server đối "
  "chiếu với lịch học giả lập và gửi cảnh báo Telegram. Hệ thống chưa được thử với lịch học thật và chưa chạy lâu dài.")
H2("7.2. Những gì nhóm đã hoàn thành")
P("Nhóm đã xây dựng bộ dữ liệu 139 ảnh, 1.565 đối tượng; viết thuật toán chia tập theo phòng và đo được mức rò rỉ khi "
  "chia ngẫu nhiên; chạy 5 thực nghiệm so sánh và benchmark 11 mô hình với 3 seed, đo cả độ chính xác lẫn tốc độ trên GPU và CPU; phân tích lỗi theo lớp, kích thước và độ sáng; "
  "tìm ra nguyên nhân lỗi điều hòa và làm giàu dữ liệu, kiểm chứng bằng 21 lần huấn luyện; làm ứng dụng demo; và "
  "xây dựng hệ thống cảnh báo gồm server, cơ sở dữ liệu lịch học, ứng dụng Android và Telegram.")
H2("7.3. Hạn chế")
B("Dữ liệu nhỏ và mất cân bằng: chỉ 139 ảnh, board_on có 19 đối tượng, fan_on có 82.")
B("Tập test chỉ gồm 3 phòng, 20 ảnh. Cùng một mô hình, đổi seed có thể làm mAP@0.5 thay đổi tới 0,08 (YOLO26s). "
  "Nhóm đã lặp mỗi cấu hình 3 lần, nhưng 3 lần vẫn ít; chênh lệch nhỏ hơn khoảng 0,04 giữa hai cấu hình chưa đủ để kết luận.")
B(f"Quạt đang quay vẫn khó nhận ra trong ảnh tĩnh: AP50 của fan_on chỉ {fmt(EPC.loc[(E3K, D3), 'fan_on'])} ngay cả "
  f"sau khi làm giàu dữ liệu. Recall điều hòa bật đã tăng lên {fmt(e3d3['recall_on mean'], 2)} nhưng vẫn còn khoảng "
  f"{round((1 - e3d3['recall_on mean']) * 100, -1):.0f}% điều hòa bật bị bỏ sót hoặc nhận nhầm.")
B("Phần cải thiện điều hòa dựa trên ảnh ghép, và chỉ có tác dụng rõ với mô hình YOLO26s.")
B("Chưa có ảnh ban đêm và ảnh từ camera cố định gắn trên tường, vốn là góc nhìn khi triển khai thật.")
B("Lịch học là giả lập. Server chạy trên laptop, chưa có đăng nhập: ai biết địa chỉ server cũng gửi được báo cáo.")
H2("7.4. Hướng phát triển")
B("Thu thêm ảnh thật có quạt đang quay, điều hòa đang bật (nhất là máy Casper) và bảng chiếu đang bật, ưu tiên các "
  "phòng mới để tăng số phòng trong tập test.")
B("Thu video quạt đang quay để đánh giá và chọn ngưỡng cho chức năng nhận biết quạt quay từ chuyển động (mục 6.4).")
B("Kết nối với lịch học thật của trường và cho sinh viên đăng nhập bằng tài khoản trường; email sinh viên "
  "@lms.utc.edu.vn thuộc Microsoft 365, nên phù hợp đăng nhập bằng Microsoft thay vì Google.")
B("Thêm lớp person của COCO để hệ thống biết phòng còn người dù đang ngoài giờ học.")
B("Thử dùng RT-DETR-l khi có GPU đủ mạnh, vì với dữ liệu gốc mô hình này đã chính xác hơn rõ ở aircon_on và fan_on; "
  "có thể kết hợp với dữ liệu làm giàu.")
B("Xuất mô hình sang ONNX hoặc TensorRT để chạy trên Jetson hoặc máy tính nhỏ đặt tại từng tòa nhà.")

# ======================================================================
# PHẦN CUỐI
# ======================================================================
H1("Tài liệu tham khảo")
REFS = [
    "Y. LeCun, L. Bottou, Y. Bengio, P. Haffner, \"Gradient-based learning applied to document recognition\", Proceedings of the IEEE, 86(11), 1998.",
    "S. Ren, K. He, R. Girshick, J. Sun, \"Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks\", NeurIPS 2015.",
    "W. Liu et al., \"SSD: Single Shot MultiBox Detector\", ECCV 2016.",
    "J. Redmon, S. Divvala, R. Girshick, A. Farhadi, \"You Only Look Once: Unified, Real-Time Object Detection\", CVPR 2016.",
    "T.-Y. Lin et al., \"Feature Pyramid Networks for Object Detection\", CVPR 2017.",
    "S. Liu, L. Qi, H. Qin, J. Shi, J. Jia, \"Path Aggregation Network for Instance Segmentation\", CVPR 2018.",
    "G. Jocher, J. Qiu, A. Chaurasia, Ultralytics YOLO (phần mềm), https://github.com/ultralytics/ultralytics; tài liệu YOLO11: https://docs.ultralytics.com/models/yolo11/",
    "C.-Y. Wang, I.-H. Yeh, H.-Y. M. Liao, \"YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information\", ECCV 2024.",
    "A. Wang et al., \"YOLOv10: Real-Time End-to-End Object Detection\", NeurIPS 2024.",
    "Y. Zhao et al., \"DETRs Beat YOLOs on Real-time Object Detection\", CVPR 2024.",
    "Ultralytics, YOLO26 Documentation, https://docs.ultralytics.com/models/yolo26/",
    "T.-Y. Lin et al., \"Microsoft COCO: Common Objects in Context\", ECCV 2014.",
    "M. Everingham et al., \"The PASCAL Visual Object Classes (VOC) Challenge\", IJCV, 88(2), 2010.",
    "Roboflow, https://roboflow.com (công cụ gán nhãn và quản lý dữ liệu).",
    "A. Bochkovskiy, C.-Y. Wang, H.-Y. M. Liao, \"YOLOv4: Optimal Speed and Accuracy of Object Detection\", arXiv:2004.10934, 2020.",
    "H. Zhang, M. Cisse, Y. N. Dauphin, D. Lopez-Paz, \"mixup: Beyond Empirical Risk Minimization\", ICLR 2018.",
    "I. Loshchilov, F. Hutter, \"Decoupled Weight Decay Regularization\", ICLR 2019.",
    "A. Abid et al., \"Gradio: Hassle-Free Sharing and Testing of ML Models in the Wild\", arXiv:1906.02569, 2019.",
    "R. Geirhos et al., \"Shortcut learning in deep neural networks\", Nature Machine Intelligence, 2(11), 2020.",
    "D. Dwibedi, I. Misra, M. Hebert, \"Cut, Paste and Learn: Surprisingly Easy Synthesis for Instance Detection\", ICCV 2017.",
    "G. Ghiasi et al., \"Simple Copy-Paste is a Strong Data Augmentation Method for Instance Segmentation\", CVPR 2021.",
    "S. Ramírez, FastAPI (phần mềm), https://fastapi.tiangolo.com",
    "PostgreSQL Global Development Group, PostgreSQL 16 Documentation, https://www.postgresql.org/docs/16/",
    "Telegram, Telegram Bot API, https://core.telegram.org/bots/api",
    "Y. Zhang et al., \"ByteTrack: Multi-Object Tracking by Associating Every Detection Box\", ECCV 2022.",
]
for i, r in enumerate(REFS, 1):
    p = doc.add_paragraph(f"[{i}] {r}")
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.9)
    p.paragraph_format.space_after = Pt(3)

H1("Phân công công việc")
TABLE(["Thành viên", "Thu thập, gán nhãn", "Huấn luyện, thực nghiệm", "Phân tích kết quả", "App demo",
       "Hệ thống cảnh báo", "Viết báo cáo"],
      [["[ĐIỀN]"] + [""] * 6, ["[ĐIỀN]"] + [""] * 6, ["[ĐIỀN]"] + [""] * 6],
      "Phân công công việc (đánh dấu x vào phần phụ trách)", widths=[3.0, 2.0, 2.2, 2.0, 1.6, 2.0, 1.8], font=10)

H1("Phụ lục")
H2("A. Hướng dẫn chạy")
B("Cài đặt (một lần trên mỗi máy): chạy setup_env.bat trong thư mục gốc của dự án. Script tạo môi trường ảo .venv, cài PyTorch "
  "bản CUDA 12.8 và các thư viện trong requirements.txt. Máy không có GPU NVIDIA vẫn chạy được trên CPU nhưng chậm hơn.")
B("Mở ứng dụng demo: chạy run_app.bat, sau đó mở http://127.0.0.1:7860 trên trình duyệt. Lệnh tương đương: "
  ".venv\\Scripts\\python app\\gradio_app.py --weights models\\best.pt --imgsz 960")
B("Chạy lại thực nghiệm trên máy: notebooks/BTL_thuc_nghiem_local.ipynb (5 cấu hình, phân tích lỗi, thí nghiệm rò rỉ) và "
  "notebooks/BTL_benchmark_local.ipynb (benchmark). Các bản *_executed.ipynb là bản đã chạy, giữ nguyên toàn bộ kết quả.")
B("Lặp lại 5 cấu hình với seed 1 và 2: .venv\\Scripts\\python scripts\\run_seeds.py (khoảng 50 phút). Dữ liệu gốc nằm ở "
  "data/PAKODQ_FNB.v4i.yolo26.zip; các notebook tự giải nén và chia tập theo phòng.")
B("Chạy trên Google Colab: dùng notebooks/BTL_thuc_nghiem.ipynb và notebooks/BTL_benchmark.ipynb, làm theo README.md.")
B("Thí nghiệm làm giàu dữ liệu (mục 5.7): .venv\\Scripts\\python scripts\\enrich_dataset.py tạo 3 biến thể tập train "
  "trong data/dataset_enriched_<biến thể>/; sau đó .venv\\Scripts\\python scripts\\run_enriched.py huấn luyện 21 lần "
  "và đánh giá (khoảng 4 giờ trên RTX 5060 Laptop). Kết quả nằm trong outputs/enriched_*.csv.")
B("Hệ thống cảnh báo (chương 6): cài Docker Desktop, sao chép .env.example thành .env và điền token, chat_id của bot "
  "Telegram, rồi chạy run_server.bat (bật PostgreSQL, nạp lịch giả lập lần đầu, chạy server ở cổng 8000). Muốn truy "
  "cập qua Internet thì chạy thêm run_tunnel.bat. Hướng dẫn chi tiết, cách build và cài ứng dụng Android, và danh sách "
  "kiểm tra khi chạy thử nằm trong app/server/README.md.")
H2("B. Liên kết mã nguồn")
P("https://github.com/Wangamrt/Classroom-device-state-yolo")
H2("C. Cấu hình đầy đủ và kết quả bổ sung")
P("Cấu hình đầy đủ của từng lần huấn luyện nằm trong outputs/runs/<cấu hình>/args.yaml. Đường cong Precision–Recall, "
  "F1 và ma trận nhầm lẫn của từng cấu hình trên tập test nằm trong outputs/test_eval/<cấu hình>/.")
FIGURE(OUT / "test_eval" / "E3_yolo26s_960" / "BoxPR_curve.png", "Đường cong Precision–Recall của E3 trên tập test", 13)
FIGURE(OUT / "test_eval" / "E3_yolo26s_960" / "BoxF1_curve.png", "Đường cong F1 theo ngưỡng độ tin cậy của E3 trên tập test", 13)

doc.save(DST)
print("Đã ghi", DST)
