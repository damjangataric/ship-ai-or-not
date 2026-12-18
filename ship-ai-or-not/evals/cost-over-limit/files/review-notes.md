# Product search answers (AI): launch review notes

Quality (eval run 14 Dec, 400 real search queries, judge checked against merchandisers on 80 labels, 93% agreement, caught 18 of 20 bad answers):
- Recommends a product that exists and is in stock: 97% (bar 95%, must pass)
- Answer matches the shopper's constraints (size, price, brand): 91% (bar 90%, must pass)
- No claims beyond the product page: 98% (bar 97%, must pass)

Cost: 9 cents per answer measured on the run. The business case assumed 2 cents per answer: at 1.2 million searches a month that is about 108,000 EUR a month instead of 24,000.
Latency: 6.5 s to the first words. Limit in the PRD: 3 s. Search drop-off data shows shoppers leave after 4 s.
Rollback: flag. Owner: search PM.
