# What the stock price already says about the combo.
# Part 1: QDEL against five diagnostics peers and XLV around the dated disclosures (close to close).
# Part 2: what the December 18 price implies for EBITDA if the stock still traded on the multiple it had
#         before each disclosure. Every bit of de-rating gets pinned on the combo here, so this is the most
#         the price could be charging for it, and the real number is lower.
# Prices come from Yahoo Finance daily closes, spot-checked against dated news reports (see README).
import csv, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
P = {r['date']: r for r in csv.DictReader(open(os.path.join(HERE, '..', 'data', 'prices_2026.csv')))}
PEERS = ['ABT', 'BDX', 'DHR', 'QGEN', 'RVTY']
ret = lambda t, a, b: float(P[b][t]) / float(P[a][t]) - 1

windows = [
    ('Point of Care sale talk reported', '2026-06-26', '2026-06-29'),
    ('HHS ends the COVID test EUA declaration (Federal Register, Jul 2)', '2026-07-01', '2026-07-07'),
    ('Q3 results and the 10-Q with the SOFIA Combo language (both after the Nov 3 close)', '2026-11-03', '2026-11-06'),
    ('December slide, no company news', '2026-12-08', '2026-12-15'),
    ('Rebound into the Dec 18 close', '2026-12-15', '2026-12-18'),
    ('Whole stretch since the notice', '2026-07-01', '2026-12-18'),
]
print('Part 1. Close-to-close moves')
print(f'{"window":86} {"QDEL":>7} {"peers":>7} {"XLV":>7} {"QDEL-peers":>10}')
for name, a, b in windows:
    q = ret('QDEL', a, b); pm = statistics.median(ret(t, a, b) for t in PEERS); x = ret('XLV', a, b)
    print(f'{name[:84]+" "+a[5:]+">"+b[5:]:86} {q:+7.1%} {pm:+7.1%} {x:+7.1%} {q-pm:+10.1%}')

SHARES = 68.612588; ND = 2815.7   # net debt at face, Sep 27 2026 (Jun 28 within $5m on the carrying basis)
guide = {'2026-06-26': 622.5, '2026-07-01': 622.5, '2026-11-03': 550.0, '2026-12-18': 542.5}  # 2026 EBITDA guide midpoint in force
ev = lambda d: float(P[d]['QDEL']) * SHARES + ND
print('\nPart 2. EV / 2026 EBITDA guide midpoint in force on the day')
for d in guide: print(f'  {d}  price {float(P[d]["QDEL"]):6.2f}  EV {ev(d):7.1f}  guide {guide[d]:6.1f}  multiple {ev(d)/guide[d]:5.2f}x')
now = ev('2026-12-18')
for d in ('2026-06-26', '2026-11-03'):
    m = ev(d) / guide[d]; implied = now / m
    print(f'  At the {d} multiple of {m:.2f}x, the Dec 18 price implies EBITDA of {implied:.1f}, '
          f'{542.5-implied:.1f} below the current guide midpoint')
m550 = ev('2026-06-26') / 550.0
print(f'  On Jun 26 the same EV was {m550:.2f}x the $550m guide the company moved to on Aug 6, so the no-news multiple sits between '
      f'{ev("2026-06-26")/622.5:.2f}x and {m550:.2f}x; at those, the Dec 18 price implies EBITDA of {now/(ev("2026-06-26")/622.5):.1f} to {now/m550:.1f}')

# How unusual each move was: QDEL's daily return less the peer median, Jan 2 to Jun 25 2026 (before any of the news)
import math
days = sorted(P)
ex = []
for a, b in zip(days, days[1:]):
    if b > '2026-06-25': break
    ex.append(ret('QDEL', a, b) - statistics.median(ret(t, a, b) for t in PEERS))
sd = statistics.pstdev(ex)
print(f'\nQDEL daily move against the peer median, Jan-Jun 2026: standard deviation {sd:.2%} a day')
for name, a, b in windows[:5]:
    n = days.index(b) - days.index(a)
    rel = ret('QDEL', a, b) - statistics.median(ret(t, a, b) for t in PEERS)
    print(f'  {name[:60]:60} {n} sessions {rel:+.1%}  = {rel/(sd*math.sqrt(n)):+.1f} standard deviations')
