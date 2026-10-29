// mongosh "$MONGODB_URI" --file mongodb/setup.js
// Uses a dedicated demo database; refuses to overwrite existing collections.
const lab = db.getSiblingDB("retail_operations_lab");
for (const name of ["stores", "products", "orders", "order_lines"]) {
  if (lab.getCollectionNames().includes(name)) throw new Error(`Collection ${name} already exists; use a fresh demo database.`);
}
lab.createCollection("stores", {validator: {$jsonSchema: {bsonType: "object", required: ["store_id", "store"], properties: {store: {bsonType: "string"}}}}});
lab.createCollection("products", {validator: {$jsonSchema: {bsonType: "object", required: ["sku", "category", "cost_cents"], properties: {sku: {bsonType: "string"}, cost_cents: {bsonType: ["int", "long"], minimum: 0}}}}});
lab.createCollection("orders", {validator: {$jsonSchema: {bsonType: "object", required: ["order_id", "store_id", "order_date", "promised_date", "delivered_date"], properties: {order_id: {bsonType: "string"}, order_date: {bsonType: "string", pattern: "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}}}}});
lab.createCollection("order_lines", {validator: {$and: [
  {$jsonSchema: {bsonType: "object", required: ["line_id", "order_id", "sku", "ordered_qty", "shipped_qty", "unit_price_cents"], properties: {
    ordered_qty: {bsonType: ["int", "long"], minimum: 1}, shipped_qty: {bsonType: ["int", "long"], minimum: 0}, unit_price_cents: {bsonType: ["int", "long"], minimum: 0}}}},
  {$expr: {$lte: ["$shipped_qty", "$ordered_qty"]}}
]}});
lab.stores.createIndex({store_id: 1}, {unique: true});
lab.products.createIndex({sku: 1}, {unique: true});
lab.orders.createIndex({order_id: 1}, {unique: true});
lab.order_lines.createIndex({line_id: 1}, {unique: true});
lab.order_lines.createIndex({order_id: 1});
print("Schema and indexes ready for mongoimport.");
