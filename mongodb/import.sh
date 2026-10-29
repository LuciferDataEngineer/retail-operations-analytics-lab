#!/usr/bin/env sh
set -eu
: "${MONGODB_URI:?Set MONGODB_URI to your local demo MongoDB connection string}"
for collection in stores products orders order_lines; do
  mongoimport --uri "$MONGODB_URI" --db retail_operations_lab --collection "$collection" --file "data/$collection.jsonl" --stopOnError
done
