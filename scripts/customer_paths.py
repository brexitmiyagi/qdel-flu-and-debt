# Where combo customers go after December 26, three paths, and when it shows up.
# Path A: two QuidelOrtho cassettes on the same Sofia 2 (Flu A+B FIA plus SARS Antigen+ FIA, both cleared), or flu alone.
# Path B: QuickVue Influenza + SARS, the cleared Wondfo-made cassette, at about a 60% lower price.
# Path C: a competitor's molecular test. Revenue gone.
# The shares are my guesses until the distributor and clinic calls come back. That is the weakest input here.
# At list prices a clinic keeps almost nothing on two Sofia cassettes and most of the payment on QuickVue, so the base leans to QuickVue.
import csv, os, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
R = {r['item']: r['value'] for r in csv.DictReader(open(os.path.join(HERE, '..', 'data', 'replacement_paths.csv')))}
f = lambda k: float(R[k])

# what the clinic sees, same seller (Fisher) and 2025 Medicare office rates
two = (f('sofia_flu_ab_kit') + f('sofia2_sars_antigen_plus_kit')) / 25; combo = f('sofia2_flu_sars_combo_kit') / 25
# Sofia cassettes are read on an analyzer, so they bill the immunoassay codes: 87428 for the combo, 87400 (flu A and B, two units) and 87426 (SARS-CoV-2).
# QuickVue is read by eye and bills the new 2026 code 87812.
pay_flu = 2 * f('medicare_87400_per_unit_office'); pay_two = pay_flu + f('medicare_87426_per_test_office'); pay_combo = f('medicare_87428_per_test_office')
pay_qv = f('medicare_87812_national_limit_2026')
flu_only = f('sofia_flu_ab_kit') / 25
print(f'Clinic, per Medicare patient (2025 office rates; 87812 is a 2026 national limit):')
print(f'  combo: costs ${combo:.2f}, pays ${pay_combo:.2f}, keeps ${pay_combo-combo:.2f}')
print(f'  two Sofia cassettes: cost ${two:.2f}, pay ${pay_two:.2f} (87400 x2 + 87426), keep ${pay_two-two:.2f}')
print(f'  Sofia flu alone: costs ${flu_only:.2f}, pays ${pay_flu:.2f}, keeps ${pay_flu-flu_only:.2f}  <- negative at list, so list is above what clinics pay')
print(f'  QuickVue: costs ~$11, pays ${pay_qv:.2f} (87812), keeps ~${pay_qv-11:.2f}')
print(f'QuidelOrtho, per patient at Fisher prices: two cassettes bring in {two/combo:.2f}x the combo, flu cassette alone {f("sofia_flu_ab_kit")/25/combo:.2f}x')

COMBO = (80.5, 106.2)            # from model.py
SOFIA_GM = 0.60; QV_PRICE = 0.40; QV_GM = (0.40, 0.50)
RA = (0.90, 1.30)                # path A revenue vs the combo, flu-only at the low end, both cassettes for some at the high end
SEASON_Q1 = 0.34                 # Q1 share of flu revenue, 2025 quarters less the Q2 off-season run rate
PULL = (0.30, 0.70)              # share of Q1 2027 combo demand bought ahead in Q4 2026 (CMS lets it be used to expiry)
cases = {'friendly (50/40/10)': (0.50, 0.40, 0.10), 'base (25/55/20)': (0.25, 0.55, 0.20), 'harsh (10/65/25)': (0.10, 0.65, 0.25)}
print('\nEBITDA hit, $m (combo revenue $80.5-106.2m)')
print(f'{"case":22} {"steady state (2028)":>22} {"fiscal 2027":>16} {"Q4 2026 pull-forward revenue":>30}')
out = {}
for name, (a, b, c) in cases.items():
    ss, y27, pf = [], [], []
    for C, ra, g, p in itertools.product(COMBO, RA, QV_GM, PULL):
        kept = a * ra * SOFIA_GM + b * QV_PRICE * g      # gross profit kept per $1 of lost combo revenue
        ss.append(C * (SOFIA_GM - kept))
        y27.append(C * (SOFIA_GM - kept * (1 - SEASON_Q1 * p)))   # Q1 demand met from channel stock bought in 2026
        pf.append(C * SEASON_Q1 * p)
    out[name] = (min(ss), max(ss), min(y27), max(y27))
    mid = lambda v: (min(v) + max(v)) / 2
    print(f'{name:22} {min(ss):7.1f} to {max(ss):5.1f} (mid {mid(ss):4.1f}) {min(y27):6.1f} to {max(y27):5.1f} {min(pf):10.1f} to {max(pf):5.1f}')
base = out['base (25/55/20)']
HIT27 = (base[2], base[3]); HIT27_MID = sum(HIT27) / 2; HIT_SS_MID = (base[0] + base[1]) / 2
a, b, c = cases['base (25/55/20)']
REV_LOST27 = sum(C * (1 - (a * sum(RA) / 2 + b * QV_PRICE) * (1 - SEASON_Q1 * sum(PULL) / 2)) for C in COMBO) / 2
print(f'\nBase case: steady-state hit {HIT_SS_MID:.1f}, fiscal 2027 hit {HIT27[0]:.1f} to {HIT27[1]:.1f} (mid {HIT27_MID:.1f}); '
      f'2027 revenue lost about {REV_LOST27:.1f}')
