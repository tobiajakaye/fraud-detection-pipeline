-- Interview Q5/Q6 in practice: LEFT JOIN so accounts with zero activity stay in the analysis.
-- PaySim has no customer table, so build an account table from destination accounts
-- and define a segment from the account prefix (C = customer, M = merchant).
DROP TABLE IF EXISTS accounts;
CREATE TABLE accounts AS
SELECT DISTINCT name_dest AS account_id,
       CASE WHEN name_dest LIKE 'M%' THEN 'merchant' ELSE 'customer' END AS segment
FROM transactions;

SELECT a.segment,
       COUNT(DISTINCT a.account_id)                AS accounts,
       COUNT(t.step)                               AS txn_count,
       COALESCE(SUM(t.amount), 0)                  AS total_amount,
       COALESCE(SUM(t.is_fraud), 0)                AS fraud_count,
       ROUND(100.0 * COALESCE(SUM(t.is_fraud),0) / NULLIF(COUNT(t.step),0), 4) AS fraud_rate_pct
FROM accounts a
LEFT JOIN transactions t ON t.name_dest = a.account_id   -- keeps accounts with no txns
GROUP BY a.segment;
-- Note COUNT(DISTINCT account_id): the join repeats an account once per transaction.
