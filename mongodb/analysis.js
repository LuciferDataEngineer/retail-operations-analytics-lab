// MongoDB 5.0+; integer cents, order-level grain, deterministic monthly ranking.
const lab = db.getSiblingDB("retail_operations_lab");
const facts = [
  {$lookup: {from: "order_lines", localField: "order_id", foreignField: "order_id", as: "lines"}},
  {$lookup: {from: "stores", localField: "store_id", foreignField: "store_id", as: "store_doc"}},
  {$unwind: "$store_doc"},
  {$set: {store: "$store_doc.store", month: {$substrBytes: ["$order_date", 0, 7]},
    revenue_cents: {$sum: {$map: {input: "$lines", as: "l", in: {$multiply: ["$$l.shipped_qty", "$$l.unit_price_cents"]}}}},
    in_full: {$and: [{$gt: [{$size: "$lines"}, 0]}, {$allElementsTrue: [{$map: {input: "$lines", as: "l", in: {$eq: ["$$l.shipped_qty", "$$l.ordered_qty"]}}}]}]}}},
  {$set: {otif: {$cond: [{$and: ["$in_full", {$lte: ["$delivered_date", "$promised_date"]}]}, 1, 0]}}}
];
const totals = lab.orders.aggregate([...facts, {$group: {_id: null, orders: {$sum: 1}, revenue_cents: {$sum: "$revenue_cents"}, otif_orders: {$sum: "$otif"}}}]).toArray();
printjson({totals});
printjson(lab.orders.aggregate([...facts,
  {$group: {_id: "$store", orders: {$sum: 1}, revenue_cents: {$sum: "$revenue_cents"}, otif_orders: {$sum: "$otif"}}},
  {$set: {otif_rate: {$divide: ["$otif_orders", "$orders"]}}}, {$sort: {otif_rate: 1}}
]).toArray());
printjson(lab.orders.aggregate([...facts,
  {$group: {_id: {month: "$month", store: "$store"}, revenue_cents: {$sum: "$revenue_cents"}}},
  {$set: {month: "$_id.month", store: "$_id.store"}},
  {$setWindowFields: {partitionBy: "$month", sortBy: {revenue_cents: -1}, output: {revenue_rank: {$denseRank: {}}}}},
  {$sort: {month: 1, revenue_rank: 1, store: 1}}
]).toArray());
if (totals.length !== 1 || totals[0].orders !== 1200 || totals[0].revenue_cents !== 23050925 || totals[0].otif_orders !== 560) {
  // Update the reference constants only when deliberately changing seed/data generation.
  throw new Error("Reconciliation failed. Compare totals with data/results.json.");
}
