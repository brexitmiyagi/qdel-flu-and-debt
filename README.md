# qdel-flu-and-debt

Model and data behind my Seeking Alpha piece on QuidelOrtho (QDEL), "The $175 Million Facility Its 10-Qs Stopped Mentioning". I rate it a Hold, with a weighted value of $7.63 to $8.13 against the December 18, 2026 close of $8.17.

QuidelOrtho sells US receivables to Wells Fargo and PNC and doesn't publish how much. I estimated it from receivable days. The estimate sits close to the facility's limit until mid-2025 and drops after that. The rest of the repo is the cash walk, the valuation and the loan marks.

## How to run it

Python 3, no extra packages, any folder.

    python scripts/tieout.py

That one checks 45 numbers from the article against the model and stops if one is off. To rerun the valuation at another share price, or with another guess for the facility:

    QDEL_PRICE=7.95 python scripts/cash_and_value.py
    QDEL_USE=100 python scripts/cash_and_value.py

results/ has the output from my run on December 22, 2026.

## Scripts

- receivables_and_lenders.py has the facility: its history, receivable days for QuidelOrtho, Ortho, Quidel and five peers, the 55.7-day baseline, the gap in dollars by quarter, how much the facility could hold, and the term loan marks.
- cash_and_value.py has the cash walk from adjusted EBITDA to free cash flow, the 2027 estimate, liquidity and covenants by quarter, and the valuation with its three cases and weights.
- model.py builds the 2027 EBITDA number the valuation starts from.
- customer_paths.py sizes what happens if the Sofia 2 Flu + SARS combo can't be sold ($55 million of 2027 revenue).
- core_diagnostics.py has growth outside China, Point of Care and donor screening.
- poc_sale.py has the Point of Care sale math.
- what_the_price_says.py works out the multiple the stock traded at around each piece of news. model.py uses it as a cross-check.
- tieout.py is the check described above.

model.xlsx is the same valuation in a spreadsheet with live formulas, before the $23 million for the facility comes off.

## Data

Every file in data/ says where its rows came from, or it's listed here.

- receivables_history.csv, peer_receivable_days.csv: SEC XBRL company facts
- rpa_events.csv, rpa_disclosure_benchmarks.csv: the facility's history and what other companies disclose, from the filings
- cash_flow_statements.csv, cash_flow_history.csv, balance_sheet_q3_2026.csv, segments_quarterly.csv, nonrecurring_items_history.csv, restructuring_detail.csv, guidance_history.csv, debt_maturities.csv, ebitda_interest_ltm.csv, respiratory_revenue.csv: typed from QuidelOrtho's 10-K, 10-Qs and releases
- credit_agreement.csv: the August 2025 credit agreement and Amendment No. 1
- loan_marks_nport.csv, loan_marks_nport_monthly.csv, loan_marks_same_fund.csv: fund N-PORT filings, with accession numbers
- peers_sa.csv, peers_leverage_sa.csv: Seeking Alpha, December 18, 2026
- prices_2026.csv: daily closes from Yahoo Finance's chart data, checked against Seeking Alpha for December 18
- replacement_paths.csv: distributor list prices and Medicare rates, with the date I looked at each
- chart_*.csv: the data behind the line charts

## Things to be careful with

The facility number is my estimate and the company hasn't confirmed any of it. The baseline is Ortho's days before the facility (59.0) and Quidel's in 2018 and 2019 (46.1), weighted by 2024 revenue. One quarter on its own is noisy. Q1 2023 comes out at $243 million against a $150 million limit, so other things are in there. The limit also went up again in May 2026, which is odd for a facility I think is mostly empty. I left Q2 2022 out because the merger closed on May 27 and that quarter only has about five weeks of Ortho's revenue.

The $23 million I count as debt is the average gap since Q3 2025. At $100 million the weighted value would be $6.73.

The 60/20/20 weights, the 10.7% cost of equity, the split of cloud and restructuring costs, and the $150 million a year of instruments are my judgement.

The $934.5 million due in 2030 is the schedule in the FY2025 10-K. The company has drawn more on the revolver and Term Loan A since, so the real number is higher. The refinancing case is counted at zero either way.

The October loan marks come from one fund.

Stock pay is a cost in the valuation. In the cash walk it gets added back because no cash goes out.

A Point of Care sale is a press report from June 2026. The 30% and 40% margins are my range.

## Main sources

- FY2025 10-K https://www.sec.gov/Archives/edgar/data/1906324/000190632426000008/qdel-20251228.htm
- Q3 2026 10-Q https://www.sec.gov/Archives/edgar/data/1906324/000190632426000042/qdel-20260927.htm
- Q3 2026 release https://www.sec.gov/Archives/edgar/data/1906324/000190632426000040/qdel9272026ex991earningsre.htm
- Credit agreement https://www.sec.gov/Archives/edgar/data/1906324/000119312525185355/d912844dex101.htm
- Amendment No. 1 https://www.sec.gov/Archives/edgar/data/1906324/000190632426000036/exhibit101amendmentno1.htm
- Ortho FY2021 10-K https://www.sec.gov/Archives/edgar/data/1828443/000095017022003035/ocdx-20220102.htm

## Corrections

None so far.

Not investment advice.
