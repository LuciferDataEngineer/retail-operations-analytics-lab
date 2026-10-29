"""Add a native PivotTable package to the artifact-tool workbook.

Artifact-tool's documented PivotTable export is unreliable and its public help
does not expose a usable pivot authoring API in this runtime. This bounded OOXML
supplement adds only the missing native feature, preserving existing worksheets.
Reference: https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/working-with-pivottables
Native Excel refresh is not claimed as tested.
"""
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/package/2006/relationships"
C = "http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("", S)
ET.register_namespace("r", R)


def el(tag, attrs=None, parent=None):
    node = ET.Element(f"{{{S}}}{tag}", {k: str(v) for k, v in (attrs or {}).items()})
    if parent is not None:
        parent.append(node)
    return node


def xml(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)


def rel(target, kind):
    root = ET.Element(f"{{{P}}}Relationships")
    ET.SubElement(root, f"{{{P}}}Relationship", Id="rId1", Type=f"{R}/{kind}", Target=target)
    return xml(root)


def add_pivot():
    path = ROOT / "excel/Retail_Operations.xlsx"
    result = json.loads((ROOT / "data/results.json").read_text())
    facts = result["order_facts"]
    headers = ["Order ID", "Store", "Month", "Ordered", "Promised", "Delivered", "Revenue cents", "Profit cents", "In full", "Revenue AUD", "Profit AUD", "On time", "OTIF", "Exception"]
    stores = [r["store"] for r in result["by_store"]]
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    if "xl/pivotTables/pivotTable1.xml" in files:
        raise RuntimeError("Pivot already exists; rebuild the base workbook before rerunning.")
    cache = el("pivotCacheDefinition", {f"{{{R}}}id": "rId1", "recordCount": len(facts), "saveData": 1, "refreshOnLoad": 0, "createdVersion": 6, "refreshedVersion": 6, "minRefreshableVersion": 3})
    source = el("cacheSource", {"type": "worksheet"}, cache)
    el("worksheetSource", {"name": "OrderFacts"}, source)
    fields = el("cacheFields", {"count": len(headers)}, cache)
    for i, h in enumerate(headers):
        field = el("cacheField", {"name": h, "numFmtId": 0}, fields)
        if i == 1:
            shared = el("sharedItems", {"count": 3, "containsString": 1, "containsBlank": 0, "containsNumber": 0}, field)
            for store in stores:
                el("s", {"v": store}, shared)
        else:
            el("sharedItems", {"count": 0}, field)
    records = el("pivotCacheRecords", {"count": len(facts)})
    for f in facts:
        row = el("r", parent=records)
        vals = [f["order_id"], stores.index(f["store"]), f["month"],
                (date.fromisoformat(f["order_date"]) - date(1899, 12, 30)).days,
                (date.fromisoformat(f["promised_date"]) - date(1899, 12, 30)).days,
                (date.fromisoformat(f["delivered_date"]) - date(1899, 12, 30)).days,
                f["revenue_cents"], f["gross_profit_cents"], f["in_full"], f["revenue_cents"] / 100,
                f["gross_profit_cents"] / 100, f["on_time"], f["otif"],
                "None" if f["otif"] else ("Late" if not f["on_time"] else "Partial")]
        for i, val in enumerate(vals):
            el("x" if i == 1 else "s" if isinstance(val, str) else "n", {"v": val}, row)
    pivot = el("pivotTableDefinition", {"name": "RevenueByStore", "cacheId": 1, "dataCaption": "Total revenue AUD", "rowGrandTotals": 1, "colGrandTotals": 0, "compact": 0, "compactData": 0, "outline": 1, "gridDropZones": 0, "createdVersion": 6, "updatedVersion": 6, "minRefreshableVersion": 3})
    el("location", {"ref": "A6:B10", "firstHeaderRow": 1, "firstDataRow": 1, "firstDataCol": 1}, pivot)
    pfields = el("pivotFields", {"count": len(headers)}, pivot)
    for i in range(len(headers)):
        pf = el("pivotField", {"showAll": 0, **({"axis": "axisRow", "defaultSubtotal": 0} if i == 1 else {"dataField": 1} if i == 9 else {})}, pfields)
        if i == 1:
            items = el("items", {"count": 4}, pf)
            for j in range(3):
                el("item", {"x": j}, items)
            el("item", {"t": "default"}, items)
    rowfields = el("rowFields", {"count": 1}, pivot)
    el("field", {"x": 1}, rowfields)
    rowitems = el("rowItems", {"count": 4}, pivot)
    for j in range(3):
        item = el("i", parent=rowitems)
        el("x", {"v": j}, item)
    total = el("i", {"t": "grand"}, rowitems)
    el("x", parent=total)
    datafields = el("dataFields", {"count": 1}, pivot)
    el("dataField", {"name": "Total revenue AUD", "fld": 9, "subtotal": "sum", "baseField": 0, "baseItem": 0, "numFmtId": 4}, datafields)
    el("pivotTableStyleInfo", {"name": "PivotStyleMedium9", "showRowHeaders": 1, "showColHeaders": 1, "showRowStripes": 0, "showColStripes": 0, "showLastColumn": 1}, pivot)

    files["xl/pivotCache/pivotCacheDefinition1.xml"] = xml(cache)
    files["xl/pivotCache/pivotCacheRecords1.xml"] = xml(records)
    files["xl/pivotCache/_rels/pivotCacheDefinition1.xml.rels"] = rel("pivotCacheRecords1.xml", "pivotCacheRecords")
    files["xl/pivotTables/pivotTable1.xml"] = xml(pivot)
    files["xl/pivotTables/_rels/pivotTable1.xml.rels"] = rel("../pivotCache/pivotCacheDefinition1.xml", "pivotCacheDefinition")
    wb = ET.fromstring(files["xl/workbook.xml"])
    caches = el("pivotCaches")
    el("pivotCache", {"cacheId": 1, f"{{{R}}}id": "rIdRetailPivotCache"}, caches)
    calc = wb.find(f"{{{S}}}calcPr")
    wb.insert(list(wb).index(calc) if calc is not None else len(wb), caches)
    files["xl/workbook.xml"] = xml(wb)
    rels = ET.fromstring(files["xl/_rels/workbook.xml.rels"])
    ET.SubElement(rels, f"{{{P}}}Relationship", Id="rIdRetailPivotCache", Type=f"{R}/pivotCacheDefinition", Target="pivotCache/pivotCacheDefinition1.xml")
    files["xl/_rels/workbook.xml.rels"] = xml(rels)
    sheet = ET.fromstring(files["xl/worksheets/sheet3.xml"])
    parts = el("pivotTableParts", {"count": 1})
    el("pivotTablePart", {f"{{{R}}}id": "rIdRetailPivot"}, parts)
    ext = sheet.find(f"{{{S}}}extLst")
    sheet.insert(list(sheet).index(ext) if ext is not None else len(sheet), parts)
    files["xl/worksheets/sheet3.xml"] = xml(sheet)
    relpath = "xl/worksheets/_rels/sheet3.xml.rels"
    sheetrels = ET.fromstring(files[relpath]) if relpath in files else ET.Element(f"{{{P}}}Relationships")
    ET.SubElement(sheetrels, f"{{{P}}}Relationship", Id="rIdRetailPivot", Type=f"{R}/pivotTable", Target="../pivotTables/pivotTable1.xml")
    files[relpath] = xml(sheetrels)
    types = ET.fromstring(files["[Content_Types].xml"])
    for part, kind in [("/xl/pivotTables/pivotTable1.xml", "pivotTable"), ("/xl/pivotCache/pivotCacheDefinition1.xml", "pivotCacheDefinition"), ("/xl/pivotCache/pivotCacheRecords1.xml", "pivotCacheRecords")]:
        ET.SubElement(types, f"{{{C}}}Override", PartName=part, ContentType=f"application/vnd.openxmlformats-officedocument.spreadsheetml.{kind}+xml")
    files["[Content_Types].xml"] = xml(types)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)
    print("Added native RevenueByStore PivotTable with 1,200 cache records.")


if __name__ == "__main__":
    add_pivot()
