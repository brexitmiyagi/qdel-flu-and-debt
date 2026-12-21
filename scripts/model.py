# The working model behind the piece. Every judgement input is at the top and labelled.
# Everything else comes from the data folder or is printed with its source.
import csv, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data')
rows = lambda n: list(csv.DictReader(open(os.path.join(D, n))))

# ---------------- judgement inputs ----------------
SAVINGS_FULL = 80.0                 # company: "over $80 million in annual savings in 2027"
SAVINGS_REALISED = (0.60, 0.75)     # share landing inside 2027 (my assumption)
CORE_GROWTH_EBITDA = 20.0           # ~3% growth on ~$1.3bn Labs+IH ex China at ~50% drop-through (my assumption)
EXTRA_WEEK_2026 = 11.0              # FY2026 has a 14-week Q4; about 1/14 of Q4 EBITDA does not repeat
CHINA_HIT = 29.0                    # China from ~8% to "4% to 5%" of revenue at 32.6% margin
DONOR_RUNOFF = 10.0                 # what is left of donor screening/Grifols profit share in 2026 (about $15m of revenue) goes in 2027
COMBO_SHARE_OF_FLU = (0.50, 0.60)    # CEO: combo 'consistently represents greater than 50% of flu revenue'
# price, margin and path inputs for the combo live in customer_paths.py
FLU_SHARE = (0.50, 0.55)            # off-season method puts flu at 54% of respiratory ex COVID
POC_MARGIN = (0.30, 0.40)           # Point of Care EBITDA margin, not disclosed
NET_DEBT = 2815.7; SHARES = 68.612588; PRICE = 8.17; MKT_MULT = 6.26
E26 = (108.7 + 129.3 + 148.0 + (154.0 + 159.0) / 2)   # 2026E adjusted EBITDA = guide midpoint path
REV26 = 2530.0

# ---------------- combo sizing ----------------
resp_ex_2025 = 321.9
combo_lo = resp_ex_2025 * FLU_SHARE[0] * COMBO_SHARE_OF_FLU[0]
combo_hi = resp_ex_2025 * FLU_SHARE[1] * COMBO_SHARE_OF_FLU[1]
print(f'Combo revenue {combo_lo:.1f}-{combo_hi:.1f}. The hit comes from customer_paths.py (three paths, timing included):')
import runpy, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    cp = runpy.run_path(os.path.join(HERE, 'customer_paths.py'))
hit_lo, hit_hi = cp['HIT27']; hit_mid = cp['HIT27_MID']; rev_lost = cp['REV_LOST27']
print(f'  fiscal 2027 hit {hit_lo:.1f}-{hit_hi:.1f}, mid {hit_mid:.1f}; steady state mid {cp["HIT_SS_MID"]:.1f}; 2027 revenue lost {rev_lost:.1f}')

# ---------------- 2027 bridge ----------------
sav_mid = SAVINGS_FULL * sum(SAVINGS_REALISED) / 2
bridge = [('2026E adjusted EBITDA (guide midpoint)', E26), ('Savings landing in 2027 (60-75% of $80m)', sav_mid),
          ('Core Labs and IH growth', CORE_GROWTH_EBITDA), ('China pricing', -CHINA_HIT),
          ('Extra week in 2026 not repeating', -EXTRA_WEEK_2026), ('Donor screening run-off (Grifols)', -DONOR_RUNOFF), ('Combo replaced, three paths (midpoint)', -hit_mid)]
e27 = sum(v for _, v in bridge)
print('\n2027 EBITDA bridge:'); [print(f'  {k:45} {v:8.1f}') for k, v in bridge]; print(f'  {"2027E":45} {e27:8.1f}')
e27_lo = E26 + SAVINGS_FULL * SAVINGS_REALISED[0] + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026 - DONOR_RUNOFF - hit_hi
e27_hi = E26 + SAVINGS_FULL * SAVINGS_REALISED[1] + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026 - DONOR_RUNOFF - hit_lo
print(f'  range {e27_lo:.1f} to {e27_hi:.1f}')

# ---------------- vs consensus ----------------
eps26_guide = 0.675
eps_per_m = 0.75 / SHARES      # after-tax EPS per $1m of EBITDA, D&A and interest held flat, ~25% tax (my assumption)
my_eps27 = eps26_guide + (e27 - E26) * eps_per_m
rev27 = REV26 - 89 - rev_lost + 39 - 47
cons = {'rev27': 2490.0, 'eps27': 0.70, 'eps27_lo': 0.61, 'eps27_hi': 0.80}
print(f'\nVs consensus (Seeking Alpha, Dec 2026): 2027 revenue mine {rev27:.0f} vs {cons["rev27"]:.0f} ({rev27-cons["rev27"]:+.0f}); '
      f'2027 EPS mine {my_eps27:.2f} vs {cons["eps27"]:.2f} (range {cons["eps27_lo"]}-{cons["eps27_hi"]}), {my_eps27/cons["eps27"]-1:+.0%}')
implied_cons_ebitda = E26 + (cons['eps27'] - eps26_guide) / eps_per_m
print(f'  consensus EPS implies 2027 EBITDA of about {implied_cons_ebitda:.0f} on the same bridge; mine {e27:.0f}, gap {e27-implied_cons_ebitda:+.0f}')

# ---------------- cross-check: the stock's own pre-news multiple (the target now comes from cash_and_value.py) ----------------
# EV / 2027E EBITDA at the stock's own pre-news multiple. On Jun 26, before the sale talk and the EUA notice, the stock traded at
# 6.04x the $622.5m guide then in force and 6.84x the $550m it was cut to five weeks later (what_the_price_says.py). I use the middle.
val = lambda e, nd=NET_DEBT, m=MKT_MULT: (m * e - nd) / SHARES
TARGET_MULT = 6.4
MULT_RANGE = (6.04, 6.84)
tgt = val(e27, m=TARGET_MULT)
print(f'\nCross-check at {TARGET_MULT}x (not the target): 2027E {e27:.1f} less net debt {NET_DEBT:.1f} = ${tgt:.2f} a share ({tgt/PRICE-1:+.0%} vs ${PRICE})')
print(f'  range at {MULT_RANGE[0]}x-{MULT_RANGE[1]}x on the 2027E range {e27_lo:.1f}-{e27_hi:.1f}: '
      f'${val(e27_lo, m=MULT_RANGE[0]):.2f} to ${val(e27_hi, m=MULT_RANGE[1]):.2f}')
print(f'  each $10m of EBITDA = ${TARGET_MULT*10/SHARES:.2f}; each half turn = ${0.5*e27/SHARES:.2f}')
print(f'  the market today: {(PRICE*SHARES+NET_DEBT)/e27:.2f}x my 2027E')
print(f'  bull (510(k) accepted, full savings) {E26 + SAVINGS_FULL + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026:.1f} -> ${val(E26 + SAVINGS_FULL + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026, m=TARGET_MULT):.2f}; '
      f'bear (no savings, harsh paths hit 51.6) {E26 + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026 - 51.6:.1f} -> ${val(E26 + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026 - 51.6, m=TARGET_MULT):.2f}')
poc_ltm = 173.1 + 112.8 + 108.2 + 119.6
poc27_rev = poc_ltm - rev_lost

# ---------------- sum of the parts ----------------
print('\nSum of the parts on 2027E:')
for pm in POC_MARGIN:
    poc_e = poc27_rev * pm; core_e = e27 - poc_e
    for cm in (8.0, 9.0, 10.0):
        for pmult in (7.0, 8.3):
            eq = (core_e * cm + poc_e * pmult - NET_DEBT) / SHARES
            print(f'  POC margin {pm:.0%}: Core EBITDA {core_e:.0f} x {cm:.0f} = {core_e*cm:,.0f} (net debt {NET_DEBT:,.0f}); POC {poc_e:.0f} x {pmult} -> equity ${eq:.2f}')
print(f'  The reported $1.5bn POC price was {1500/601.6:.2f}x 2025 POC revenue; at 30-40% margins on LTM POC revenue that is '
      f'{1500/(poc_ltm*0.40):.1f}x to {1500/(poc_ltm*0.30):.1f}x EBITDA')

# ---------------- leverage and grids ----------------
print('\nLeverage on 2027E EBITDA, net debt flat (cap 5.50x; company basis adds ~86m of EBITDA):')
print('  savings realised ->', ' '.join(f'{s:>6.0%}' for s in (0, .5, .75, 1)))
for hit in (hit_lo, hit_mid, hit_hi):
    print(f'  combo hit {hit:5.1f}  ', ' '.join(f'{NET_DEBT/(E26 + SAVINGS_FULL*s + CORE_GROWTH_EBITDA - CHINA_HIT - EXTRA_WEEK_2026 - hit):6.2f}' for s in (0, .5, .75, 1)))
print(f'\nBase-case end-2027 leverage on reported EBITDA, debt flat: {NET_DEBT/e27:.2f}x')
print('\nValue per share: EV/EBITDA multiple x 2027E EBITDA (bear, range low, base, range high, bull; rounded to $m)')
eb = (471, 528, 544, 560, 603)
print('  EBITDA ->', ' '.join(f'{x:>7}' for x in eb))
for m in (5.5, 6.04, 6.4, 6.84, 7.5):
    print(f'  {m:5.2f}x   ', ' '.join(f'{(m*x-NET_DEBT)/SHARES:7.2f}' for x in eb))

# ---------------- peers, credit ----------------
p = rows('peers_sa.csv')
fwd = [float(r['ev_ebitda_fwd']) for r in p if r['ticker'] not in ('QDEL', 'BIO')]
print(f'\nPeer forward EV/EBITDA median {statistics.median(fwd):.2f}x; QDEL {[r["ev_ebitda_fwd"] for r in p if r["ticker"]=="QDEL"][0]}x')
print('Credit: Term Loan B is SOFR + 4.00% (Aug 2025 8-K), about 7.8% annualised in Q3 2026 (10-Q); term loans carried at a fair value of 95.8% of par (10-Q).')
