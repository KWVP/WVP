"""Generate the fillable Clarus GC PM Visit Checklist (AcroForm PDF).

Usage:  python3 build_form.py   ->  Clarus_GC_PM_Checklist_fillable.pdf
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (DictionaryObject, NameObject, ArrayObject, FloatObject,
                           NumberObject, TextStringObject, StreamObject)

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.environ.get("LOGO", os.path.join(HERE, "logo.jpg"))
TMP = os.path.join(HERE, "_tmp.pdf")
OUT = os.environ.get("OUT", os.path.join(HERE, "Clarus_GC_PM_Checklist_fillable.pdf"))
WEB = os.environ.get("WEB_DIR", os.path.join(HERE, "..", "..", "pm-checklist"))   # touchscreen web app

W, H = A4
M = 28                     # margin
BLUE = HexColor("#0B5DA7")
LIGHT = HexColor("#EAF2FA")
GREY = HexColor("#5A6470")
LINE = HexColor("#9AA5B1")
FIELD_BG = HexColor("#F4F8FC")
DATE_FMT = "dd/mm/yyyy"
# address of the touchscreen signature page opened by the "Click here to sign" buttons.
# Default: local server started with pm-checklist/start-signing-server.bat on the same PC.
# Override e.g.:  SIGN_URL=http://192.168.1.50:8765/sign.html python3 build_form.py
SIGN_URL = os.environ.get("SIGN_URL", "https://www.whitevalleypartners.com/pm-checklist/sign")

item_style = ParagraphStyle("item", fontName="Helvetica", fontSize=8.6, leading=10.4)

date_fields = []           # names of fields that get a date format/picker
sig_fields = []            # (page_index, name, rect)


def label(c, x, y, txt, size=6.8, color=GREY, bold=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.setFillColor(color)
    c.drawString(x, y, txt)
    c.setFillColor(black)


def tf(c, name, x, y, w, h, tip="", value="", multiline=False, size=9, border=False, align=0):
    kw = dict(name=name, tooltip=tip or name, x=x, y=y, width=w, height=h, fontName="Helvetica",
              fontSize=size, borderWidth=1 if border else 0, borderColor=LINE if border else None,
              fillColor=FIELD_BG, textColor=black, forceBorder=border, value=value)
    if multiline:
        kw["fieldFlags"] = "multiline"
        kw["fontSize"] = size
    c.acroForm.textfield(**kw)


def cb(c, name, x, y, size=11, tip=""):
    c.acroForm.checkbox(name=name, tooltip=tip or name, x=x, y=y, size=size, buttonStyle="check",
                        borderColor=BLUE, fillColor=white, textColor=BLUE, borderWidth=1,
                        forceBorder=True)


def cell(c, x, y, w, h, lab, name, **kw):
    """Bordered box with small caption on top and a field filling the rest."""
    c.setStrokeColor(LINE); c.setLineWidth(0.6)
    c.rect(x, y, w, h)
    label(c, x + 3, y + h - 8, lab)
    tf(c, name, x + 2, y + 2, w - 4, h - 12, tip=lab, **kw)


def section_bar(c, y, title, x=M, w=None):
    w = w or (W - 2 * M)
    c.setFillColor(BLUE)
    c.rect(x, y, w, 15, stroke=0, fill=1)
    label(c, x + 6, y + 4.3, title, size=9, color=white, bold=True)
    return y


def header(c, page_no, n_pages):
    c.drawImage(LOGO, M, H - M - 46, width=94, height=46, preserveAspectRatio=True, mask="auto")
    c.setFont("Helvetica-Bold", 17); c.setFillColor(BLUE)
    c.drawRightString(W - M, H - M - 18, "CLARUS GC")
    c.setFont("Helvetica-Bold", 12); c.setFillColor(GREY)
    c.drawRightString(W - M, H - M - 34, "PM VISIT CHECKLIST")
    c.setStrokeColor(BLUE); c.setLineWidth(1.4)
    c.line(M, H - M - 52, W - M, H - M - 52)
    c.setFont("Helvetica", 7); c.setFillColor(GREY)
    c.drawRightString(W - M, 16, f"Page {page_no} / {n_pages}")
    c.drawString(M, 16, "PerkinElmer – Clarus GC Preventive Maintenance – fillable form")
    c.setFillColor(black)


def checklist(c, y, prefix, title, items):
    """items: list of str. Returns new y (top of next free space)."""
    y -= 15
    section_bar(c, y, title)
    c.setFont("Helvetica-Bold", 6.8); c.setFillColor(white)
    c.drawString(W - M - 200 + 4, y + 4.5, "COMMENTS / VALUES")
    c.setFillColor(black)
    text_w = W - 2 * M - 26 - 206
    for i, txt in enumerate(items, 1):
        p = Paragraph(txt, item_style)
        _, ph = p.wrap(text_w, 200)
        rh = max(ph + 7, 19)
        y -= rh
        c.setStrokeColor(LINE); c.setLineWidth(0.5)
        if i % 2 == 0:
            c.setFillColor(LIGHT); c.rect(M, y, W - 2 * M, rh, stroke=0, fill=1); c.setFillColor(black)
        c.line(M, y, W - M, y)
        cb(c, f"{prefix}_{i:02d}", M + 7, y + rh / 2 - 6, size=12, tip=txt)
        p.drawOn(c, M + 26, y + (rh - ph) / 2)
        tf(c, f"{prefix}_{i:02d}_comment", W - M - 202, y + 2.5, 200, rh - 5, tip="Comment",
           multiline=rh > 22, size=8)
    c.setStrokeColor(LINE); c.rect(M, y, W - 2 * M, 0)
    return y


GENERAL = [
    "Ask user about performance since last visit.",
    "Check incoming AC line voltage for proper levels and grounding (value in measurement table).",
    "Inspect all gas line filters and traps; replace if necessary with customer supplied spares.",
    "Leak check all fittings from gas source to instrument, if possible.",
    "Inspect and clean electronic cooling and oven vent fans.",
    "Inspect and clean interior as needed.",
]
MECHANICAL = [
    "Check firmware version. Upgrade to current levels if necessary.",
    "Measure all accessible power supply voltages.",
    "Measure all detector polarizing voltages (values in measurement table).",
    "Check oven fan motor for noise or binding.",
    "Check operation of door oven vent.",
    "Check oven temperature. Calibrate if necessary (values in measurement table).",
    "Perform routine maintenance on detector/injector. Replace parts as necessary with customer supplied spares.",
    "Check flows, including split flows if applicable. Calibrate if necessary.",
    "Check detector gas flows and adjust if necessary (values in measurement table).",
    "Check autosampler vial sensor for wear and replace if necessary.",
    "Remove syringe, manually flush. Replace with customer supplied spare if necessary.",
    "Run instrument diagnostics. Refer to Clarus GC Diagnostics Summary Sheet (PMCLRS004.pdf).",
    "Run autosampler diagnostics. Refer to Clarus GC Diagnostics Summary Sheet.",
    "Clean exterior and interior of instrument.",
]
REVIEW = [
    "Review work performed with user.",
    "Review routine maintenance procedures with user.",
    "Discuss recommended customer supplied consumables to have on hand.",
]
# (parameter, unit, default setpoint) ; parameter None = free row with editable name
MEASUREMENTS = [
    ("AC line voltage", "VAC", "230"),
    ("Firmware version", "", ""),
    ("FID 1 polarizing voltage", "V", ""),
    ("FID 2 polarizing voltage", "V", ""),
    ("Oven temperature", "°C", "100"),
    ("Air 1 (detector)", "mL/min", "400"),
    ("H2 1 (detector)", "mL/min", "40"),
    ("Split 1", "mL/min", "10"),
    ("Carrier 1", "psig / mL/min", ""),
    ("Air 2 (detector)", "mL/min", ""),
    ("H2 2 (detector)", "mL/min", ""),
    ("Split 2", "mL/min", ""),
    ("Carrier 2", "psig / mL/min", ""),
    (None, "", ""),
    (None, "", ""),
    (None, "", ""),
]


def page1(c):
    header(c, 1, 2)
    y = H - M - 60
    cw = (W - 2 * M) / 5
    rh = 27
    # Row 1
    y -= rh
    for i, (lab, nm) in enumerate([("Service Order No.", "service_order"), ("Activity Code", "activity_code"),
                                   ("Visit Date", "visit_date"), ("Model", "model"), ("Serial No.", "serial_no")]):
        cell(c, M + i * cw, y, cw, rh, lab, nm, value="PM" if nm == "activity_code" else "")
    date_fields.append("visit_date")
    # Row 2
    y -= rh
    cell(c, M, y, 2 * cw, rh, "Engineer Name", "engineer_name")
    cell(c, M + 2 * cw, y, cw, rh, "Work Center", "work_center")
    cell(c, M + 3 * cw, y, 2 * cw, rh, "Unit Location", "unit_location")
    # Row 3: customer
    big = 3 * rh
    y -= big
    cell(c, M, y, 2.5 * cw, big, "Customer Name / Address", "customer_address", multiline=True)
    x2 = M + 2.5 * cw
    cell(c, x2, y + 2 * rh, 2.5 * cw, rh, "Contact Name", "contact_name")
    cell(c, x2, y + rh, 2.5 * cw, rh, "Phone Number", "contact_phone")
    cell(c, x2, y, 2.5 * cw, rh, "PO Number", "po_number")
    y -= 8
    y = checklist(c, y, "gen", "GENERAL", GENERAL)
    y -= 8
    y = checklist(c, y, "mech", "MECHANICAL", MECHANICAL)
    return y


def page2(c):
    header(c, 2, 2)
    y = H - M - 62
    # ---- measurement table
    y -= 15
    section_bar(c, y, "MEASUREMENTS – SETPOINT vs MEASURED")
    cols = [("Parameter", 160), ("Unit", 70), ("Setpoint", 70), ("Measured", 70), ("OK", 30)]
    used = sum(w for _, w in cols)
    cols.append(("Comment", W - 2 * M - used))
    rh_head = 14
    y -= rh_head
    c.setFillColor(LIGHT); c.rect(M, y, W - 2 * M, rh_head, stroke=0, fill=1)
    x = M
    for name, w in cols:
        label(c, x + 4, y + 4, name.upper(), size=7, color=BLUE, bold=True)
        x += w
    rh = 17
    for r, (param, unit, sp) in enumerate(MEASUREMENTS, 1):
        y -= rh
        if r % 2 == 0:
            c.setFillColor(LIGHT); c.rect(M, y, W - 2 * M, rh, stroke=0, fill=1); c.setFillColor(black)
        x = M
        c.setStrokeColor(LINE); c.setLineWidth(0.5)
        for ci, (cname, w) in enumerate(cols):
            c.rect(x, y, w, rh)
            fx, fy, fw, fh = x + 2, y + 2, w - 4, rh - 4
            n = f"m{r:02d}"
            if ci == 0:
                tf(c, f"{n}_param", fx, fy, fw, fh, tip="Parameter", value=param or "", size=8.5)
            elif ci == 1:
                tf(c, f"{n}_unit", fx, fy, fw, fh, tip="Unit", value=unit, size=8)
            elif ci == 2:
                tf(c, f"{n}_setpoint", fx, fy, fw, fh, tip=f"{param or 'Row'} setpoint", value=sp,
                   size=9)
            elif ci == 3:
                tf(c, f"{n}_measured", fx, fy, fw, fh, tip=f"{param or 'Row'} measured", size=9)
            elif ci == 4:
                cb(c, f"{n}_ok", x + (w - 11) / 2, y + 3, size=11, tip=f"{param or 'Row'} OK")
            else:
                tf(c, f"{n}_comment", fx, fy, fw, fh, tip="Comment", size=8)
            x += w
    y -= 8
    # ---- review
    y = checklist(c, y, "rev", "REVIEW", REVIEW)
    y -= 8
    # ---- remarks
    y -= 15
    section_bar(c, y, "REMARKS / PARTS REPLACED / RECOMMENDATIONS")
    rem_h = 92
    y -= rem_h
    c.setStrokeColor(LINE); c.rect(M, y, W - 2 * M, rem_h)
    tf(c, "remarks", M + 2, y + 2, W - 2 * M - 4, rem_h - 4, tip="Remarks", multiline=True, size=9)
    y -= 8
    # ---- signatures
    y -= 15
    section_bar(c, y, "SIGNATURES")
    half = (W - 2 * M) / 2
    box_h = 118
    y -= box_h
    for i, (who, key) in enumerate([("PerkinElmer Engineer", "engineer"), ("Customer", "customer")]):
        x = M + i * half
        c.setStrokeColor(LINE); c.setLineWidth(0.6); c.rect(x, y, half, box_h)
        label(c, x + 5, y + box_h - 11, f"{who.upper()} SIGNATURE", size=7.5, color=BLUE, bold=True)
        # name + date
        label(c, x + 5, y + 31, "Name")
        c.setStrokeColor(LINE); c.rect(x + 5, y + 6, half * 0.58, 22)
        tf(c, f"{key}_sign_name", x + 6, y + 7, half * 0.58 - 2, 20, tip=f"{who} name", size=10)
        label(c, x + 10 + half * 0.58, y + 31, "Date")
        c.rect(x + 10 + half * 0.58, y + 6, half * 0.42 - 15, 22)
        tf(c, f"{key}_sign_date", x + 11 + half * 0.58, y + 7, half * 0.42 - 17, 20,
           tip=f"{who} date ({DATE_FMT})", size=10)
        date_fields.append(f"{key}_sign_date")
        # signature area
        sx, sy, sw, sh = x + 5, y + 42, half - 10, box_h - 57
        c.setStrokeColor(BLUE); c.setDash(3, 2); c.rect(sx, sy, sw, sh); c.setDash()
        # shown by browser PDF viewers (Chrome, Edge...); Acrobat covers it with its sign button
        c.setFillColor(BLUE); c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(sx + sw / 2, sy + sh / 2 + 3, "Click here to sign")
        c.setFont("Helvetica", 7); c.setFillColor(GREY)
        c.drawCentredString(sx + sw / 2, sy + sh / 2 - 8, "Web browser: first save the PDF (Ctrl+S)")
        sig_fields.append((1, f"{key}_signature", (sx, sy, sx + sw, sy + sh)))


def build():
    c = canvas.Canvas(TMP, pagesize=A4)
    c.setTitle("Clarus GC – PM Visit Checklist")
    c.setAuthor("PerkinElmer Service")
    page1(c); c.showPage()
    page2(c); c.showPage()
    c.save()

    # ---- post-process: signature fields + date formatting
    reader = PdfReader(TMP)
    writer = PdfWriter(clone_from=reader)
    acro = writer._root_object["/AcroForm"]
    fields = acro["/Fields"]
    def js(code):
        return DictionaryObject({NameObject("/S"): NameObject("/JavaScript"),
                                 NameObject("/JS"): TextStringObject(code)})

    helv = acro["/DR"]["/Font"]["/Helv"]
    for page_idx, name, rect in sig_fields:
        page = writer.pages[page_idx]
        who = name.replace("_signature", "")
        link_rect, rect = rect, (rect[0] + 1.5, rect[1] + 1.5, rect[2] - 1.5, rect[3] - 1.5)  # keep the dashed border
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        # push button: shows "Click here to sign", opens the touchscreen signature page
        cap = "Click here to sign"
        tw = len(cap) * 9 * 0.5
        ap = StreamObject()
        ap.set_data(f"1 g 0 0 {w:.1f} {h:.1f} re f BT /Helv 9 Tf 0.043 0.365 0.655 rg {(w - tw) / 2:.1f} {h / 2 - 3:.1f} Td ({cap}) Tj ET".encode())
        ap.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
                   NameObject("/BBox"): ArrayObject([FloatObject(0), FloatObject(0), FloatObject(w), FloatObject(h)]),
                   NameObject("/Resources"): DictionaryObject({NameObject("/Font"): DictionaryObject(
                       {NameObject("/Helv"): helv})})})
        # one click: collect every changed field value and open the signing page with them
        # (values travel in the URL "#" part: never sent to the web server)
        action = js(
            'var d = {};'
            'for (var i = 0; i < this.numFields; i++) {'
            ' var n = this.getNthFieldName(i), f = this.getField(n);'
            ' if (!f || f.type == "button" || f.type == "signature") continue;'
            ' var v = f.valueAsString;'
            ' if (v != f.defaultValue) d[n] = v;'
            '}'
            'var done = [];'
            'if (!this.getField("engineer_signature")) done.push("engineer");'
            'if (!this.getField("customer_signature")) done.push("customer");'
            f'app.launchURL("{SIGN_URL}?who={who}&signed=" + done.join(",") + "#d=" + encodeURIComponent(JSON.stringify(d)), true);')
        btn = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Btn"),
            NameObject("/Ff"): NumberObject(65536),          # push button
            NameObject("/T"): TextStringObject(name),
            NameObject("/TU"): TextStringObject("Click here to sign"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in rect]),
            NameObject("/F"): NumberObject(4 | 2),                 # print + hidden (Acrobat shows it)
            NameObject("/H"): NameObject("/P"),
            NameObject("/MK"): DictionaryObject({NameObject("/CA"): TextStringObject(cap),
                                                 NameObject("/BG"): ArrayObject([FloatObject(1)])}),
            NameObject("/DA"): TextStringObject("/Helv 9 Tf 0 g"),
            NameObject("/AP"): DictionaryObject({NameObject("/N"): writer._add_object(ap)}),
            NameObject("/A"): action,
            NameObject("/P"): page.indirect_reference,
        })
        ref = writer._add_object(btn)
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject()
        page["/Annots"].append(ref)
        fields.append(ref)

        # Browser PDF viewers (Chrome, Edge, Firefox...) do not run app.launchURL. Over the button, a plain
        # link opens the signing page, which then asks for the saved PDF. The button is stored hidden and
        # only Acrobat shows it (document JavaScript below), so browsers get the link.
        link = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in link_rect]),
            NameObject("/Border"): ArrayObject([NumberObject(0)] * 3),
            NameObject("/A"): DictionaryObject({NameObject("/S"): NameObject("/URI"),
                                                NameObject("/URI"): TextStringObject(f"{SIGN_URL}?who={who}&from=browser")}),
            NameObject("/P"): page.indirect_reference,
        })
        # after the button: browsers give the click to the topmost annotation (the link, as the button
        # is hidden there); Acrobat always puts form fields above links, so its button gets the click.
        page["/Annots"].append(writer._add_object(link))

    # Acrobat / Adobe Reader shows its one-click sign buttons when the document opens; the file is
    # always saved with them hidden, so viewers without Acrobat JavaScript keep the links underneath.
    toggle = ('function pmSign(show){if(!/^(Reader|Exchange)/.test(app.viewerType))return;'
              'var n=["engineer_signature","customer_signature"];for(var i=0;i<n.length;i++){var f=this.getField(n[i]);'
              'if(f)f.display=show?display.visible:display.hidden;}}')
    writer.add_js(toggle + "pmSign.call(this,true);")
    writer._root_object[NameObject("/AA")] = DictionaryObject({
        NameObject("/WS"): js(toggle + "pmSign.call(this,false);"),
        NameObject("/DS"): js(toggle + "pmSign.call(this,true);"),
    })

    for f in fields:
        fo = f.get_object()
        if "/DA" in fo:   # re-write DA as a plain string (reportlab escapes "/" as \057)
            fo[NameObject("/DA")] = TextStringObject(str(fo["/DA"]).replace("\\057", "/"))
        if fo.get("/T") in date_fields:
            fo[NameObject("/AA")] = DictionaryObject({
                NameObject("/F"): js(f'AFDate_FormatEx("{DATE_FMT}");'),
                NameObject("/K"): js(f'AFDate_KeystrokeEx("{DATE_FMT}");'),
            })
    acro[NameObject("/NeedAppearances")] = __import__("pypdf").generic.BooleanObject(True)
    writer.add_metadata({"/Title": "Clarus GC – PM Visit Checklist"})
    with open(OUT, "wb") as fh:
        writer.write(fh)
    os.remove(TMP)
    try:  # optional: object streams + compression (~50% smaller)
        import pikepdf
        with pikepdf.open(OUT, allow_overwriting_input=True) as pk:
            pk.save(OUT, object_stream_mode=pikepdf.ObjectStreamMode.generate,
                    compress_streams=True, recompress_flate=True)
    except ImportError:
        pass
    print("written", OUT)
    # copy template + field config for the touchscreen web app
    import json, shutil
    if os.path.isdir(WEB):
        shutil.copy(OUT, os.path.join(WEB, "template.pdf"))
        shutil.copy(OUT, os.path.join(WEB, "template.bin"))   # same bytes, not intercepted by PDF extensions
        import base64   # also embedded in JS: no binary download needed (network filters)
        with open(OUT, "rb") as fh, open(os.path.join(WEB, "template.js"), "w") as js_fh:
            js_fh.write("window.PM_TEMPLATE_B64=\"" + base64.b64encode(fh.read()).decode() + "\";\n")
        cfg = {
            "sections": [{"key": "gen", "title": "GENERAL", "items": GENERAL},
                         {"key": "mech", "title": "MECHANICAL", "items": MECHANICAL},
                         {"key": "rev", "title": "REVIEW", "items": REVIEW}],
            "measurements": [{"param": p or "", "unit": u, "setpoint": sp} for p, u, sp in MEASUREMENTS],
            "dateFields": date_fields,
            "signatures": [n for _, n, _ in sig_fields],
        }
        with open(os.path.join(WEB, "form.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=1)
        print("web app assets updated")


if __name__ == "__main__":
    build()
