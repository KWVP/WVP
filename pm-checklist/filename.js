// Name of the saved PM report, built from the form fields, e.g.
//   PM_TurboMatrix_HS_ACME_Labs_TM40_665S09102205_WO-11554335_2026-12-07_signed.pdf
// get(name) returns a field value; instrument comes from the page title ("TurboMatrix HS – ...").
window.pmFileName = function (get, suffix) {
  const MONTHS = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"];
  const clean = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "")   // é -> e
    .replace(/[^A-Za-z0-9-]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 30).replace(/_+$/, "");
  const isoDate = (s) => {   // "07 DEC 2026", "07/12/2026" or "2026-12-07" -> "2026-12-07" (sorts by date)
    s = String(s || "").trim(); let m;
    if ((m = s.match(/^(\d{4})-(\d{2})-(\d{2})/))) return m[0];
    if ((m = s.match(/^(\d{1,2})\s*([A-Za-z]{3})[a-z]*\.?\s*(\d{4})$/)) && MONTHS.includes(m[2].toUpperCase()))
      return `${m[3]}-${String(MONTHS.indexOf(m[2].toUpperCase()) + 1).padStart(2, "0")}-${m[1].padStart(2, "0")}`;
    if ((m = s.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/))) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
    return "";
  };
  const company = String(get("customer_address") || "").split(/\r?\n/).map((l) => l.trim()).find(Boolean)
    || get("customer_sign_name") || get("contact_name");
  const instrument = [document.title, document.querySelector("h1 small")?.textContent || ""]
    .find((t) => t.includes(" – "))?.split(" – ")[0] || "";   // "Clarus GC", "TurboMatrix HS"
  const date = isoDate(get("visit_date")) || isoDate(get("customer_sign_date")) || isoDate(get("engineer_sign_date"))
    || new Date().toISOString().slice(0, 10);
  return ["PM", instrument, company, get("model"), get("serial_no"), get("service_order"), date]
    .map(clean).filter(Boolean).join("_") + (suffix || "") + ".pdf";
};
