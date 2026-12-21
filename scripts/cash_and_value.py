# The cash side, built from the cash flow statements line by line, and the equity valued on its own cash flow.
# Every judgement input is labelled. The 2027E adjusted EBITDA comes from model.py.
import csv, os, runpy, io, contextlib, statistics as st
PX = float(os.environ.get('QDEL_PRICE', '8.17'))   # share price; set QDEL_PRICE on submission day to refresh every price-dependent number
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data')
C = {r['line']: r for r in csv.DictReader(open(os.path.join(D, 'cash_flow_statements.csv')))}
K = {r['item']: float(r['value']) for r in csv.DictReader(open(os.path.join(D, 'credit_agreement.csv')))}
H = {r['item']: float(r['value_musd']) for r in csv.DictReader(open(os.path.join(D, 'cash_flow_history.csv')))}
with contextlib.redirect_stdout(io.StringIO()):
    M = runpy.run_path(os.path.join(HERE, 'model.py'))
E27, ND, SH = M['e27'], M['NET_DEBT'], M['SHARES']
v = lambda k, p: float(C[k][p] or 0)

# ---------------- 1. the walk from adjusted EBITDA to free cash flow ----------------
def walk(p):
    noncash_adj = sum(v(k, p) for k in ('noncash_goodwill_impairment', 'noncash_asset_impairment', 'noncash_restructuring_asset_writeoff',
                                         'noncash_loss_on_extinguishment', 'noncash_cloud_amortization'))
    inv_other = v('inventories', p) + v('instrument_transfers_to_ppe', p)
    L = [('Adjusted EBITDA', v('adjusted_ebitda', p), 'start'),
         ('Interest expense', -v('interest_expense', p), 'recurring'),
         ('Tax (provision, deferred, payable change)', -v('tax_provision', p) + v('deferred_tax', p) + v('income_tax_payable', p), 'recurring'),
         ('Stock pay (expensed in adjusted EBITDA, no cash)', v('stock_based_comp', p), 'recurring'),
         ('Cash part of charges left out of adjusted EBITDA', -v('adjustments_excluded_from_adj_ebitda', p) + noncash_adj, 'one-off'),
         ('Grifols termination paid', v('grifols_termination_paid', p), 'one-off'),
         ('Other non-cash', v('other_noncash', p), 'recurring'),
         ('Instruments built and placed (inventory moved to fixed assets)', -v('instrument_transfers_to_ppe', p), 'recurring'),
         ('Other inventory', inv_other, 'working capital'),
         ('Receivables', v('accounts_receivable', p), 'working capital'),
         ('Payables', v('accounts_payable', p), 'working capital'),
         ('Accrued payroll', v('accrued_payroll', p), 'working capital'),
         ('Other liabilities (accruals, deferred revenue)', v('other_liabilities', p), 'working capital'),
         ('Prepaid and other assets', v('prepaid_and_other_assets', p), 'working capital')]
    cfo = sum(x for _, x, _ in L)
    assert abs(cfo - v('cfo', p)) < 0.2, (p, cfo)
    return L, cfo
print('1. Adjusted EBITDA to free cash flow, $m (ties to the cash flow statement)')
W = {}
for p, lab in (('fy2025', 'FY2025'), ('nine_m_2026', '9M 2026')):
    L, cfo = walk(p); W[p] = L
    print(f'\n  {lab}')
    for k, x, t in L: print(f'    {k:62} {x:8.1f}   {t}')
    print(f'    {"= operating cash flow":62} {cfo:8.1f}\n    {"capex":62} {v("capex", p):8.1f}\n    {"= free cash flow":62} {cfo+v("capex", p):8.1f}')
    eng = sum(x for _, x, t in L if t in ('start', 'recurring')) + v('capex', p)
    drag = sum(x for _, x, t in L if t in ('one-off', 'working capital'))
    print(f'    recurring engine (EBITDA less interest, tax, instruments and capex, plus stock pay) {eng:7.1f}; one-offs and working capital {drag:7.1f}')
    print(f'    recurring engine with stock pay counted as a cost {eng - v("stock_based_comp", p):7.1f}')
print(f'\n  Optimization Plan: about ${C["optimization_plan_total_charges"]["fy2025"]}m of charges through 2027, ${C["optimization_plan_incurred_to_date"]["fy2025"]}m incurred to date;'
      f' new program $30-35m in Q4 2026. Deferred revenue recognised from the opening balance in 9M 2026: ${C["deferred_revenue_recognised_from_opening_balance"]["nine_m_2026"]}m (revenue with no cash).')

# ---------------- 2. 2027 line by line (judgement inputs) ----------------
F27 = [('Adjusted EBITDA (model.py)', E27),
       ('Interest paid (Q3 2026 expense 55.4 a quarter less ~5.2 a year of non-cash debt costs)', -(55.4 * 4 - 5.2)),
       ('Tax', -15.0),
       ('Stock pay (no cash; charged separately in the valuation)', 45.0),
       ('Charges outside adjusted EBITDA (rest of the Optimization Plan, about $63m, plus ~$15m of other items)', -60.0),
       ('Grifols, second of three years', -20.0),
       ('Other non-cash', 0.0),
       ('Instruments built and placed (FY2025 167.3; 2026 run-rate ~154)', -150.0),
       ('Other inventory (finished goods 358.2 at Sep 27 vs 289.0 at Dec 2025)', 25.0),
       ('Receivables', 0.0),
       ('Payables, payroll, other liabilities (deferred revenue keeps running off)', -30.0),
       ('Prepaid and other assets (cloud implementation spend)', -10.0),
       ('Capex (2026 run-rate)', -115.0)]
fcf27 = sum(x for _, x in F27)
print('\n2. 2027E free cash flow, line by line ($m)'); [print(f'    {k:92} {x:7.1f}') for k, x in F27]; print(f'    {"= 2027E free cash flow":92} {fcf27:7.1f}')
DRAG27 = -60 - 20 + 25 + 0 - 30 - 10
ENGINE27 = fcf27 - DRAG27 - 45.0   # engine with stock pay counted as a cost
print(f'    = reported free cash flow; recurring engine with stock pay as a cost {ENGINE27:.1f}, stock pay {45.0:.1f}, drag {DRAG27:.1f}')

# ---------------- 3. quarters, covenant, maturities ----------------
q = [H['cfo_q1_2026'] - H['capex_q1_2026'], (H['cfo_6m_2026'] - H['cfo_q1_2026']) - (H['capex_6m_2026'] - H['capex_q1_2026']),
     (H['cfo_9m_2026'] - H['cfo_6m_2026']) - (H['capex_9m_2026'] - H['capex_6m_2026']),
     (H['cfo_fy2025'] - H['cfo_9m_2025']) - (H['capex_fy2025'] - H['capex_9m_2025'])]
shift = (fcf27 - sum(q)) / 4; q27 = [x + shift for x in q]
Q4_26 = 40.0     # Q4 2025 was +87.4; the CFO said most of the $30-35m restructuring cash lands in Q4, and buying ahead sits in receivables
SBC_AS_COST = True   # stock pay dilutes shareholders; I count it as a cost, the same way I did in the Alignment Healthcare piece
ADDBACK = 86.0   # cost-savings add-back implied by the CFO's 4.5x (2,816 / 4.5 - 539.3); the agreement caps it at 20% of EBITDA
print(f'\n3. Quarters (2026 seasonality: Q1 {q[0]:.1f}, Q2 {q[1]:.1f}, Q3 {q[2]:.1f}, Q4 2025 {q[3]:.1f}; shifted {shift:+.1f} a quarter)')
print('   quarter    FCF   liquidity  net debt  LTM adj EBITDA  covenant lev  cap   adj EBITDA that breaks the cap')
ebq = {'Q4 2026': 156.5}; sh = [108.7, 129.3, 148.0, 156.5]
for i, s in enumerate(sh): ebq[f'Q{i+1} 2027'] = E27 * s / sum(sh)
ltm = [153.3, 108.7, 129.3, 148.0]; liq, nd = 533.4, ND
for name, f in [('Q4 2026', Q4_26)] + [(f'Q{i+1} 2027', q27[i]) for i in range(4)]:
    liq += f - 19.1; nd -= f; ltm = ltm[1:] + [ebq[name]]
    cov = nd / (sum(ltm) + ADDBACK); breaker = nd / K['max_leverage_relief_to_2028_07_02'] - ADDBACK
    print(f'   {name:8} {f:7.1f} {liq:10.1f} {nd:9.1f} {sum(ltm):15.1f} {cov:11.2f}x {K["max_leverage_relief_to_2028_07_02"]:.2f}x {breaker:12.1f}')
cap_max = (sum(ltm)) * (1 + K['cost_savings_addback_cap_pct_of_ebitda'])
print(f'   the 20% cap allows up to {sum(ltm)*K["cost_savings_addback_cap_pct_of_ebitda"]:.0f}m of add-backs on {sum(ltm):.0f}m; the CFO\'s 4.5x implies about {ADDBACK:.0f}m in use')

# ---------------- 4. the path to 2031 and the step-downs ----------------
# 2028 EBITDA: three sourced points. Low: 2027 held flat. Central: Seeking Alpha consensus for 2028. High: my bridge
# (the rest of the savings, Grifols and donor run-off done, the combo hit settling). Then 2.5% a year.
EB28 = {'low': E27, 'central': H['consensus_ebitda_2028'], 'high': E27 + 26 + 20 - (M['cp']['HIT_SS_MID'] - M['hit_mid'])}
def eb_path(e28): return [E27] + [e28 * 1.025 ** i for i in range(4)]
EB = eb_path(EB28['central'])
# Interest follows the debt. Debt is held at today's size (refinanced), so interest stays at the Q3 2026 run-rate (55.4 x 4),
# plus the cost of the $800m of swaps at 3.6275% that expire on Aug 22 2030, at today's SOFR. A SOFR shift moves the unhedged debt.
INT_RUN = H['interest_expense_q3_2026'] * 4 - (H['interest_expense_fy2025'] - H['interest_paid_fy2025'])   # cash basis: 2025 expense ran 5.2 above interest paid (non-cash debt-cost amortisation)
FLOAT = H['gross_debt_q3_2026'] - H['swaps_expiring_2030'] - H['swaps_expiring_2032']
def int_path(shift=0.0, paid=None):
    roll = H['swaps_expiring_2030'] * (H['sofr_2026_12_17'] + shift * 100 - 3.6275) / 100
    out = []
    for i in range(5):
        x = INT_RUN + shift * FLOAT + (roll * 4.3 / 12 if i == 3 else roll if i == 4 else 0)
        if paid: x -= paid[i] * INT_RUN / H['gross_debt_q3_2026']
        out.append(x)
    return out
INT = int_path()
# Tax: cash taxes were 41.6 in 2024; the 2026 provision runs near 20. I step from 15 to 40 as pre-tax profit rebuilds.
TAX = [15, 25, 30, 35, 40]; SBC = [45] * 5; SBC_CHARGE = [45 if SBC_AS_COST else 0] * 5
# Instruments: gross customer-leased instruments were 906.2 at FY2025 with 3-8 year lives, so ~150-165 a year keeps the base flat. I hold 150.
INSTR = [150] * 5; CAPEX = [115, 115, 120, 120, 125]
print(f'\nInterest path (debt flat at {H["gross_debt_q3_2026"]:.0f}m, Q3 run-rate {INT_RUN:.1f}, 2030 swap roll-off at SOFR {H["sofr_2026_12_17"]}%): ' + ', '.join(f'{x:.1f}' for x in INT))
print(f'2028 EBITDA points: low {EB28["low"]:.1f} (2027 flat), central {EB28["central"]:.1f} (Street), high {EB28["high"]:.1f} (my bridge)')
# The floor rule, applied line by line: a line counts as recurring only if it shows up in all five years since the merger
# (2022-2025 and 9M 2026), and then at its 2026 rate (9M x 4/3).
NR = list(csv.DictReader(open(os.path.join(D, 'nonrecurring_items_history.csv'))))
YRS = ('fy2022', 'fy2023', 'fy2024', 'fy2025', 'nine_m_2026')
print('\nItems the company calls non-recurring, by year ($m; cash lines only count toward the floor)')
NONREC = 0.0
for r in NR:
    every = all(float(r[y]) != 0 for y in YRS) and r['cash'] == 'yes'
    rate = float(r['nine_m_2026']) * 4 / 3
    if every: NONREC += rate
    print(f"   {r['item']:48} " + ' '.join(f"{float(r[y]):6.1f}" for y in YRS) + f"   {'recurring, 2026 rate ' + format(rate, '.1f') if every else 'not every year'}")
EMP = float([r for r in NR if r['item'].startswith('Employee')][0]['nine_m_2026']) * 4 / 3
print(f'   recurring total {NONREC:.1f}. Employee compensation charges (13.7 in 9M 2026, {EMP:.1f} a year) fail the rule; counting them would add {EMP:.1f}')
CLOUD = H['cloud_amortisation_9m_2026'] * 4 / 3                 # cloud implementation, amortisation as a proxy for spend; shows up every year and has risen every year
WCN = -(H['wc_ex_inventory_fy2023'] + H['wc_ex_inventory_fy2024']) / 2                  # normal working capital outside inventory, 2023-2024 average
FLOOR_STOP = round(NONREC + CLOUD + WCN)
# Restructuring: the 10-K says there were no restructuring charges in 2023 or 2024 (2022-2024 was merger integration, finished at end-2025).
# Programs since then: the Optimization Plan (2025-2027, ~$100m) and a new $30-35m program in Q4 2026. Cash share from the restructuring note.
RD = list(csv.DictReader(open(os.path.join(D, 'restructuring_detail.csv'))))
cash9 = sum(float(r['nine_m_2026']) for r in RD if r['cash'] == 'yes'); tot9 = sum(float(r['nine_m_2026']) for r in RD)
cash25 = sum(float(r['fy2025']) for r in RD if r['cash'] == 'yes'); tot25 = sum(float(r['fy2025']) for r in RD)
SHARE = cash9 / tot9
RESTR_CASH = cash9 + 32.5 * SHARE      # 2026: 9M cash-type charges plus the Q4 program at the 9M cash share
print(f'\nRestructuring, integration and other charges: cash-type lines {cash25:.1f} of {tot25:.1f} in 2025 ({cash25/tot25:.0%}), {cash9:.1f} of {tot9:.1f} in 9M 2026 ({SHARE:.0%})')
print(f'   (SEC XBRL PaymentsForRestructuring, 0.4 in 2025 and 4.2 in 9M 2026, covers only the severance reserve)')
print(f'   if programs keep coming at the 2026 pace: {cash9:.1f} + Q4 program 32.5 x {SHARE:.0%} = {RESTR_CASH:.1f}m of cash a year')
FLOOR = round(NONREC + CLOUD + WCN + RESTR_CASH)
# Cloud: amortisation shows up every year, but the company called the 2023 spend ($47m) integration-related, and integration
# ended in 2025. Range 0 (it was all integration) to 35.1 (the 2026 amortisation rate is the spend). Restructuring: 0 to RESTR_CASH.
CORE = NONREC + WCN
RANGES = {'cloud': (0.0, CLOUD), 'restructuring': (0.0, RESTR_CASH)}
FLOOR_C = round(CORE + CLOUD / 2 + RESTR_CASH / 2)
print(f'Central floor: recurring items {NONREC:.1f} + working capital {WCN:.1f} + half of cloud {CLOUD/2:.1f} + half of restructuring {RESTR_CASH/2:.1f} = {FLOOR_C}m')
DRAG = {'central': [DRAG27, -FLOOR_C - 20, -FLOOR_C, -FLOOR_C, -FLOOR_C],
        'no fix (2025 level)': [-218] * 5}
BASE = 'central'
def path(case):
    return [EB[i] - INT[i] - TAX[i] + SBC[i] - INSTR[i] - CAPEX[i] + DRAG[case][i] for i in range(5)]
def case_value(e28='central', shift=0.0, cloud=None, restr=None, ke=None):
    cl = CLOUD / 2 if cloud is None else cloud; rs = RESTR_CASH / 2 if restr is None else restr
    fl = CORE + cl + rs; eb = eb_path(EB28[e28] if isinstance(e28, str) else e28); it = int_path(shift)
    d = [DRAG27, -fl - 20, -fl, -fl, -fl]
    return value([eb[i] - it[i] - TAX[i] + SBC[i] - INSTR[i] - CAPEX[i] + d[i] for i in range(5)], ke or KE)
print('\n4. Free cash flow to 2031 and the covenant step-downs (net debt starts after Q4 2026)')
for case in DRAG:
    f = path(case); nd = ND - Q4_26; levs = []
    for i, x in enumerate(f):
        nd -= x; levs.append(nd / (EB[i] + ADDBACK))
    print(f'   {case:34} FCF ' + ' '.join(f'{x:6.0f}' for x in f) + f'   covenant leverage end-2028 {levs[1]:.2f}x (cap 5.00x), end-2029 {levs[2]:.2f}x (cap 4.25x from Sep 2029)')
ebm = eb_path(EB28['high']); fm = [ebm[i] - INT[i] - TAX[i] + SBC[i] - INSTR[i] - CAPEX[i] + ([DRAG27] + [-CORE - 20] + [-CORE] * 3)[i] for i in range(5)]
nd = ND - Q4_26; levm = []
for i, x in enumerate(fm): nd -= x; levm.append(nd / (ebm[i] + ADDBACK))
print(f'   {"management case":34} FCF ' + ' '.join(f'{x:6.0f}' for x in fm) + f'   covenant leverage end-2028 {levm[1]:.2f}x, end-2029 {levm[2]:.2f}x')
print(f'   2030 maturities {K["maturity_2030"]:.1f}m (TLA and revolver, Aug 2030), after {K["maturity_2027"]+K["maturity_2028"]+K["maturity_2029"]:.1f}m of 2027-2029 amortisation')

# ---------------- 5. valuation on equity cash flow ----------------
BETA_RAW = H['qdel_beta_24m']                # 24 months: QuidelOrtho's own history; 60 months reaches back into pre-merger Quidel and the COVID-testing boom
BETA = 0.67 * BETA_RAW + 0.33               # Blume adjustment toward 1.0
KE = H['treasury_10y_2026_12_18'] / 100 + BETA * H['damodaran_implied_erp_2026_12_01'] / 100
KE60 = H['treasury_10y_2026_12_18'] / 100 + (0.67 * H['qdel_beta_60m'] + 0.33) * H['damodaran_implied_erp_2026_12_01'] / 100
G = 0.02
def pv_raw(f, ke):
    f = [x - SBC_CHARGE[i] for i, x in enumerate(f)]   # stock pay charged as a cost
    return sum(x / (1 + ke) ** (i + 1) for i, x in enumerate(f)) + f[-1] * (1 + G) / (ke - G) / (1 + ke) ** 5
def per_share(f, ke=None): return pv_raw(f, ke or KE) / SH     # can be negative: the cash flow doesn't cover the debt; the equity then trades on option value
def value(f, ke): return max(pv_raw(f, ke), 0) / SH
def flows(e28='central', shift=0.0, cloud=None, restr=None):
    cl = CLOUD / 2 if cloud is None else cloud; rs = RESTR_CASH / 2 if restr is None else restr
    fl = CORE + cl + rs; eb = eb_path(EB28[e28] if isinstance(e28, str) else e28); it = int_path(shift)
    d = [DRAG27, -fl - 20, -fl, -fl, -fl]
    return [eb[i] - it[i] - TAX[i] + SBC[i] - INSTR[i] - CAPEX[i] + d[i] for i in range(5)]
def cash_value(ke=None, **kw): return per_share(flows(**kw), ke)
print(f'\n5. Equity value on its own cash flow (stock pay charged as a cost), {KE:.1%} cost of equity (10y {H["treasury_10y_2026_12_18"]}% + Blume-adjusted beta {BETA:.2f} (raw {BETA_RAW}) x ERP {H["damodaran_implied_erp_2026_12_01"]}%), 2% growth after 2031, debt held at today\'s size')
C = cash_value(); MG = cash_value(e28='high', cloud=0.0, restr=0.0)
print(f'   central (Street 2028 EBITDA, central drag {FLOOR_C}m): {C:+.2f} a share; equity cash flow 2027-2031 ' + ', '.join(f'{x - 45:.0f}' for x in flows()))
print(f'   management case (my 2028 bridge {EB28["high"]:.0f}, programs stop, cloud was integration): {MG:+.2f}')
print(f'   2025 drag repeats: {per_share([x - 218 + (FLOOR_C if i else 0) for i, x in enumerate(flows())]):+.2f}')
mcap = PX * SH; ev = mcap + ND
print(f'   the stub: market value {mcap:.0f}m against net debt {ND:.0f}m; equity is {mcap/ev:.0%} of enterprise value, so a 1% move in EV is {ev*0.01/mcap:.1%} of the equity')
ev_dcf = ND + C * SH
print(f'   enterprise value the central cash flow supports: {ev_dcf:.0f}m, {ev_dcf/E27:.2f}x 2027E EBITDA, against {ev/E27:.2f}x in the market')
def need(**kw):
    lo, hi = 400.0, 900.0
    for _ in range(60):
        m = (lo + hi) / 2
        if cash_value(e28=m, **{k: v for k, v in kw.items() if k != 'ke'}, ke=kw.get('ke')) > PX: hi = m
        else: lo = m
    return m
NEED = need(); NEED_F = need(cloud=0.0, restr=0.0); NEED_H = need(cloud=CLOUD, restr=RESTR_CASH); NEED_13 = need(ke=0.13); NEED_60 = need(ke=KE60)
print(f'   2028 EBITDA that makes ${PX:.2f} fair: {NEED:.0f}m central drag; {NEED_F:.0f}m friendliest drag; {NEED_H:.0f}m harshest; {NEED_13:.0f}m at 13%; {NEED_60:.0f}m at the 60-month beta ({KE60:.1%})')
print(f'   Street 2028: {EB28["central"]:.1f}m; my bridge {EB28["high"]:.1f}m; 2026 guide went 650 -> 622.5 -> 550 -> 542.5 (midpoints, Feb to Nov)')
print('   Grid: value per share before the zero floor, 2028 EBITDA (rows) x steady drag from 2028 (columns)')
DR = (round(CORE), round(CORE + CLOUD / 2), FLOOR_C, round(CORE + CLOUD + RESTR_CASH / 2), round(CORE + CLOUD + RESTR_CASH))
print('   2028 EBITDA ' + ''.join(f'{d:>9}' for d in DR))
GRID = {}
for e in (530.5, 542.2, 560.0, 580.6, 600.0, 620.0, 650.0):
    row = []
    for d in DR:
        eb = eb_path(e); f = [eb[i] - INT[i] - TAX[i] + SBC[i] - INSTR[i] - CAPEX[i] + ([DRAG27, -d - 20] + [-d] * 3)[i] for i in range(5)]
        row.append(per_share(f))
    GRID[e] = row
    print(f'   {e:11.1f} ' + ''.join(f'{x:9.2f}' for x in row))
print(f'   central with required amortisation paid from cash flow: {per_share(paid_down(flows())):+.2f}' if False else '', end='')
amort = [76.3, 77.2, 54.0, 0, 0]
CUM = [sum(amort[:i]) for i in range(5)]
def paid_down(f):
    saved = [INT[i] - int_path(paid=CUM)[i] for i in range(5)]
    return [x - amort[i] + saved[i] for i, x in enumerate(f)]
print(f'   central with required amortisation paid from cash flow: {per_share(paid_down(flows())):+.2f}')
poc_rev27 = 513.7 - 55.0
for price in (1280.0, 1500.0):
    for m in (0.30, 0.40):
        poc_e = poc_rev27 * m; inside = poc_e * (ev / E27)
        print(f'   POC sale at ${price:.0f}m, POC margin {m:.0%} (EBITDA {poc_e:.0f}m, worth {inside:.0f}m at the stock\'s {ev/E27:.2f}x): {(price-inside)/SH:+.2f} a share before tax and fees')
print('   (A cash flow value below zero means the equity is an option on EBITDA recovering; I don\'t put a number on the option.)')

# ---------------- 6. receivables sold outside the debt line ----------------
print(f'\n6. Receivables purchase agreement: domestic cap ${H["rpa_domestic_cap"]:.0f}m (usage never disclosed). If full, that funding sits outside net debt: ${H["rpa_domestic_cap"]/SH:.2f} a share, {H["rpa_domestic_cap"]/(PX*SH):.0%} of the market value.')
print(f'   free cash flow by half: 2025 H1 {H["fcf_h1_2025"]}, H2 {H["fcf_h2_2025"]}; 2026 H1 {H["fcf_h1_2026"]}, Q3 {q[2]:.1f}, Q4E {Q4_26}')
print(f'   2027E keeps 2026\'s quarterly shape and lifts each quarter by {shift:+.1f}m: H1 {q27[0]+q27[1]:.1f}, H2 {q27[2]+q27[3]:.1f}, year {fcf27:.1f}')

PE = list(csv.DictReader(open(os.path.join(D, 'peers_leverage_sa.csv'))))
print('\n   Peers on Seeking Alpha (Dec 18 close): forward EV/EBITDA and net debt to trailing EBITDA')
for r in sorted(PE, key=lambda r: -float(r['net_debt_to_ttm_ebitda'] or 0)):
    print(f"     {r['ticker']:7} {float(r['ev_ebitda_fwd']):6.2f}x {float(r['net_debt_to_ttm_ebitda'] or 0):6.2f}x")
pe = [r for r in PE if r['ticker'] != 'QDEL']
print(f"   peer median {st.median(float(r['ev_ebitda_fwd']) for r in pe):.2f}x forward, {st.median(float(r['net_debt_to_ttm_ebitda'] or 0) for r in pe):.2f}x leverage")
LM = list(csv.DictReader(open(os.path.join(D, 'loan_marks_nport.csv'))))
print('   term loan marks in fund filings (N-PORT): ' + '; '.join(f"{r['period_end']} {r['tranche']} {r['price_pct_par']}" for r in LM))
print(f'   borrow: {H["cost_to_borrow_pct_2026_12_03"]}% a year (ORTEX, Dec 3); utilisation not available to me')

# ---------------- 7. the scenario tree ----------------
print('\n7. Four business drivers and the cost of equity, each on a sourced range, everything else central (value per share before the zero floor)')
DRIVERS = [('2028 EBITDA: 2027 flat / my bridge', dict(e28='low'), dict(e28='high')),
           ('SOFR +/-1 point on unhedged debt', dict(shift=0.01), dict(shift=-0.01)),
           ('Restructuring cash: programs keep coming / stop', dict(restr=RESTR_CASH), dict(restr=0.0)),
           ('Cloud spend: 2026 amortisation rate / all integration', dict(cloud=CLOUD), dict(cloud=0.0)),
           ('Cost of equity: 13% / 9.3% (60-month beta)', dict(ke=0.13), dict(ke=KE60))]
TOR = [(n, cash_value(**a), cash_value(**b)) for n, a, b in DRIVERS]
TOR.sort(key=lambda t: -(t[2] - t[1]))
for n, a, b in TOR: print(f'   {n:58} {a:+7.2f} to {b:+7.2f}  (swing {b - a:.2f})')
import itertools
G81 = [cash_value(e28=e, shift=sh, restr=r, cloud=cl) for e, sh, r, cl in itertools.product(('low', 'central', 'high'), (0.01, 0.0, -0.01), (RESTR_CASH, RESTR_CASH / 2, 0.0), (CLOUD, CLOUD / 2, 0.0))]
print(f'   81 combinations: {sum(1 for x in G81 if x > PX)} above ${PX:.2f}, {sum(1 for x in G81 if x > 0)} above zero, best {max(G81):+.2f}, worst {min(G81):+.2f}')

# ---------------- 8. the whole business: free cash flow to the firm at WACC, less net debt ----------------
# With debt fixed in dollars, the equity's own cash flow grows faster than the business, so a 2% perpetuity on it understates
# the equity (and fails when it starts negative). The standard method values the business and subtracts the debt.
# No interest tax shield: the company has had pre-tax losses and modest cash taxes, so I keep the tax line as modelled.
def fcff(**kw): return [x + INT[i] - SBC_CHARGE[i] for i, x in enumerate(flows(**kw))]   # add back interest, charge stock pay
def ev_of(ff, w, g=0.02): return sum(x / (1 + w) ** (i + 1) for i, x in enumerate(ff)) + ff[-1] * (1 + g) / (w - g) / (1 + w) ** 5
def eq_ps(w, **kw): return (ev_of(fcff(**kw), w) - ND) / SH
E_MKT = PX * SH; D_MKT = H['gross_debt_q3_2026'] * H['loan_mark_oct_2026'] / 100
KD = INT_RUN / H['gross_debt_q3_2026']                                   # today's cash cost of debt
WACC = (E_MKT * KE + D_MKT * KD) / (E_MKT + D_MKT)
# Refinancing: the October marks put the loans near 87. Yield on a floating loan at that price is roughly coupon plus the
# discount spread over its remaining life. The $934.5m due in August 2030 (Term Loan A and revolver) reprices to that yield.
cpa = H['tla_interest_q3_2026'] * 4 / H['term_loan_a_q3_2026']; cpb = H['tlb_interest_q3_2026'] * 4 / H['term_loan_b_q3_2026']
ya = cpa + (100 / H['loan_mark_oct_2026'] - 1) / 3.7; yb = cpb + (100 / H['loan_mark_oct_2026'] - 1) / 5.7
KD_REFI = (INT_RUN + K['maturity_2030'] * (ya - cpa)) / H['gross_debt_q3_2026']
WACC_REFI = (E_MKT * KE + D_MKT * KD_REFI) / (E_MKT + D_MKT)
print(f'\n8. Whole-business valuation: free cash flow to the firm (adds back interest, charges stock pay), WACC, 2% growth after 2031, less net debt {ND:.0f}m')
print(f'   cost of debt {KD:.2%} (cash interest / gross debt); loans at {H["loan_mark_oct_2026"]} imply yields of about {ya:.1%} (Term Loan A) and {yb:.1%} (Term Loan B), against coupons of {cpa:.1%} and {cpb:.1%}')
print(f'   WACC {WACC:.2%} (equity {E_MKT:.0f}m at {KE:.1%}, debt {D_MKT:.0f}m at market at {KD:.2%}); with the 2030 maturity repriced to the loan yield, cost of debt {KD_REFI:.2%} and WACC {WACC_REFI:.2%}')
lo, hi = 0.05, 0.12
for _ in range(60):
    m = (lo + hi) / 2
    if eq_ps(m) > PX: lo = m
    else: hi = m
WACC_MKT = m
print(f'   WACC that makes ${PX:.2f} fair in the central case: {WACC_MKT:.2%}')
CASES = [('central (Street 2028, central drain)', {}), ('management case (my bridge, programs stop, cloud was integration)', dict(e28='high', cloud=0.0, restr=0.0)),
         ('Street 2028, harshest drain', dict(cloud=CLOUD, restr=RESTR_CASH)), ('2027 flat, central drain', dict(e28='low'))]
print('   case' + ' ' * 62 + ''.join(f'{w:>9.2%}' for w in (0.075, WACC, 0.085, WACC_REFI, 0.095)))
EV_TAB = {}
for n, kw in CASES:
    EV_TAB[n] = [ev_of(fcff(**kw), w) for w in (0.075, WACC, 0.085, WACC_REFI, 0.095)]
    print(f'   {n:66}' + ''.join(f'{(e - ND) / SH:9.2f}' for e in EV_TAB[n]))
print('   enterprise value against net debt of ' + f'{ND:.0f}m at my WACC: ' + '; '.join(f'{n.split(" (")[0]} {EV_TAB[n][1]:.0f}m' for n, _ in CASES))
CEN, MGT, REF = eq_ps(WACC), eq_ps(WACC, e28='high', cloud=0.0, restr=0.0), eq_ps(WACC_REFI)
p_up = (PX - CEN) / (MGT - CEN)
print(f'   central {CEN:+.2f}, management case {MGT:+.2f}, central with the refinancing {REF:+.2f}; ${PX:.2f} is fair at a {p_up:.0%} chance of the management case')
def need_ev(w=WACC, **kw):
    lo, hi = 400.0, 900.0
    for _ in range(60):
        m = (lo + hi) / 2
        if eq_ps(w, e28=m, **kw) > PX: hi = m
        else: lo = m
    return m
NEV, NEV_F, NEV_H, NEV_R = need_ev(), need_ev(cloud=0.0, restr=0.0), need_ev(cloud=CLOUD, restr=RESTR_CASH), need_ev(WACC_REFI)
print(f'   2028 EBITDA that makes ${PX:.2f} fair: {NEV:.0f}m central; {NEV_F:.0f}m friendliest drain; {NEV_H:.0f}m harshest; {NEV_R:.0f}m with the refinancing (Street {EB28["central"]:.0f}m from 2 analysts)')
print('   grid: value per share by 2028 EBITDA (rows) and WACC (columns), central drain; "below debt" where enterprise value is less than net debt')
GRID_W = (0.075, WACC, 0.085, WACC_REFI)
for e in (530.5, 542.2, 560.0, 580.6, 600.0, 620.0):
    print(f'   {e:7.1f} ' + ''.join(f'{eq_ps(w, e28=e):9.2f}' for w in GRID_W))
# The receivables facility treated as debt: usage isn't disclosed. The 10-quarter gap to the baseline (Q1 2023 to Q2 2025) averages about $150m,
# the limit at the time; since Q3 2025 the gap is worth about $23m, so that is what I count today. Eligible-pool cap roughly $130-180m.
for use in (0.0, 23.0, 100.0, 150.0):
    print(f'   facility usage {use:5.0f}m counted as debt: central {CEN - use / SH:+.2f}, management {MGT - use / SH:+.2f}, central with the refinancing {REF - use / SH:+.2f}')
def need_ev_debt(extra, w=None):
    lo, hi = 400.0, 900.0
    for _ in range(60):
        m = (lo + hi) / 2
        if eq_ps(w or WACC, e28=m) - extra / SH > PX: hi = m
        else: lo = m
    return m
print(f'   2028 EBITDA that makes ${PX:.2f} fair with 100m of facility usage as debt: {need_ev_debt(100.0):.0f}m; with 150m: {need_ev_debt(150.0):.0f}m')
print(f'   cross-check, the equity-only method from section 5: central {C:+.2f}, management {MG:+.2f}')

# ---------------- 9. the rating ----------------
USE = float(os.environ.get('QDEL_USE', '23'))   # facility usage counted as debt today: 55.7-day baseline less the 52.3-day average since Q3 2025, at $6.8m of revenue a day
W = {'central': 0.60, 'management': 0.20, 'refinancing': 0.20}   # my weights: 2026 guide cut by 107.5m in nine months; Street gives savings little credit
VC, VM, VR = CEN - USE / SH, MGT - USE / SH, max(REF - USE / SH, 0.0)
EV_W = W['central'] * VC + W['management'] * VM + W['refinancing'] * VR
pm = (PX - (1 - W['refinancing']) * VC - W['refinancing'] * VR) / (VM - VC)
h1_base = q27[0] + q27[1]
print(f'\n9. HOLD. With {USE:.0f}m of facility usage as debt: central {VC:+.2f}, management {VM:+.2f}, refinancing {REF - USE / SH:+.2f} (counted at {VR:.2f}).')
print(f'   weights 60/20/20: weighted value ${EV_W:.2f} ({EV_W / PX - 1:+.0%} against ${PX:.2f}). ${PX:.2f} needs a {pm:.0%} chance of the management case with {W["refinancing"]:.0%} on refinancing.')
print('   usage counted as debt against the weighted value: ' + ', '.join(f'${u:.0f}m ${W["central"]*(CEN-u/SH)+W["management"]*(MGT-u/SH)+W["refinancing"]*max(REF-u/SH,0):.2f}' for u in (0, 23, 50, 100, 150)))
for opt in (2.0, 2.5, 3.0):
    print(f'   refinancing case given ${opt:.2f} of option value instead of zero: weighted ${EV_W + W["refinancing"] * opt:.2f}')
for wc, wm, wr in ((0.5, 0.25, 0.25), (0.5, 0.3, 0.2), (0.4, 0.4, 0.2)):
    print(f'   other weights {wc:.0%}/{wm:.0%}/{wr:.0%}: ${wc * VC + wm * VM + wr * VR:.2f}')
print(f'   12-month path: February (Q4 cash, receivable days, the 2027 guide and any third program), August (H1 2027 FCF, base {h1_base:.0f}m)')
print(f'   swaps: $800m at 3.6275% expire Aug 22 2030 and $800m at 3.7435% on Aug 16 2032; at SOFR of 4.17% the 2030 roll-off costs about ${800*(4.17-3.6275)/100:.1f}m a year')
