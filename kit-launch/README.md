# Kit launch · Week one trading review

*AI-assisted portfolio simulation. Both stores, the shirts, prices and all transactions are fictional. Amounts are AUD excluding GST.*

**Move 10 medium shirts from West to North before the next fixture. Keep the full price on medium.** North has half a week of stock left. West has almost three weeks. If the transfer arrives before the rush, both stores can cover next week’s expected demand. Confirm the four large shirts already on order before placing another order.

## Why sales missed plan

| Store | Sales | Plan | Comparable launch last year | Gap to plan |
|:--|--:|--:|--:|--:|
| North | $3,000 | $2,800 | $2,600 | +$200 |
| West | $1,320 | $1,800 | $1,400 | −$480 |
| **Total** | **$4,320** | **$4,600** | **$4,000** | **−$280** |

Sales finished **6.1% below plan and 8.0% above last year**. Two fewer units than planned explain $200 of the shortfall. The remaining $80 came from selling four large shirts at West for $80 each instead of $100.

At $50 cost per shirt, initial gross margin was 50%. Actual gross profit was $2,120, or **49.1%** of net sales. The markdown cost 1.8% of ticket value on units sold. Average selling price was $98.18. Sales of 44 from 100 opening units give 44% sell-through and 0.56 stock turns for the week, using average opening and closing units.

## Where to move stock

| Store and size | Sold | On hand | Weeks of cover | Inbound | Move | Next close before new buys |
|:--|--:|--:|--:|--:|--:|--:|
| North M | 20 | 10 | 0.50 | 0 | +10 | 0 |
| West M | 8 | 22 | 2.75 | 0 | −10 | 4 |
| North L | 10 | 10 | 1.00 | 4 | 0 | 4 |
| West L | 6 | 14 | 2.33 | 0 | 0 | 8 |

Next week repeats launch demand as a starting assumption. Cover divides on-hand units by forecast demand before receipts. The transfer raises North M to 1.00 week and leaves West M with 1.50 weeks. A 20% discount on those ten shirts would give up $200 if all ten could sell at full price. Check freight cost and expected demand before moving them. The $200 is conditional on full-price demand.

## Buying limit

**22 target closing units + 44 forecast sales − 56 on hand − 4 committed receipts = 6 units open to buy, or $300 at cost.** The transfer nets to zero. Prioritise North M for the six units if demand holds and the supplier can deliver in time. Recheck after the fixture. If eight extra North M units are already inbound, move only two and review the two-unit overcommitment with Buying.

## Reproduce

[Launch inputs](launch.csv) · [Calculation](planning.py) · [Five checks](test_planning.py)

Run in this folder with Python 3.9 or later. No external packages are required.

```sh
python3 -B planning.py
python3 -B -m unittest -v
```

Plan and prior units use the same $100 ticket price. No returns or receipts occurred in week one. The target is half a week of cover across the chain. All receipts and moves in the scenario arrive before demand. The model rejects invalid unit counts and repeated store-size rows. Negative buying capacity stays visible. A zero forecast leaves cover undefined.
