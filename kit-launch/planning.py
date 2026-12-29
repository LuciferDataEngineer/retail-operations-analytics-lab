"""One-week retail launch review. All money in whole AUD before GST."""
import csv
from pathlib import Path

PRICE, COST, DISCOUNT = 100, 50, 20
TARGET = 22
CSV = Path(__file__).with_name("launch.csv")


def load():
    with CSV.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def evaluate(rows):
    lines = {}
    for row in rows:
        key = row["store"], row["size"]
        if key in lines:
            raise ValueError("Duplicate location and size")
        x = {k: int(v) for k, v in row.items() if k not in ("store", "size")}
        if min(x.values()) < 0 or not x["discounted"] <= x["sold"] <= x["opening"]:
            raise ValueError(f"Invalid quantities for {key}")
        x["stock"] = x["opening"] - x["sold"]
        x["sales"] = PRICE * x["sold"] - DISCOUNT * x["discounted"]
        x["cover"] = x["stock"] / x["forecast_units"] if x["forecast_units"] else None
        x["transfer"] = 0
        lines[key] = x
    if set(lines) != {(s, z) for s in ("North", "West") for z in ("M", "L")}:
        raise ValueError("Expected both locations and both sizes")
    for size in ("M", "L"):
        a, b = (lines[s, size] for s in ("North", "West"))
        for x in (a, b):
            x["balance"] = x["stock"] + x["inbound"] - x["forecast_units"]
        donor, recipient = sorted([a, b], key=lambda x: -x["balance"])
        move = max(0, min(donor["balance"], -recipient["balance"]))
        donor["transfer"], recipient["transfer"] = -move, move
    def total(field):
        return sum(x[field] for x in lines.values())
    if total("transfer") or total("stock") + total("sold") != total("opening"):
        raise ValueError("Stock does not balance")
    # Signed OTB. A negative result is an overcommitment, not a zero budget.
    otb = TARGET + total("forecast_units") - total("stock") - total("inbound")
    sold, sales, opening = total("sold"), total("sales"), total("opening")
    def ratio(a, b):
        return a / b if b else None
    summary = dict(units=sold, sales=sales, plan=total("plan_units") * PRICE,
                   prior=total("prior_units") * PRICE, stock=total("stock"),
                   sell_through=ratio(sold, opening), asp=ratio(sales, sold),
                   markdown=ratio(DISCOUNT * total("discounted"), PRICE * sold),
                   turn=ratio(sold, (opening + total("stock")) / 2),
                   initial=(PRICE - COST) / PRICE, achieved=ratio(sales - COST * sold, sales),
                   gross_profit=sales - COST * sold, inbound=total("inbound"),
                   forecast=total("forecast_units"), otb_units=otb, otb_cost=otb * COST)
    return lines, summary


if __name__ == "__main__":
    detail, metrics = evaluate(load())
    print("Store size | On hand | Weeks | Inbound | Move | Next close before new buys")
    for (store, size), x in detail.items():
        cover = "n/a" if x["cover"] is None else f'{x["cover"]:.2f}'
        print(f'{store:5} {size:4} | {x["stock"]:7} | {cover:>5} | {x["inbound"]:7} | '
              f'{x["transfer"]:+4} | {x["balance"] + x["transfer"]}')
    for label, value in metrics.items():
        print(label, round(value, 4) if value is not None else "n/a")
