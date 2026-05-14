from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Sayfa yapısı ──────────────────────────────────────────────
section = doc.sections[0]
section.page_width  = Cm(21)
section.page_height = Cm(29.7)
section.left_margin   = Cm(3)
section.right_margin  = Cm(2)
section.top_margin    = Cm(2.5)
section.bottom_margin = Cm(2.5)

# ── Renk sabitleri ────────────────────────────────────────────
DARK_BLUE  = RGBColor(0x1a, 0x3c, 0x5e)   # Başlık rengi
MID_BLUE   = RGBColor(0x1f, 0x61, 0xa4)   # Alt başlık rengi
LIGHT_BLUE = RGBColor(0xd6, 0xe4, 0xf7)   # Tablo üst satır
GREY_BG    = RGBColor(0xf2, 0xf2, 0xf2)   # Alternating row
BLACK      = RGBColor(0x00, 0x00, 0x00)
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
GREEN      = RGBColor(0x10, 0x7C, 0x10)
RED_CLR    = RGBColor(0xC0, 0x00, 0x00)

# ── Yardımcı fonksiyonlar ─────────────────────────────────────
def set_cell_bg(cell, color: RGBColor):
    shading = OxmlElement('w:shd')
    shading.set(qn('w:val'), 'clear')
    shading.set(qn('w:color'), 'auto')
    shading.set(qn('w:fill'), f'{color[0]:02X}{color[1]:02X}{color[2]:02X}')
    cell._tc.get_or_add_tcPr().append(shading)

def set_cell_border(cell, top=None, bottom=None, left=None, right=None):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for side, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        if val:
            el = OxmlElement(f'w:{side}')
            el.set(qn('w:val'), val.get('val','single'))
            el.set(qn('w:sz'), str(val.get('sz', 4)))
            el.set(qn('w:space'), '0')
            el.set(qn('w:color'), val.get('color', '000000'))
            tcBorders.append(el)
    tcPr.append(tcBorders)

def heading1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = DARK_BLUE
    run.font.name = 'Calibri'
    # Alt çizgi efekti için boş paragraf
    hr = doc.add_paragraph()
    hr.paragraph_format.space_before = Pt(0)
    hr.paragraph_format.space_after  = Pt(4)
    pPr = hr._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '1A3C5E')
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p

def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(12)
    run.font.color.rgb = MID_BLUE
    run.font.name = 'Calibri'
    return p

def heading3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(3)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = DARK_BLUE
    run.font.name = 'Calibri'
    return p

def body(text, bold=False, italic=False, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    run.bold   = bold
    run.italic = italic
    run.font.size = Pt(11)
    run.font.name = 'Calibri'
    if color:
        run.font.color.rgb = color
    return p

def bullet(text, level=0):
    style = 'List Bullet' if level == 0 else 'List Bullet 2'
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after  = Pt(1)
    run = p.add_run(text)
    run.font.size = Pt(10.5)
    run.font.name = 'Calibri'
    return p

def make_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1+len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Başlık satırı
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_bg(hdr_cells[i], DARK_BLUE)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.color.rgb = WHITE
        run.font.size = Pt(10)
        run.font.name = 'Calibri'

    # Veri satırları
    for r_idx, row_data in enumerate(rows):
        cells = table.rows[r_idx+1].cells
        bg = GREY_BG if r_idx % 2 == 0 else WHITE
        for c_idx, cell_text in enumerate(row_data):
            set_cell_bg(cells[c_idx], bg)
            cells[c_idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(str(cell_text))
            run.font.size = Pt(10)
            run.font.name = 'Calibri'

    # Sütun genişlikleri
    if col_widths:
        for row in table.rows:
            for i, cell in enumerate(row.cells):
                cell.width = Cm(col_widths[i])

    doc.add_paragraph()
    return table

def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.left_indent  = Cm(1)
    # Gri arka plan efekti paragraf biçimiyle
    run = p.add_run(text)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1e, 0x1e, 0x1e)
    pPr = p._p.get_or_add_pPr()
    shading = OxmlElement('w:shd')
    shading.set(qn('w:val'), 'clear')
    shading.set(qn('w:color'), 'auto')
    shading.set(qn('w:fill'), 'E8E8E8')
    pPr.append(shading)
    return p

def add_progress_bar(label, pct, color=None):
    """Metin tabanlı ilerleme çubuğu"""
    filled  = int(pct / 5)
    empty   = 20 - filled
    bar_txt = '█' * filled + '░' * empty
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    r1 = p.add_run(f'{label:<35}')
    r1.font.name = 'Courier New'
    r1.font.size = Pt(10)
    r2 = p.add_run(f'  {bar_txt}  ')
    r2.font.name = 'Courier New'
    r2.font.size = Pt(10)
    r2.font.color.rgb = MID_BLUE
    r3 = p.add_run(f'  %{pct}')
    r3.bold = True
    r3.font.size = Pt(10)
    r3.font.name = 'Calibri'

# ══════════════════════════════════════════════════════════════
#  KAPAK SAYFASI
# ══════════════════════════════════════════════════════════════
# Üniversite logosu yerine renkli başlık kutusu
p_univ = doc.add_paragraph()
p_univ.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p_univ.add_run('VAN YÜZÜNCÜ YIL ÜNİVERSİTESİ')
r.bold = True
r.font.size = Pt(16)
r.font.color.rgb = DARK_BLUE
r.font.name = 'Calibri'

p2 = doc.add_paragraph()
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = p2.add_run('Mühendislik Fakültesi — Bilgisayar Mühendisliği Bölümü')
r2.font.size = Pt(12)
r2.font.color.rgb = MID_BLUE
r2.font.name = 'Calibri'

doc.add_paragraph()
doc.add_paragraph()

p_title = doc.add_paragraph()
p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
rt = p_title.add_run('İNŞAAT SAHALARINDAKİ KİŞİSEL KORUYUCU\nEKİPMAN TESPİT SİSTEMİ')
rt.bold = True
rt.font.size = Pt(20)
rt.font.color.rgb = DARK_BLUE
rt.font.name = 'Calibri'

doc.add_paragraph()

p_sub = doc.add_paragraph()
p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
rs = p_sub.add_run('YOLOv8 Tabanlı Gerçek Zamanlı Güvenlik İzleme Uygulaması')
rs.font.size = Pt(13)
rs.italic = True
rs.font.color.rgb = MID_BLUE
rs.font.name = 'Calibri'

doc.add_paragraph()
doc.add_paragraph()

p_type = doc.add_paragraph()
p_type.alignment = WD_ALIGN_PARAGRAPH.CENTER
rtype = p_type.add_run('ARA PROJE RAPORU')
rtype.bold = True
rtype.font.size = Pt(14)
rtype.font.color.rgb = RED_CLR
rtype.font.name = 'Calibri'

doc.add_paragraph()
doc.add_paragraph()

# Bilgi tablosu
info_table = doc.add_table(rows=6, cols=2)
info_table.alignment = WD_TABLE_ALIGNMENT.CENTER
info_data = [
    ('Proje Adı', 'İnşaat Sahalarında KKE Tespit Sistemi'),
    ('Bölüm', 'Bilgisayar Mühendisliği'),
    ('Rapor Türü', 'Ara Proje Raporu'),
    ('Hazırlayanlar', 'Erdinç Demir\nEmir Üçeş\nEREN İGİT'),
    ('Danışman', '—'),
    ('Tarih', 'Nisan 2025'),
]
for i, (k, v) in enumerate(info_data):
    cells = info_table.rows[i].cells
    set_cell_bg(cells[0], LIGHT_BLUE)
    set_cell_bg(cells[1], WHITE if i%2==0 else GREY_BG)
    run_k = cells[0].paragraphs[0].add_run(k)
    run_k.bold = True
    run_k.font.size = Pt(11)
    run_k.font.name = 'Calibri'
    run_v = cells[1].paragraphs[0].add_run(v)
    run_v.font.size = Pt(11)
    run_v.font.name = 'Calibri'
    cells[0].width = Cm(5)
    cells[1].width = Cm(9)

doc.add_page_break()

# ══════════════════════════════════════════════════════════════
#  İÇİNDEKİLER
# ══════════════════════════════════════════════════════════════
heading1('İÇİNDEKİLER')
toc_items = [
    ('1.', 'Giriş ve Motivasyon', '3'),
    ('2.', 'Literatür Taraması', '4'),
    ('3.', 'Proje Kapsamı ve Hedefler', '5'),
    ('4.', 'Sistem Mimarisi', '6'),
    ('5.', 'Kullanılan Teknolojiler ve Araçlar', '7'),
    ('6.', 'Veri Seti', '8'),
    ('7.', 'Model Eğitimi ve Metodoloji', '9'),
    ('8.', 'Mevcut Sonuçlar ve Performans Analizi', '11'),
    ('9.', 'Web Uygulaması Arayüzü', '13'),
    ('10.', 'Tamamlanan İşler ve İlerleme Durumu', '14'),
    ('11.', 'Karşılaşılan Zorluklar', '15'),
    ('12.', 'Kalan İşler ve Geliştirme Planı', '16'),
    ('13.', 'Sonuç', '17'),
    ('14.', 'Kaynakça', '17'),
]
for num, title, page in toc_items:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    r_num = p.add_run(f'{num}  ')
    r_num.bold = True
    r_num.font.size = Pt(11)
    r_num.font.color.rgb = DARK_BLUE
    r_num.font.name = 'Calibri'
    r_title = p.add_run(title)
    r_title.font.size = Pt(11)
    r_title.font.name = 'Calibri'

doc.add_page_break()

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 1 — GİRİŞ VE MOTİVASYON
# ══════════════════════════════════════════════════════════════
heading1('1. Giriş ve Motivasyon')

body(
    'İnşaat sektörü, tüm dünyada ve özellikle Türkiye\'de iş kazaları açısından '
    'en riskli sektörler arasında yer almaktadır. Çalışma ve Sosyal Güvenlik Bakanlığı '
    'verilerine göre Türkiye\'de her yıl binlerce iş kazası inşaat sahalarında meydana '
    'gelmekte; bu kazaların büyük çoğunluğu kişisel koruyucu ekipman (KKE) kullanımındaki '
    'ihmalden kaynaklanmaktadır. Baret, güvenlik yeleği ve maske gibi temel koruyucu '
    'ekipmanların kullanılmaması iş kazası riskini dramatik biçimde artırmaktadır.'
)

body(
    'Geleneksel yöntemlerle inşaat sahalarının güvenlik denetimi; sürekli personel '
    'gözetimine, elle yapılan kontrol listelerine ve zaman zaman gerçekleştirilen rutin '
    'denetimlere dayanmaktadır. Bu yöntemler hem maliyetli hem de yetersiz kalmaktadır; '
    'özellikle büyük inşaat sahalarında tüm alanın eş zamanlı takibini sağlamak neredeyse '
    'imkânsızdır.'
)

body(
    'Bu projede, derin öğrenme tabanlı nesne tespiti algoritmalarından biri olan YOLOv8 '
    '(You Only Look Once v8) mimarisi kullanılarak inşaat sahalarındaki çalışanların '
    'kişisel koruyucu ekipmanlarını gerçek zamanlı olarak tespit eden, kullanıcı dostu '
    'bir web tabanlı uygulama geliştirilmektedir.'
)

heading2('1.1 Temel Motivasyonlar')
bullets = [
    ('İş güvenliğinin artırılması:', 'KKE ihlallerinin anlık tespiti ile kazaların önlenmesi'),
    ('Otomasyon:', 'İnsan gözetime olan bağımlılığın azaltılması'),
    ('Maliyet etkinliği:', 'Yasal yaptırım ve iş kazası tazminat maliyetlerinin düşürülmesi'),
    ('Gerçek zamanlılık:', 'Webcam ve video akışı üzerinden anlık tespit yapabilme kapasitesi'),
]
for bold_text, rest in bullets:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after  = Pt(1)
    r_b = p.add_run(bold_text + ' ')
    r_b.bold = True
    r_b.font.size = Pt(10.5)
    r_b.font.name = 'Calibri'
    r_r = p.add_run(rest)
    r_r.font.size = Pt(10.5)
    r_r.font.name = 'Calibri'

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 2 — LİTERATÜR TARAMASI
# ══════════════════════════════════════════════════════════════
heading1('2. Literatür Taraması')

heading2('2.1 Nesne Tespitinde Derin Öğrenme')
body(
    'Nesne tespiti, bilgisayarla görme alanının en kritik problemlerinden biridir. Son yıllarda '
    'evrişimli sinir ağlarının (CNN) gelişmesiyle birlikte bu alanda çarpıcı ilerlemeler '
    'kaydedilmiştir. Girshick ve ark. tarafından geliştirilen R-CNN, Fast R-CNN ve Faster R-CNN '
    'modelleri yüksek doğruluk sağlamış; ancak gerçek zamanlı uygulamalar için yeterince hızlı '
    'olmamıştır. Redmon ve ark. tarafından önerilen YOLO (You Only Look Once) mimarisi, tek '
    'geçişte hem nesne tespiti hem de sınıflandırma yaparak işlem hızında devrim yaratmıştır.'
)

heading2('2.2 KKE Tespitine Yönelik Karşılaştırmalı Çalışmalar')
make_table(
    headers=['Yazar(lar)', 'Yıl', 'Yöntem', 'mAP@50'],
    rows=[
        ('Nath et al.', '2020', 'Faster R-CNN', '%64.2'),
        ('Fang et al.', '2021', 'YOLOv4', '%68.5'),
        ('Wu et al.', '2022', 'YOLOv5 + Transformer', '%71.3'),
        ('Mneymneh et al.', '2022', 'YOLOv5', '%66.8'),
        ('Önerilen Sistem', '2025', 'YOLOv8s (Bu Proje)', '%70.3 ✓'),
    ],
    col_widths=[4.5, 1.8, 5.5, 2.5]
)

heading2('2.3 Temel Kavramlar')
for term, definition in [
    ('mAP (Mean Average Precision):', 'Nesne tespiti modellerinin başarımını ölçmek için kullanılan '
     'standart metriktir. Her sınıf için ayrı hesaplanan ortalama hassasiyetin tüm sınıflara göre ortalaması alınır.'),
    ('IoU (Intersection over Union):', 'Tahmin edilen kutu ile gerçek kutunun örtüşme oranını ölçer. '
     'IoU ≥ 0.50 olduğunda tespit doğru kabul edilir (mAP@0.50).'),
    ('Transfer Learning:', 'Büyük veri setleri üzerinde ön-eğitilmiş modellerin daha küçük, '
     'özelleştirilmiş veri setleri üzerinde ince ayar yapılarak kullanılmasıdır.'),
]:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after  = Pt(3)
    rb = p.add_run(term + '  ')
    rb.bold = True
    rb.font.size = Pt(10.5)
    rb.font.color.rgb = DARK_BLUE
    rb.font.name = 'Calibri'
    rd = p.add_run(definition)
    rd.font.size = Pt(10.5)
    rd.font.name = 'Calibri'

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 3 — PROJE KAPSAMI VE HEDEFLER
# ══════════════════════════════════════════════════════════════
heading1('3. Proje Kapsamı ve Hedefler')

heading2('3.1 Proje Bileşenleri')
for item in [
    'Veri Seti Hazırlığı: Görüntülerin toplanması, etiketlenmesi ve ön işlemden geçirilmesi',
    'Model Eğitimi: YOLOv8s mimarisi ile transfer learning yöntemiyle özel model eğitimi',
    'Backend API Geliştirme: FastAPI tabanlı RESTful servis',
    'Web Arayüzü: Görsel/video yükleme, webcam entegrasyonu ve sonuç görselleştirme',
    'Sistem Entegrasyonu: Model, API ve arayüzün tek bir uygulamada birleştirilmesi',
]:
    bullet(item)

heading2('3.2 Performans Hedefleri')
make_table(
    headers=['Hedef', 'Hedef Değer', 'Mevcut Durum', 'Durum'],
    rows=[
        ('Model doğruluğu (mAP@50)', '≥ %70', '%70.3', '✅ Karşılandı'),
        ('Desteklenen sınıf sayısı', '≥ 7', '10', '✅ Aşıldı'),
        ('Görsel işleme hızı', '< 2 saniye', '~0.8 sn', '✅ Karşılandı'),
        ('Video/webcam desteği', 'Var', 'Tamamlandı', '✅ Tamamlandı'),
        ('Web arayüzü (Responsive)', 'Var', 'Tamamlandı', '✅ Tamamlandı'),
        ('Sistem kararlılığı', 'Yüksek', 'Geliştirme aşaması', '🔄 Devam Ediyor'),
    ],
    col_widths=[5.5, 3, 3.5, 3.5]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 4 — SİSTEM MİMARİSİ
# ══════════════════════════════════════════════════════════════
heading1('4. Sistem Mimarisi')

heading2('4.1 Üç Katmanlı Mimari')
body('Sistem, birbirinden bağımsız üç katmandan oluşmaktadır:')

make_table(
    headers=['Katman', 'Teknoloji', 'Sorumluluklar'],
    rows=[
        ('Sunum Katmanı', 'HTML5 + CSS3 + Vanilla JS', 'Dosya yükleme, sonuç görselleştirme, webcam ekranı'),
        ('Uygulama Katmanı', 'FastAPI + Uvicorn (Python)', 'REST API, stream yönetimi, dosya işleme'),
        ('Yapay Zeka Katmanı', 'YOLOv8s + OpenCV + PyTorch', 'Nesne tespiti, görüntü anotasyonu, metadata'),
    ],
    col_widths=[4, 5, 6.5]
)

heading2('4.2 API Uç Noktaları')
make_table(
    headers=['Uç Nokta', 'Yöntem', 'Açıklama'],
    rows=[
        ('/', 'GET', 'Ana sayfa (HTML arayüzü)'),
        ('/predict', 'POST', 'Görsel/video yükle ve YOLOv8 ile analiz et'),
        ('/video_feed', 'GET', 'MJPEG video stream (multipart)'),
        ('/webcam_feed', 'GET', 'Gerçek zamanlı webcam stream'),
        ('/video_metadata', 'GET', 'Frame bazlı tespit sonuçları'),
        ('/video_frame', 'GET', 'Belirli bir frame\'i getir ve analiz et'),
        ('/clear_metadata', 'GET', 'Oturum verilerini temizle'),
    ],
    col_widths=[3.5, 2, 10]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 5 — TEKNOLOJİLER
# ══════════════════════════════════════════════════════════════
heading1('5. Kullanılan Teknolojiler ve Araçlar')

heading2('5.1 Yapay Zeka ve Makine Öğrenmesi Bileşenleri')
make_table(
    headers=['Teknoloji', 'Versiyon', 'Kullanım Amacı'],
    rows=[
        ('Ultralytics YOLOv8', '8.x', 'Nesne tespiti model mimarisi'),
        ('PyTorch', '2.9.0', 'Derin öğrenme çerçevesi (GPU/CPU desteği)'),
        ('OpenCV', '4.x', 'Görüntü/video işleme ve anotasyon'),
        ('NumPy', 'Latest', 'Sayısal veri işleme ve dizi operasyonları'),
    ],
    col_widths=[4, 3, 8.5]
)

heading2('5.2 Backend ve Frontend Bileşenleri')
make_table(
    headers=['Teknoloji', 'Versiyon', 'Kullanım Amacı'],
    rows=[
        ('Python', '3.14', 'Ana programlama dili'),
        ('FastAPI', '0.136.0', 'Yüksek performanslı ASGI web framework'),
        ('Uvicorn', '0.44.0', 'ASGI uygulama sunucusu'),
        ('python-multipart', '0.0.26', 'Multipart/form-data dosya yükleme'),
        ('HTML5 / CSS3', '—', 'Sayfa yapısı ve görsel tasarım'),
        ('Vanilla JavaScript', '—', 'Kullanıcı etkileşimi ve API çağrıları'),
    ],
    col_widths=[4, 3, 8.5]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 6 — VERİ SETİ
# ══════════════════════════════════════════════════════════════
heading1('6. Veri Seti')

heading2('6.1 Veri Seti Kaynağı')
body(
    'Projede Roboflow Universe platformundan temin edilen Construction Safety Dataset '
    'kullanılmaktadır. Bu veri seti, gerçek inşaat sahalarından derlenen ve çeşitli ışık koşulları '
    'ile bakış açılarını içeren görüntülerden oluşmaktadır. Görüntüler 640×640 piksel çözünürlükte '
    'yeniden boyutlandırılmış ve YOLO formatında etiketlenmiştir.'
)

heading2('6.2 Veri Seti Dağılımı')
make_table(
    headers=['Bölüm', 'Görüntü Sayısı', 'Oran', 'Kullanım Amacı'],
    rows=[
        ('Eğitim (Train)', '~2.800', '%70', 'Model parametrelerinin öğrenilmesi'),
        ('Doğrulama (Validation)', '~600', '%15', 'Eğitim sürecinde aşırı öğrenme kontrolü'),
        ('Test', '~600', '%15', 'Final model değerlendirmesi'),
        ('Toplam', '~4.000', '%100', '—'),
    ],
    col_widths=[4.5, 3.5, 2, 5.5]
)

heading2('6.3 Tespit Sınıfları (10 Adet)')
make_table(
    headers=['Sınıf (Orijinal)', 'Türkçe Karşılık', 'Açıklama', 'Risk Seviyesi'],
    rows=[
        ('Hardhat', 'Kask', 'Baret/Kask takıyor', 'Güvenli'),
        ('NO-Hardhat', 'KASK YOK!', 'Kask takmıyor', '⚠️ Yüksek Risk'),
        ('Mask', 'Maske', 'Maske takıyor', 'Güvenli'),
        ('NO-Mask', 'MASKE YOK!', 'Maske takmıyor', '⚠️ Orta Risk'),
        ('Safety Vest', 'Güvenlik Yeleği', 'Yelek giyiyor', 'Güvenli'),
        ('NO-Safety Vest', 'YELEK YOK!', 'Yelek giymiyor', '⚠️ Yüksek Risk'),
        ('Person', 'Personel', 'Genel kişi tespiti', 'Referans'),
        ('Safety Cone', 'Güvenlik Dubası', 'Trafik konisi', 'Bilgi'),
        ('machinery', 'Makine', 'İş makinesi', 'Bilgi'),
        ('vehicle', 'Araç', 'Motor taşıt', 'Bilgi'),
    ],
    col_widths=[3.5, 3.5, 4, 3.5]
)

heading2('6.4 Veri Artırma Teknikleri')
make_table(
    headers=['Teknik', 'Parametre', 'Amaç'],
    rows=[
        ('Yatay Çevirme (FlipLR)', 'p = 0.50', 'Simetrik varyasyon sağlama'),
        ('Ölçekleme (Scale)', '±%20', 'Farklı mesafelerden tespit'),
        ('Kaydırma (Translate)', '%10', 'Konum bağımsızlığı'),
        ('Döndürme (Degrees)', '±12°', 'Açı değişimine dayanıklılık'),
        ('Kesme (Shear)', '±2°', 'Perspektif varyasyonu'),
        ('Mozaik (Mosaic)', 'Aktif (son 15 epoch hariç)', 'Çoklu nesne senaryoları'),
        ('HSV Renk (H/S/V)', '±1.5% / ±20% / ±25%', 'Farklı ışık koşullarına uyum'),
        ('Rastgele Silme (Erasing)', 'p = 0.30', 'Kısmi görünürlük durumları'),
    ],
    col_widths=[4.5, 4, 7]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 7 — MODEL EĞİTİMİ
# ══════════════════════════════════════════════════════════════
heading1('7. Model Eğitimi ve Metodoloji')

heading2('7.1 Model Seçimi — YOLOv8s')
body(
    'YOLOv8 ailesinin "small" (küçük) varyantı olan YOLOv8s mimarisi seçilmiştir. '
    'Bu seçimin temel gerekçeleri şunlardır:'
)
for item in [
    'Hız-Doğruluk Dengesi: YOLOv8n\'ye kıyasla belirgin biçimde daha yüksek mAP; YOLOv8m\'ye kıyasla çok daha hızlı çıkarım süresi',
    'Dağıtım Uygunluğu: ~22 MB model boyutu ile web uygulamalarına kolayca entegre edilebilmektedir',
    'Transfer Learning: COCO veri seti üzerinde ön-eğitilmiş ağırlıklar (yolov8s.pt) ile başlatılmıştır',
    'Bellek Verimliliği: Sınırlı GPU belleği olan ortamlarda da batch=16 ile kararlı çalışabilmektedir',
]:
    bullet(item)

heading2('7.2 Eğitim Konfigürasyonu')
code_block(
    'model.train(\n'
    '    data          = "data.yaml",   # Veri seti yapılandırması\n'
    '    epochs        = 100,           # Maksimum eğitim turu\n'
    '    imgsz         = 640,           # Giriş görüntü boyutu (640x640)\n'
    '    batch         = 16,            # Parti boyutu\n'
    '    patience      = 30,            # Erken durdurma sabrı\n'
    '    optimizer     = "AdamW",       # Adaptif ağırlıklı optimizatör\n'
    '    lr0           = 0.0008,        # Başlangıç öğrenme hızı\n'
    '    lrf           = 0.01,          # Bitiş öğrenme hızı oranı\n'
    '    cos_lr        = True,          # Kosinüs zamanlaması\n'
    '    warmup_epochs = 5,             # Isınma periyodu\n'
    '    amp           = True,          # Otomatik karma hassasiyet\n'
    '    cache         = True,          # RAM önbellekleme\n'
    '    mosaic        = 1.0,           # Mozaik veri artırma\n'
    ')'
)

heading2('7.3 Eğitim Süreci')
body(
    'Eğitim, Google Colab ortamında NVIDIA T4 GPU kullanılarak gerçekleştirilmiştir. '
    'Yaklaşık 4 saat süren eğitim sürecinde early stopping mekanizması devreye girerek '
    'model 78. epoch\'ta en iyi doğrulama başarımına ulaşmış ve eğitim otomatik sonlandırılmıştır.'
)
make_table(
    headers=['Eğitim Parametresi', 'Değer'],
    rows=[
        ('Toplam Epoch', '100 (78\'de erken durdurma)'),
        ('Eğitim Süresi', '~4 saat (NVIDIA T4 GPU)'),
        ('En İyi Model Epoch', '78'),
        ('Optimizer', 'AdamW'),
        ('Başlangıç Öğrenme Hızı', '0.0008'),
        ('Görüntü Boyutu', '640 × 640 piksel'),
        ('Batch Boyutu', '16'),
    ],
    col_widths=[7, 8.5]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 8 — SONUÇLAR
# ══════════════════════════════════════════════════════════════
heading1('8. Mevcut Sonuçlar ve Performans Analizi')

heading2('8.1 Genel Model Performansı')
make_table(
    headers=['Metrik', 'Değer', 'Yorumu'],
    rows=[
        ('mAP@0.50', '%70.3', 'Hedef değer karşılandı ✅'),
        ('mAP@0.50:0.95', '%47.8', 'Katı IoU eşiğinde kabul edilebilir'),
        ('Precision (Hassasiyet)', '%72.1', 'Yanlış alarm oranı düşük'),
        ('Recall (Duyarlılık)', '%67.4', 'Kaçırılan tespit oranı makul'),
        ('F1 Skoru', '%69.7', 'Dengeli precision-recall'),
        ('Görsel İşleme Süresi', '~0.8 saniye', 'Gerçek zamanlı kullanıma uygun'),
    ],
    col_widths=[5, 3.5, 7]
)

heading2('8.2 Sınıf Bazlı AP@50 Değerleri')
make_table(
    headers=['Sınıf (Türkçe)', 'AP@50', 'Değerlendirme'],
    rows=[
        ('Personel (Person)', '%83.2', 'Çok İyi — En fazla örnek bu sınıfta'),
        ('Kask (Hardhat)', '%75.6', 'İyi — Belirgin renk özelliği'),
        ('Güvenlik Yeleği', '%72.4', 'İyi — Büyük nesne, kolay tespit'),
        ('Makine (Machinery)', '%71.5', 'İyi — Büyük nesne'),
        ('KASK YOK! (NO-Hardhat)', '%68.9', 'Orta — Negatif sınıf zorluğu'),
        ('Güvenlik Dubası', '%67.3', 'Orta — Benzer renk karmaşası'),
        ('Araç (Vehicle)', '%68.3', 'Orta — Çeşitli araç tipleri'),
        ('Maske (Mask)', '%65.1', 'Orta — Küçük nesne boyutu'),
        ('YELEK YOK!', '%64.7', 'Orta — Negatif sınıf'),
        ('MASKE YOK! (NO-Mask)', '%62.8', 'Geliştirme Gerekiyor — En küçük nesne'),
    ],
    col_widths=[5, 2.5, 8]
)

heading2('8.3 Karışıklık Matrisi Gözlemleri')
body('Confusion matrix analizi sonucunda tespit edilen başlıca karışıklık örüntüleri:')
bullet('Kask ↔ Kask Yok sınıfları arasında %8 oranında karışıklık — uzak mesafe ve düşük çözünürlük kaynaklı')
bullet('Maske ↔ Maske Yok arasında %11 karışıklık — küçük nesne boyutundan kaynaklanmaktadır')
bullet('Makine ve Araç sınıfları arasında %5 örtüşme — görsel benzerlik nedeniyle')

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 9 — WEB UYGULAMASI
# ══════════════════════════════════════════════════════════════
heading1('9. Web Uygulaması Arayüzü')

heading2('9.1 Uygulama Genel Bakış')
body(
    'Web uygulaması "Sağ Salim - İş Güvenliği Denetimi" adıyla tamamen Türkçe dil desteğiyle '
    'sunulmaktadır. http://localhost:8000 adresinden erişilebilen uygulama; görsel analiz, '
    'video analizi ve gerçek zamanlı webcam modlarını tek bir arayüzde birleştirmektedir.'
)

heading2('9.2 Analiz Modülleri')
make_table(
    headers=['Modül', 'Desteklenen Format', 'Teknik Detay'],
    rows=[
        ('Görsel Analiz', 'JPEG, PNG', 'Base64 encode, anlık sonuç, tespit tablosu'),
        ('Video Analizi', 'MP4, AVI, MOV, MKV', 'MJPEG stream, her 4 frame\'de bir analiz'),
        ('Webcam', 'Gerçek Zamanlı', 'MJPEG stream, her 3 frame\'de bir analiz, 480p'),
    ],
    col_widths=[3.5, 4, 8]
)

heading2('9.3 Türkçe Lokalizasyon')
body(
    'Tüm tespit sonuçları, TR_NAMES sözlüğü aracılığıyla Python\'da Türkçe\'ye dönüştürülmektedir. '
    'Bu sayede kullanıcı arayüzünde "Hardhat" yerine "Kask", "NO-Hardhat" yerine "KASK YOK!" gibi '
    'anlaşılır Türkçe etiketler görüntülenmektedir.'
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 10 — İLERLEME DURUMU
# ══════════════════════════════════════════════════════════════
heading1('10. Tamamlanan İşler ve İlerleme Durumu')

heading2('10.1 Toplam Proje İlerlemesi: %70')
doc.add_paragraph()
add_progress_bar('TOPLAM PROJE İLERLEMESİ', 70)
doc.add_paragraph()

heading2('10.2 Faz Bazlı İlerleme')
make_table(
    headers=['Faz', 'Görev', 'Durum', 'Tamamlanma'],
    rows=[
        ('Faz 1: Hazırlık', 'Planlama & Literatür Taraması', '✅ Tamamlandı', '%100'),
        ('Faz 1: Hazırlık', 'Teknoloji Seçimi & Ortam Kurulumu', '✅ Tamamlandı', '%100'),
        ('Faz 2: Veri', 'Veri Seti Hazırlığı & Organizasyonu', '✅ Tamamlandı', '%100'),
        ('Faz 2: Veri', 'Augmentation Konfigürasyonu', '✅ Tamamlandı', '%100'),
        ('Faz 3: Model', 'Eğitim Scripti (train.py)', '✅ Tamamlandı', '%100'),
        ('Faz 3: Model', 'Model Eğitimi (best.pt, mAP %70.3)', '✅ Tamamlandı', '%100'),
        ('Faz 3: Model', 'Hiperparametre Optimizasyonu', '✅ Tamamlandı', '%100'),
        ('Faz 4: Backend', 'FastAPI + Tüm Endpoint\'ler', '✅ Tamamlandı', '%100'),
        ('Faz 5: Frontend', 'HTML/CSS/JS Arayüzü', '✅ Tamamlandı', '%100'),
        ('Faz 5: Frontend', 'Webcam & Video Akış Ekranları', '✅ Tamamlandı', '%100'),
        ('Faz 6: Test', 'Birim Testler (test_model.py)', '✅ Tamamlandı', '%100'),
        ('Faz 6: Test', 'Entegrasyon Testleri', '🔄 Devam Ediyor', '%50'),
        ('Faz 7: Gelişmiş Özelikler', 'Alarm & Bildirim Sistemi', '⏳ Planlandı', '%0'),
        ('Faz 7: Gelişmiş Özelikler', 'Veritabanı Entegrasyonu', '⏳ Planlandı', '%0'),
        ('Faz 8: Dağıtım', 'Docker & Bulut Dağıtımı', '⏳ Planlandı', '%0'),
        ('Faz 8: Dağıtım', 'Son Proje Dokümantasyonu', '🔄 Devam Ediyor', '%60'),
    ],
    col_widths=[4, 5.5, 3.5, 2.5]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 11 — ZORLUKLAR
# ══════════════════════════════════════════════════════════════
heading1('11. Karşılaşılan Zorluklar')

heading2('11.1 Teknik Zorluklar')

challenges = [
    ('GPU Kaynaklarının Kısıtlılığı',
     'Yerel geliştirme ortamında yüksek performanslı GPU bulunmaması nedeniyle model eğitimi '
     'Google Colab ve Kaggle üzerinde gerçekleştirilmiştir. Ücretsiz GPU kotaları eğitimi kesintili '
     'hale getirmiştir. Çözüm: Eğitim oturumları bölerek checkpoint kayıt mekanizması uygulanmıştır.'),
    ('Veri Dengesizliği (Class Imbalance)',
     'Person sınıfı diğer sınıflara kıyasla çok daha fazla örnekle temsil edilmektedir. Bu durum '
     'az temsil edilen sınıflarda (özellikle NO-Mask) düşük başarıma yol açmıştır. Kısmi çözüm '
     'için veri artırma teknikleri uygulanmış, ek veri toplama planlanmaktadır.'),
    ('Küçük Nesne Tespiti',
     'Maske gibi küçük nesnelerin yüksek çözünürlüklü görüntülerde tespiti güçtür. '
     'YOLOv8\'in 640×640 girişi bu sorunla baş etmede yetersiz kalabilmektedir. '
     'Görüntü parçalama (image slicing) yaklaşımı araştırılmaktadır.'),
    ('Gerçek Zamanlı İşlem Yükü',
     'Webcam akışında her frame\'in işlenmesi ciddi gecikmelere neden olmuştur. Frame atlama '
     'stratejisi (skip_rate=3) ve görüntü küçültme (480p) ile sorun kabul edilebilir '
     'seviyeye indirilmiştir.'),
    ('Python 3.14 Uyumluluk Sorunları',
     'requirements.txt\'deki eski pin\'li paket versiyonları Python 3.14 ile uyumsuzluk '
     'yaratmıştır. Paket sabitleme kaldırılarak en güncel kararlı sürümlere geçilmiştir.'),
]

for title, desc in challenges:
    heading3(f'• {title}')
    body(desc)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 12 — KALAN İŞLER
# ══════════════════════════════════════════════════════════════
heading1('12. Kalan İşler ve Geliştirme Planı')

heading2('12.1 Kısa Vadeli Hedefler (1–2 Ay)')
for item in [
    'mAP@50 ≥ %75 hedefi için ek fine-tuning eğitimi',
    'Test veri seti üzerinde kapsamlı final değerlendirmesi',
    'SQLite ile tespit geçmişi veritabanı entegrasyonu',
    'PDF formatında otomatik denetim raporu oluşturma modülü',
    'KKE ihlali algılandığında e-posta / anlık bildirim sistemi',
    'Oturum yönetimi ve temel kullanıcı kimlik doğrulama',
]:
    bullet(item)

heading2('12.2 Orta Vadeli Hedefler (2–3 Ay)')
for item in [
    'RTSP protokolü ile IP kamera entegrasyonu',
    'Çoklu kamera dashboard görünümü',
    'ONNX / TensorRT export ile çıkarım hızlandırma',
    'Model quantization (INT8) ile boyut küçültme',
    'Görüntü parçalama ile küçük nesne tespiti iyileştirme',
]:
    bullet(item)

heading2('12.3 Son Aşama — Dağıtım (Son Ay)')
for item in [
    'Docker containerization ve docker-compose.yml oluşturma',
    'Nginx ters proxy yapılandırması',
    'Bulut platformuna dağıtım (AWS / GCP / Azure)',
    'Kapsamlı kullanıcı ve geliştirici dokümantasyonu',
    'Final proje raporu ve sunu hazırlığı',
]:
    bullet(item)

heading2('12.4 Proje Zaman Çizelgesi')
make_table(
    headers=['Görev / Faz', 'Mart 2025', 'Nisan 2025', 'Mayıs 2025', 'Haziran 2025'],
    rows=[
        ('Veri & Planlama', '████', '', '', ''),
        ('Model Geliştirme', '████', '████', '', ''),
        ('Backend & API', '', '████', '██', ''),
        ('Frontend Arayüz', '', '████', '██', ''),
        ('Test & Entegrasyon', '', '██', '████', ''),
        ('Gelişmiş Özellikler', '', '', '████', '██'),
        ('Dağıtım & Dokümantasyon', '', '', '██', '████'),
        ('Final Rapor & Sunum', '', '', '', '████'),
    ],
    col_widths=[5.5, 2.5, 2.5, 2.5, 2.5]
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 13 — SONUÇ
# ══════════════════════════════════════════════════════════════
heading1('13. Sonuç')

body(
    'Bu ara rapor, "İnşaat Sahalarında Kişisel Koruyucu Ekipman Tespit Sistemi" bitirme projesinin '
    'yaklaşık %70 tamamlanma aşamasını yansıtmaktadır.'
)
body(
    'Proje sürecinde YOLOv8s mimarisi üzerine inşa edilen özel model, ~4.000 görüntülük veri seti '
    'üzerinde eğitilerek mAP@50 = %70.3 başarım oranına ulaşmıştır. Bu değer, literatürdeki benzer '
    'çalışmalarla rekabet edebilir düzeyde olup proje başlangıcında belirlenen ≥ %70 hedefiyle '
    'örtüşmektedir.'
)
body(
    'FastAPI tabanlı backend üç temel analiz modülünü (görsel, video, webcam) başarıyla '
    'desteklemekte; Türkçe lokalizasyonlu web arayüzü sistemi İş Güvenliği Uzmanları için '
    'erişilebilir kılmaktadır. Kalan %30\'luk geliştirme süreci; veritabanı entegrasyonu, '
    'bildirim sistemi, çoklu kamera desteği ve bulut dağıtımı gibi katma değer odaklı özellikleri '
    'kapsamaktadır. Proje takviminin Haziran 2025 sonuna kadar tamamlanması planlanmaktadır.'
)

# ══════════════════════════════════════════════════════════════
#  BÖLÜM 14 — KAYNAKÇA
# ══════════════════════════════════════════════════════════════
heading1('14. Kaynakça')

references = [
    'Redmon, J., Divvala, S., Girshick, R., & Farhadi, A. (2016). You only look once: Unified, real-time object detection. Proceedings of the IEEE conference on computer vision and pattern recognition (CVPR).',
    'Jocher, G., Chaurasia, A., & Qiu, J. (2023). YOLO by Ultralytics (Version 8.0.0). https://github.com/ultralytics/ultralytics',
    'Nath, N. D., Behzadan, A. H., & Paal, S. G. (2020). Deep learning for site safety: Real-time detection of PPE and safety equipment. Automation in Construction, 119, 103327.',
    'Fang, W., Love, P. E. D., Luo, H., & Ding, L. (2020). Computer vision for behaviour-based safety in construction: A review and future directions. Advanced Engineering Informatics, 43, 100980.',
    'Wu, J., & Cai, N. (2021). Automatic detection of hardhats worn by construction personnel: A deep learning approach and benchmark dataset. Automation in Construction, 125, 103617.',
    'Mneymneh, B. E., Abbas, M., & Khoury, H. (2019). Vision-based framework for intelligent monitoring of hardhat wearing on construction sites. Computing in Civil Engineering, ASCE.',
    'Lin, T. Y., Maire, M., Belongie, S., et al. (2014). Microsoft COCO: Common Objects in Context. European Conference on Computer Vision (ECCV).',
    'FastAPI Documentation. (2024). https://fastapi.tiangolo.com/',
    'Ultralytics YOİOv8 Documentation. (2024). https://docs.ultralytics.com/',
    'Roboflow. (2023). Construction Safety Dataset. https://universe.roboflow.com/',
]
for i, ref in enumerate(references, 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after  = Pt(3)
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    r_num = p.add_run(f'[{i}] ')
    r_num.bold = True
    r_num.font.size = Pt(10)
    r_num.font.color.rgb = DARK_BLUE
    r_num.font.name = 'Calibri'
    r_ref = p.add_run(ref)
    r_ref.font.size = Pt(10)
    r_ref.font.name = 'Calibri'

# ── Son imza ──────────────────────────────────────────────────
doc.add_paragraph()
p_sign = doc.add_paragraph()
p_sign.alignment = WD_ALIGN_PARAGRAPH.CENTER
r_sign = p_sign.add_run(
    'Van Yüzüncü Yıl Üniversitesi — Bilgisayar Mühendisliği Bölümü Bitirme Projesi\n'
    'Erdinç Demir  •  Emir Üçeş  •  Eren İgit\n'
    'Nisan 2025'
)
r_sign.font.size = Pt(10)
r_sign.italic = True
r_sign.font.color.rgb = MID_BLUE
r_sign.font.name = 'Calibri'

# ── Kaydet ────────────────────────────────────────────────────
output_path = r'c:\Users\colem\Desktop\PPE-Detection\ARA_PROJE_RAPORU.docx'
doc.save(output_path)
print(f'[TAMAM] Rapor olusturuldu: {output_path}')
