"""Generate the fillable PM Visit Checklists (AcroForm PDF).

Usage:  python3 build_form.py               ->  Clarus_GC_PM_Checklist_fillable.pdf  (web: pm-checklist/)
        python3 build_form.py turbomatrix   ->  TurboMatrix_HS_PM_Checklist_fillable.pdf (web: pm-checklist/turbomatrix/)
        python3 build_form.py all           ->  both
"""
import json, os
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
WEB_ROOT = os.path.join(HERE, "..", "..", "pm-checklist")   # touchscreen web app

W, H = A4
M = 28                     # margin
BLUE = HexColor("#0B5DA7")
LIGHT = HexColor("#EAF2FA")
GREY = HexColor("#5A6470")
LINE = HexColor("#9AA5B1")
FIELD_BG = HexColor("#F4F8FC")
DATE_FMT = "dd mmm yyyy"   # e.g. 07 DEC 2026 (month shown in capitals)
# address of the touchscreen signature page opened by the "Click here to sign" buttons.
# Default: local server started with pm-checklist/start-signing-server.bat on the same PC.
# Override e.g.:  SIGN_URL=http://192.168.1.50:8765/sign.html python3 build_form.py
SITE = os.environ.get("SITE", "https://www.whitevalleypartners.com/pm-checklist")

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
    c.drawRightString(W - M, H - M - 18, CFG["header"])
    c.setFont("Helvetica-Bold", 12); c.setFillColor(GREY)
    c.drawRightString(W - M, H - M - 34, "PM VISIT CHECKLIST")
    c.setStrokeColor(BLUE); c.setLineWidth(1.4)
    c.line(M, H - M - 52, W - M, H - M - 52)
    c.setFont("Helvetica", 7); c.setFillColor(GREY)
    c.drawRightString(W - M, 16, f"Page {page_no} / {n_pages}")
    c.drawString(M, 16, CFG["footer"])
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


CLARUS_GENERAL = [
    "Ask user about performance since last visit.",
    "Check incoming AC line voltage for proper levels and grounding (value in measurement table).",
    "Inspect all gas line filters and traps; replace if necessary with customer supplied spares.",
    "Leak check all fittings from gas source to instrument, if possible.",
    "Inspect and clean electronic cooling and oven vent fans.",
    "Inspect and clean interior as needed.",
]
CLARUS_MECHANICAL = [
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
]
CLARUS_REVIEW = [
    "Review work performed with user.",
    "Review routine maintenance procedures with user.",
    "Discuss recommended customer supplied consumables to have on hand.",
]
# (parameter, unit, default setpoint) ; parameter None = free row with editable name
CLARUS_MEASUREMENTS = [
    ("AC line voltage", "VAC", "230", "± 10 %"),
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


# ---------------------------------------------------------------- TurboMatrix headspace sampler
# Sources: PerkinElmer TurboMatrix consumables reference guide (009709C) and HS sample head parts list;
# part numbers given as a reminder, check against the instrument model (HS 16/40/110, HS Trap).
TM_GENERAL = [
    "Ask user about performance since last visit (repeatability, carryover, ghost peaks, pressure errors).",
    "Check incoming AC line voltage for proper levels and grounding (value in measurement table).",
    "Inspect carrier gas supply line, filters and traps; replace if necessary with customer supplied spares.",
    "Leak check all fittings from gas source to headspace sampler, if possible.",
    "Inspect and clean electronic cooling fans and oven vents.",
    "Inspect and clean interior and exterior as needed.",
]
TM_MECHANICAL = [
    "Check firmware version. Upgrade to current levels if necessary.",
    "Run instrument self-test / diagnostics. Review and clear the error log.",
    "Check thermostatting oven temperature. Calibrate if necessary (values in measurement table).",
    "Check sample needle (head) temperature (values in measurement table).",
    "Check transfer line temperature, heater, sensor and insulation (values in measurement table).",
    "Replace needle seal O-rings, upper and lower seal assemblies (O-ring B0198110, removal tool B0147449). "
    "Replace needle seal assembly (B0500833) if worn.",
    "Inspect sampling needle for bends, burrs, blockage or contamination. Clean or replace as necessary.",
    "Inspect fused-silica transfer line: trim ends, replace ferrules (graphite/Vespel 09920104 / 09920105) "
    "and check the connection at the GC inlet.",
    "Check carrier (column head) pressure and vial pressurization pressure. Adjust if necessary.",
    "Perform carrier gas and sample head leak tests (pressure decay). Replace seals if test fails.",
    "Check vial tray / magazine transport, alignment and vial sensor; replace sensor if worn.",
    "Check oven carousel rotation, vial lift (elevator) and vial ejection.",
    "Check method timings (thermostat, pressurize, inject, withdraw) against customer method.",
    "Check remote start / ready communication with the GC.",
    "HS Trap only: check trap temperatures and dry purge; replace adsorbent trap if necessary.",
]
TM_EXTRA = [("perf", "PERFORMANCE CHECK", [
    "Run a blank vial and check for carryover / ghost peaks.",
    "Run check standard (min. 5 vials) and record area repeatability (RSD in measurement table).",
])]
TM_REVIEW = [
    "Review work performed with user.",
    "Review routine maintenance procedures with user (needle seal O-rings, vials, septa, caps).",
    "Discuss recommended customer supplied consumables to have on hand.",
]
TM_MEASUREMENTS = [
    ("AC line voltage", "VAC", "230", "± 10 %"),
    ("Firmware version", "", ""),
    ("Oven (thermostat) temperature", "°C", "80"),
    ("Needle temperature", "°C", "90"),
    ("Transfer line temperature", "°C", "100"),
    ("Carrier / column head pressure", "psig", ""),
    ("Vial pressurization pressure", "psig", ""),
    ("Thermostatting time", "min", ""),
    ("Pressurize time", "min", ""),
    ("Inject time", "min", ""),
    ("Withdraw time", "min", ""),
    ("Trap low / high temp. (HS Trap)", "°C", ""),
    ("Area repeatability (RSD)", "%", ""),
    (None, "", ""),
    (None, "", ""),
]

INSTRUMENTS = {
    "clarus": dict(
        title="Clarus GC – PM Visit Checklist", header="CLARUS GC", web_name="Clarus GC",
        footer="PerkinElmer – Clarus GC Preventive Maintenance – fillable form",
        out="Clarus_GC_PM_Checklist_fillable.pdf", web_sub="",
        general=CLARUS_GENERAL, mech_title="MECHANICAL", mechanical=CLARUS_MECHANICAL,
        review=CLARUS_REVIEW, measurements=CLARUS_MEASUREMENTS),
    "turbomatrix": dict(
        title="TurboMatrix HS – PM Visit Checklist", header="TURBOMATRIX HS", web_name="TurboMatrix HS",
        footer="PerkinElmer – TurboMatrix Headspace Preventive Maintenance – fillable form",
        out="TurboMatrix_HS_PM_Checklist_fillable.pdf", web_sub="turbomatrix",
        general=TM_GENERAL, mech_title="MECHANICAL – HEADSPACE SAMPLER", mechanical=TM_MECHANICAL,
        extra=TM_EXTRA, review=TM_REVIEW, measurements=TM_MEASUREMENTS, remarks_h=60),
}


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
    y = checklist(c, y, "gen", "GENERAL", CFG["general"])
    y -= 8
    y = checklist(c, y, "mech", CFG["mech_title"], CFG["mechanical"])
    assert y > 26, f"page 1 overflow ({y:.0f})"
    return y


def page2(c):
    header(c, 2, 2)
    y = H - M - 62
    # ---- measurement table
    y -= 15
    section_bar(c, y, "MEASUREMENTS – SETPOINT vs MEASURED")
    cols = [("Parameter", 138), ("Unit", 56), ("Setpoint", 56), ("Tolerance", 72), ("Measured", 56), ("Pass", 30)]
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
    for r, (param, unit, sp, *tol) in enumerate(CFG["measurements"], 1):
        tol = tol[0] if tol else ""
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
                tf(c, f"{n}_tol", fx, fy, fw, fh, tip=f"{param or 'Row'} tolerance (acceptable range)",
                   value=tol, size=8.5)
            elif ci == 4:
                tf(c, f"{n}_measured", fx, fy, fw, fh, tip=f"{param or 'Row'} measured", size=9)
            elif ci == 5:
                cb(c, f"{n}_ok", x + (w - 11) / 2, y + 3, size=11, tip=f"{param or 'Row'} PASS")
            else:
                tf(c, f"{n}_comment", fx, fy, fw, fh, tip="Comment", size=8)
            x += w
    y -= 8
    for key, title, items in CFG.get("extra", []):
        y = checklist(c, y, key, title, items)
        y -= 8
    # ---- review
    y = checklist(c, y, "rev", "REVIEW", CFG["review"])
    y -= 8
    # ---- remarks
    y -= 15
    section_bar(c, y, "REMARKS / PARTS REPLACED / RECOMMENDATIONS")
    rem_h = CFG.get("remarks_h", 92)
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
           tip=f"{who} date (e.g. 07 DEC 2026)", size=10)
        date_fields.append(f"{key}_sign_date")
        # signature area
        sx, sy, sw, sh = x + 5, y + 42, half - 10, box_h - 57
        c.setStrokeColor(BLUE); c.setDash(3, 2); c.rect(sx, sy, sw, sh); c.setDash()
        sig_fields.append((1, f"{key}_signature", (sx, sy, sx + sw, sy + sh)))
    assert y > 26, f"page 2 overflow ({y:.0f})"


def build(inst):
    global CFG, OUT, WEB, SIGN_URL
    CFG = INSTRUMENTS[inst]
    date_fields.clear(); sig_fields.clear()
    OUT = os.path.join(HERE, CFG["out"])
    WEB = os.path.join(WEB_ROOT, CFG["web_sub"])
    # address of the touchscreen signature page opened by the "Click here to sign" buttons
    # (override with SIGN_URL=..., e.g. a local server http://192.168.1.50:8765/sign.html)
    SIGN_URL = os.environ.get("SIGN_URL", SITE + ("/" + CFG["web_sub"] if CFG["web_sub"] else "") + "/sign")
    c = canvas.Canvas(TMP, pagesize=A4)
    c.setTitle(CFG["title"])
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
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        # push button: shows "Click here to sign", opens the touchscreen signature page
        cap = "Click here to sign"
        tw = len(cap) * 9 * 0.5
        ap = StreamObject()
        ap.set_data(f"BT /Helv 9 Tf 0.043 0.365 0.655 rg {(w - tw) / 2:.1f} {h / 2 - 3:.1f} Td ({cap}) Tj ET".encode())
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
            # dates: send them as displayed (07 DEC 2026), not as typed
            f' if (d[n] && {json.dumps(date_fields)}.indexOf(n) >= 0) {{'
            f'  try {{ var dt = AFParseDateEx(v, "{DATE_FMT}"); if (dt) d[n] = util.printd("{DATE_FMT}", dt).toUpperCase(); }} catch (e) {{}}'
            ' }'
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
            NameObject("/F"): NumberObject(4),
            NameObject("/H"): NameObject("/P"),
            NameObject("/MK"): DictionaryObject({NameObject("/CA"): TextStringObject(cap)}),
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

    for f in fields:
        fo = f.get_object()
        if "/DA" in fo:   # re-write DA as a plain string (reportlab escapes "/" as \057)
            fo[NameObject("/DA")] = TextStringObject(str(fo["/DA"]).replace("\\057", "/"))
        if fo.get("/T") in date_fields:
            fo[NameObject("/AA")] = DictionaryObject({
                NameObject("/F"): js(f'AFDate_FormatEx("{DATE_FMT}"); event.value = event.value.toUpperCase();'),
                NameObject("/K"): js(f'AFDate_KeystrokeEx("{DATE_FMT}");'),
            })
    acro[NameObject("/NeedAppearances")] = __import__("pypdf").generic.BooleanObject(True)
    writer.add_metadata({"/Title": CFG["title"]})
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
    import shutil
    if CFG["web_sub"]:
        make_sub_pages(WEB)
    if os.path.isdir(WEB):
        shutil.copy(OUT, os.path.join(WEB, "template.pdf"))
        shutil.copy(OUT, os.path.join(WEB, "template.bin"))   # same bytes, not intercepted by PDF extensions
        import base64   # also embedded in JS: no binary download needed (network filters)
        with open(OUT, "rb") as fh, open(os.path.join(WEB, "template.js"), "w") as js_fh:
            js_fh.write("window.PM_TEMPLATE_B64=\"" + base64.b64encode(fh.read()).decode() + "\";\n")
        cfg = {
            "sections": [{"key": "gen", "title": "GENERAL", "items": CFG["general"]},
                         {"key": "mech", "title": CFG["mech_title"], "items": CFG["mechanical"]}]
                        + [{"key": k, "title": t, "items": it} for k, t, it in CFG.get("extra", [])]
                        + [{"key": "rev", "title": "REVIEW", "items": CFG["review"]}],
            "measurements": [{"param": m[0] or "", "unit": m[1], "setpoint": m[2], "tol": m[3] if len(m) > 3 else ""}
                             for m in CFG["measurements"]],
            "dateFields": date_fields,
            "signatures": [n for _, n, _ in sig_fields],
        }
        with open(os.path.join(WEB, "form.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=1)
        print("web app assets updated")


def make_sub_pages(web):
    """Web pages of another instrument: copies of the Clarus pages with their own title,
    template.js and form.json, sharing logo / signpad / pdf-lib with the parent folder."""
    os.makedirs(web, exist_ok=True)
    for page in ("index.html", "sign.html"):
        with open(os.path.join(WEB_ROOT, page), encoding="utf-8") as fh:
            html = fh.read()
        html = (html.replace("Clarus GC – PM Visit Checklist", CFG["title"])
                    .replace("<h1>Clarus GC<small>", f"<h1>{CFG['web_name']}<small>")
                    .replace('src="logo.jpg"', 'src="../logo.jpg"')
                    .replace('src="signpad.js"', 'src="../signpad.js"')
                    .replace('src="filename.js"', 'src="../filename.js"')
                    .replace('src="pdf-lib.min.js"', 'src="../pdf-lib.min.js"'))
        with open(os.path.join(web, page), "w", encoding="utf-8") as fh:
            head, rest = html.split("\n", 1)   # keep <!DOCTYPE html> first (standards mode)
            fh.write(head + "\n<!-- generated by docs/perkinelmer/build_form.py from ../" + page + " (do not edit) -->\n" + rest)


if __name__ == "__main__":
    import sys
    arg = sys.argv[1] if len(sys.argv) > 1 else "clarus"
    for inst in (INSTRUMENTS if arg == "all" else [arg]):
        build(inst)
