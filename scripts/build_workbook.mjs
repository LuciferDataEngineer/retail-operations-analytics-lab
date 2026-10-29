// Optional rebuild requires the OpenAI artifact-tool authoring runtime.
// The checked-in .xlsx needs only Excel/another compatible spreadsheet reader.
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const data = JSON.parse(await fs.readFile(path.join(root, "data/results.json"), "utf8"));
const wb = Workbook.create();
const dash = wb.worksheets.add("Dashboard");
const orders = wb.worksheets.add("Orders");
const pivot = wb.worksheets.add("Pivot");
const n = data.order_facts.length, last = n + 5;
for (const sheet of [dash, orders, pivot]) {
  sheet.showGridLines = false;
  sheet.getRange("A1:N30").format.font = {name:"Arial",size:11,color:"#17253B"};
  sheet.getRange("A1:N30").format.rowHeight = 23;
}
function title(sheet, text) {
  sheet.getRange("A2").values = [[text]];
  sheet.getRange("A2").format.font = {name:"Arial",size:17,bold:true,color:"#17253B"};
  sheet.getRange("A3:F3").format.borders = {bottom:{style:"thin",color:"#C9D3E0"}};
}
function header(sheet, range) {
  sheet.getRange(range).format = {fill:"#233B5D",font:{name:"Arial",size:11,bold:true,color:"#FFFFFF"},rowHeight:30};
}
title(dash, "Retail operations | Q3 2026");
dash.tabColor = "#233B5D";
dash.getRange("A4").values = [["Synthetic order cohort · AUD excluding tax, discounts and returns"]];
dash.getRange("A4").format.font = {italic:true,color:"#586A80",size:11};
dash.getRange("A6:B9").values = [["Orders",null],["Shipped revenue (AUD)",null],["Gross profit (AUD)",null],["On-time-in-full (OTIF)",null]];
dash.getRange("B6:B9").formulas = [[`=COUNTA(Orders!A6:A${last})`],[`=SUM(Orders!J6:J${last})`],[`=SUM(Orders!K6:K${last})`],[`=IF(B6=0,"n.a.",SUM(Orders!M6:M${last})/B6)`]];
dash.getRange("B7:B8").setNumberFormat('"$"#,##0.00');
dash.getRange("B9").setNumberFormat("0.0%");
dash.getRange("A12:E12").values = [["Store","Orders","Revenue (AUD)","OTIF orders","OTIF rate"]];
header(dash,"A12:E12");
data.by_store.forEach((s,i)=> {
  const r=i+13;
  dash.getRange(`A${r}`).values=[[s.store]];
  dash.getRange(`B${r}:E${r}`).formulas=[[
    `=COUNTIF(Orders!$B$6:$B$${last},$A${r})`,
    `=SUMIFS(Orders!$J$6:$J$${last},Orders!$B$6:$B$${last},$A${r})`,
    `=SUMIFS(Orders!$M$6:$M$${last},Orders!$B$6:$B$${last},$A${r})`,
    `=IF(B${r}=0,"n.a.",D${r}/B${r})`
  ]];
});
dash.getRange("C13:C15").setNumberFormat('"$"#,##0.00');
dash.getRange("E13:E15").setNumberFormat("0.0%");
dash.getRange("A18").values=[["OTIF: delivered by promised date AND every line shipped in full."]];
dash.getRange("A20").values=[["Valley has the lowest OTIF rate. Investigate late and partial deliveries separately."]];
dash.getRange("A22").values=[["Quality: 4 bad input rows quarantined before analysis; 1,200 unique orders retained."]];
dash.getRange("A24").values=[["These are generated patterns, not measured business improvements."]];
dash.getRange("A26").values=[["Excel formulas update when existing order inputs change. Refresh the PivotTable separately."]];
dash.getRange("A28").values=[["For a new dataset or extra orders, rebuild the workbook so all formula ranges extend."]];
dash.getRange("A1:A28").format.columnWidth=31;
dash.getRange("B1:B28").format.columnWidth=17;
dash.getRange("C1:C28").format.columnWidth=24;
dash.getRange("D1:E28").format.columnWidth=18;
dash.getRange("F1:F28").format.columnWidth=18;
title(orders, "Order facts and calculations");
orders.getRange("A3").values=[["Source: deterministic synthetic data (seed 47), src/pipeline.py; 1 row per order."]];
const headers=["Order ID","Store","Month","Ordered","Promised","Delivered","Revenue cents","Profit cents","In full","Revenue AUD","Profit AUD","On time","OTIF","Exception"];
orders.getRange("A5:N5").values=[headers];
const matrix=data.order_facts.map(r=>[r.order_id,r.store,r.month,new Date(`${r.order_date}T00:00:00Z`),new Date(`${r.promised_date}T00:00:00Z`),new Date(`${r.delivered_date}T00:00:00Z`),r.revenue_cents,r.gross_profit_cents,r.in_full,null,null,null,null,null]);
orders.getRange(`A6:N${last}`).values=matrix;
orders.getRange(`J6:N${last}`).formulas=matrix.map((_,i)=>{const r=i+6;return [`=G${r}/100`,`=H${r}/100`,`=IF(F${r}<=E${r},1,0)`,`=L${r}*I${r}`,`=IF(M${r}=1,"None",IF(L${r}=0,"Late","Partial"))`];});
orders.getRange(`A5:N${last}`).format.font={name:"Arial",size:11,color:"#17253B"};
orders.getRange(`A5:N${last}`).format.rowHeight=22;
orders.getRange("A:N").format.columnWidth=15;
orders.getRange("D:F").format.columnWidth=14;
orders.getRange("G:H").format.columnWidth=18;
orders.getRange(`D6:F${last}`).setNumberFormat("dd mmm yy");
orders.getRange(`J6:K${last}`).setNumberFormat('"$"#,##0.00');
orders.tables.add(`A5:N${last}`,true,"OrderFacts");
header(orders,"A5:N5");
orders.freezePanes.freezeRows(5);
orders.getRange(`M6:M${last}`).conditionalFormats.add("cellIs",{operator:"equal",formula:0,format:{fill:"#FFF2DD",font:{color:"#8C4D00"}}});
title(pivot, "Revenue by store | PivotTable");
pivot.getRange("A4").values=[["Native PivotTable with cached records. In Excel, right-click and Refresh after edits."]];
pivot.getRange("A6:B6").values=[["Store","Total revenue AUD"]];
data.by_store.forEach((s,i)=>pivot.getRange(`A${i+7}:B${i+7}`).values=[[s.store,s.revenue_cents/100]]);
pivot.getRange("A10:B10").values=[["Grand Total",data.summary.revenue_cents/100]];
pivot.getRange("B7:B10").setNumberFormat('"$"#,##0.00');
pivot.getRange("A12").values=[["The .xlsx contains no embedded macros. Import RefreshDashboard.bas into an .xlsm copy."]];
pivot.getRange("A14").values=[["Pivot cache XML was checked; native Excel refresh and VBA execution remain unverified."]];
pivot.getRange("A1:A16").format.columnWidth=27;
pivot.getRange("B1:B16").format.columnWidth=25;
pivot.getRange("C1:F16").format.columnWidth=16;
header(pivot,"A6:B6");
wb.recalculate();
// Test recalculation without leaving temporary edits in the delivered workbook.
const original=orders.getRange("G6").values[0][0];
const originalRevenue=dash.getRange("B7").values[0][0];
orders.getRange("G6").values=[[original+100]];
wb.recalculate();
if(Math.abs(dash.getRange("B7").values[0][0]-originalRevenue-1)>0.001) throw Error("Revenue did not recalculate");
orders.getRange("G6").values=[[original]];
wb.recalculate();
const values=dash.getRange("B6:B9").values.map(r=>r[0]);
if(values[0]!==1200||Math.abs(values[1]-data.summary.revenue_cents/100)>0.001||Math.abs(values[3]-data.summary.otif_rate)>1e-10) throw Error("Workbook reconciliation failed");
const errors=await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:20},summary:"Formula error scan"});
await fs.mkdir(path.join(root,"build"),{recursive:true});
await fs.writeFile(path.join(root,"build/formula_scan.json"),JSON.stringify(errors));
console.log(errors.ndjson);
for(const [sheetName,range] of [["Dashboard","A1:F29"],["Orders","A1:N15"],["Pivot","A1:F16"]]) {
  const image=await wb.render({sheetName,range,scale:1.5,format:"png"});
  await fs.writeFile(path.join(root,`build/${sheetName}.png`),new Uint8Array(await image.arrayBuffer()));
}
const exported=await SpreadsheetFile.exportXlsx(wb);
await exported.save(path.join(root,"excel/Retail_Operations.xlsx"));
console.log(JSON.stringify({orders:values[0],revenue:values[1],otif:values[3],perturbation_test:"passed"}));
