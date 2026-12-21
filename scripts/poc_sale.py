# What a sale of the Point of Care business does to the debt and the equity.
# The $1.5B is the FT's reported valuation from June 2026, not a signed deal. POC margins aren't disclosed,
# so I show the break-even and a range instead of picking one.
import os, csv
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data')
b = {r['item']: float(r['musd']) for r in csv.DictReader(open(os.path.join(D, 'balance_sheet_q3_2026.csv')))}
q = list(csv.DictReader(open(os.path.join(D, 'ebitda_interest_ltm.csv'))))
poc = {r['fiscal_quarter']: float(r['point_of_care_musd']) for r in csv.DictReader(open(os.path.join(D, 'respiratory_revenue.csv')))}
ebitda = sum(float(r['adj_ebitda_musd']) for r in q)
net = b['term_loan_a'] + b['term_loan_b'] + b['revolver_drawn'] + b['other_borrowings'] - b['cash']
sh = b['shares_outstanding_m']; price = b['price_dec18']
ev_mult = (sh * price + net) / ebitda
ltm_poc = poc['2025Q4'] + poc['2026Q1'] + poc['2026Q2'] + poc['2026Q3']
rev_mult = b['poc_reported_sale_value'] / b['poc_revenue_2025']
print(f'POC revenue 2025 {b["poc_revenue_2025"]:.1f}m; last four quarters {ltm_poc:.1f}m ({ltm_poc / b["poc_revenue_2025"] - 1:+.1%})')
print(f'$1.5B was {rev_mult:.2f}x 2025 POC revenue; the same multiple on LTM revenue is {rev_mult * ltm_poc:,.0f}m')
for price_poc in (rev_mult * ltm_poc, b['poc_reported_sale_value']):
    left = net - price_poc
    be = ebitda - left / (net / ebitda)
    print(f'sale at {price_poc:,.0f}m (before tax and fees): net debt {net:,.0f} -> {left:,.0f}m. '
          f'Leverage only fails to fall if POC earns over {be:,.0f}m of EBITDA = {be / ltm_poc:.0%} of its revenue '
          f'(whole company margin is {ebitda / sum(float(r["revenue_musd"]) for r in q):.0%})')
    print(f'   the buyer is paying more than the {ev_mult:.2f}x the market puts on all of QuidelOrtho unless POC EBITDA tops {price_poc / ev_mult:,.0f}m ({price_poc / ev_mult / ltm_poc:.0%} margin)')
    print(f'   every $100m of price is ${100 / sh:.2f} a share of debt that goes away')
