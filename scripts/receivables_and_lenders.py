# The receivables facility over time, the term loans month by month, and the restructuring promises against EBITDA.
import csv, os, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data')
rd = lambda f: list(csv.DictReader(open(os.path.join(D, f))))

print('1. Receivables purchase agreement: the events')
for e in rd('rpa_events.csv'):
    print(f"   {e['date']:10} limit ${e['limit_musd']:>4}m  {e['event']}")

print('\n2. Receivables by quarter (days = receivables / quarterly revenue x 91)')
print('   quarter      revenue  receivables  days  cash from receivables  operating cash flow')
Q = rd('receivables_history.csv')
for r in Q:
    days = float(r['receivables']) / float(r['revenue']) * 91
    r['days'] = days
    ce = f"{float(r['ar_change_cash_effect']):+8.1f}" if r['ar_change_cash_effect'] else '        '
    cf = f"{float(r['cfo']):+8.1f}" if r['cfo'] else ''
    print(f"   {r['quarter_end']}  {float(r['revenue']):7.1f}  {float(r['receivables']):10.1f}  {days:5.1f}  {ce}               {cf}")
q1_23 = [r for r in Q if r['quarter_end'] == '2023-04-02'][0]; q4_22 = [r for r in Q if r['quarter_end'] == '2023-01-01'][0]
q3_25 = [r for r in Q if r['quarter_end'] == '2025-09-28'][0]; q2_25 = [r for r in Q if r['quarter_end'] == '2025-06-29'][0]
print(f"\n   Quarter the limit doubled (Mar 31 2023, two days before quarter-end): days {q4_22['days']:.1f} -> {q1_23['days']:.1f}; receivables "
      f"{float(q4_22['receivables']):.1f} -> {float(q1_23['receivables']):.1f}; cash from receivables {q1_23['ar_change_cash_effect']} of operating cash flow {q1_23['cfo']}")
print(f"   Quarter the new credit agreement closed (Aug 21 2025): days {q2_25['days']:.1f} -> {q3_25['days']:.1f}; cash from receivables {q3_25['ar_change_cash_effect']}")
avg_mid = st.mean(r['days'] for r in Q if '2023-04-02' <= r['quarter_end'] <= '2025-06-29')
avg_new = st.mean(r['days'] for r in Q if r['quarter_end'] >= '2025-09-28')
print(f"   average days Q1 2023 to Q2 2025: {avg_mid:.1f}; since Q3 2025: {avg_new:.1f}; at today's revenue each day is about ${618.9/91:.1f}m")

px = {}
for r in rd('prices_2026.csv'): px[r['date'][:7]] = (r['date'], float(r['QDEL']))
print('\n2b. Receivable days against peers (same formula, SEC XBRL)')
PD = collections.defaultdict(list)
for r in rd('peer_receivable_days.csv'): PD[r['company']].append((r['quarter_end'], float(r['receivable_days'])))
for n, v in PD.items():
    a = [d for e, d in v if '2023-01-01' <= e <= '2025-06-30']; b = [d for e, d in v if e >= '2025-07-01']
    print(f"   {n:42} 2023 to mid-2025 avg {st.mean(a) if a else float('nan'):5.1f}   since {st.mean(b) if b else float('nan'):5.1f}   range {min(d for _, d in v):.1f}-{max(d for _, d in v):.1f}")
peers = [n for n in PD if n not in ('QuidelOrtho', 'Ortho Clinical Diagnostics (pre-merger)', 'Quidel (pre-merger)')]
print(f"   peer median of averages 2023 to mid-2025: {st.median(st.mean(d for e, d in PD[n] if '2023-01-01' <= e <= '2025-06-30') for n in peers):.1f}")

qd = st.mean(d for _, d in PD['Quidel (pre-merger)'])
ow = (1427.2 + 522.0 + 115.1) / (1427.2 + 522.0 + 115.1 + 694.6 + 24.0)   # FY2024 revenue: Labs, IH, donor (Ortho heritage) vs Point of Care, molecular (Quidel heritage)
base = ow * 59.0 + (1 - ow) * qd
print(f"   merger-mix baseline: Ortho before the facility 59.0 days x {ow:.0%} + Quidel 2018-19 average {qd:.1f} days x {1-ow:.0%} = {base:.1f} days; QuidelOrtho 2023-mid-2025 sat {base - avg_mid:.1f} days below it")
print("   Becton Dickinson sells receivables too ($393m derecognized at Dec 31 2025 per its XBRL), so its 46.9 days is already lowered by factoring")
# How much could the facility hold? Eligible US receivables less a reserve. North America revenue FY2025 1488.9.
H = {r['item']: float(r['value_musd']) for r in rd('cash_flow_history.csv')}
na_q = H['north_america_revenue_fy2025'] / 4
for days in (50, 59):
    for haircut in (0.25, 0.35):
        print(f"   eligible-pool estimate: US receivables at {days} days {na_q*days/91:.0f}m, less {haircut:.0%} reserve and ineligibles = {na_q*days/91*(1-haircut):.0f}m")
gap_days = avg_new - avg_mid
print(f"   the 2023-mid-2025 shortfall against today's days, {gap_days:.1f} days at ${618.9/91:.1f}m = {gap_days*618.9/91:.0f}m; Ortho's drop in the quarter the facility started, {59.0-42.3:.1f} days at ${487.0/91:.1f}m = {(59.0-42.3)*487.0/91:.0f}m")

print('\n3b. The same fund through time (public N-PORT filings are quarterly for most funds)')
for r in rd('loan_marks_same_fund.csv'):
    m = r['period_end'][:7]; s_ = px.get(m, ('', None))[1]
    print(f"   {r['fund'][:40]:40} {r['period_end']} {r['tranche']:12} {float(r['price_pct_par']):6.2f}   QDEL {s_ if s_ else ''}")

print('\n3. Term loans month by month (median of the fund marks in N-PORT filings) against the stock')
px = {}
for r in rd('prices_2026.csv'): px[r['date'][:7]] = (r['date'], float(r['QDEL']))
g = collections.defaultdict(list)
for r in rd('loan_marks_nport_monthly.csv'):
    g[(r['period_end'][:7], 'TLA' if r['maturity'].startswith('2030') else 'TLB')].append(float(r['price_pct_par']))
months = sorted({k[0] for k in g if k[0] >= '2025-12'})
print('   month     Term Loan A (n)   Term Loan B (n)   QDEL')
for m in months:
    a = g.get((m, 'TLA')); b = g.get((m, 'TLB'))
    s = px.get(m, ('', None))[1]
    print(f"   {m}   {st.median(a) if a else float('nan'):6.2f} ({len(a) if a else 0})     {st.median(b) if b else float('nan'):6.2f} ({len(b) if b else 0})     {s if s else ''}")
print('   The credit agreement gives lenders annual (90 days) and quarterly (45 days) statements and quarterly compliance certificates; no monthly reporting.')

print('\n3c. Instruments placed against Labs and Immunohematology revenue')
for y in ('2023', '2024', '2025'):
    print(f"   {y}: placed {H['instrument_transfers_fy'+y]:.1f}m, Labs+IH revenue {H['labs_ih_revenue_fy'+y]:.1f}m ({H['instrument_transfers_fy'+y]/H['labs_ih_revenue_fy'+y]:.1%})")
print(f"   2023-2025 placed {sum(H['instrument_transfers_fy'+y] for y in ('2023','2024','2025')):.1f}m while Labs+IH revenue rose {H['labs_ih_revenue_fy2025']-H['labs_ih_revenue_fy2023']:.1f}m ({(H['labs_ih_revenue_fy2025']/H['labs_ih_revenue_fy2023'])**0.5-1:.1%} a year)")
print(f"   9M 2026: placed 115.8m (9M 2025 118.5m); Labs+IH 9M revenue 1503.7m (9M 2025 1519.3m)")

print('\n4. Restructuring promises against adjusted EBITDA')
for line in ('Optimization Plan (Q2 2025): ~$100m of charges through 2027 ($36.7m incurred); ~$50m of net savings through 2027',
             'New program (Q4 2026): $30-35m of charges in Q4 2026; "over $80 million in annual savings in 2027"',
             'Adjusted EBITDA: 2023 723.2, 2024 542.9, 2025 597.0; 2026 guide midpoint 650 (Feb) -> 622.5 (May) -> 550 (Aug) -> 542.5 (Nov)',
             'Seeking Alpha consensus 2027 527.8, 2028 542.2: the Street gives the promised savings little credit'):
    print('   ' + line)

# 5. The gap to the merger-mix baseline in dollars, quarter by quarter (baseline less actual days, times revenue a day)
import csv as _c, os as _o
_h = list(_c.DictReader(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'data', 'receivables_history.csv'))))
print('\n5. Gap to the 55.7-day baseline, $m (one quarter is noisy; Q2 2022 left out, Ortho was in revenue for five weeks only)')
_g = {}
for _r in _h[1:]:
    _v = float(_r['revenue']); _g[_r['quarter_end']] = (55.7 - float(_r['receivables']) / _v * 91) * _v / 91
    print(f"   {_r['quarter_end']}  {_g[_r['quarter_end']]:6.0f}")
def _a(x, y):
    z = [v for k, v in _g.items() if x <= k <= y]; return sum(z) / len(z)
print(f"   averages: Q3-Q4 2022 {_a('2022-10-01','2023-01-31'):.0f} (limit 75); Q1 2023-Q2 2025 {_a('2023-04-01','2025-06-30'):.0f} (limit 150); Q3 2025-Q3 2026 {_a('2025-09-01','2026-10-01'):.0f} (limit 150, then 175)")
