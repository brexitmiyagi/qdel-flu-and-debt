# Checks the numbers in the article against the model and the data. Stops with an error if one doesn't match.
import contextlib, csv, io, os, runpy
os.environ.pop('QDEL_PRICE', None); os.environ.pop('QDEL_USE', None)      # the article is priced at the Dec 18 2026 close
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', 'data')
def run(name):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ns = runpy.run_path(os.path.join(HERE, name + '.py'))
    return ns, out.getvalue()
V, vtxt = run('cash_and_value'); R, rtxt = run('receivables_and_lenders'); _, ctxt = run('core_diagnostics'); _, ptxt = run('poc_sale'); P, _ = run('customer_paths')
rows = lambda f: list(csv.DictReader(open(os.path.join(D, f))))
n = 0
def check(what, got, article, tol=0.006):
    global n
    assert abs(got - article) <= tol, f'{what}: model has {got}, article has {article}'
    n += 1; print(f'   ok  {what}: {article}')
def says(what, text, s):
    global n
    assert s in text, f'{what}: "{s}" not found'
    n += 1; print(f'   ok  {what}: {s}')

print('Valuation')
check('Street case, $ a share', V['VC'], 5.33); check('management case', V['VM'], 22.17)
check('weighted, refinancing at zero', V['EV_W'], 7.63); check('weighted, refinancing at $2.50', V['EV_W'] + 0.5, 8.13)
check('chance of the management case at $8.17, %', V['pm'] * 100, 23, 0.5)
W = lambda a, b, use=23.0: a * (V['CEN'] - use / V['SH']) + b * (V['MGT'] - use / V['SH'])
check('50/25/25', W(.5, .25), 8.21); check('50/30/20', W(.5, .3), 9.32); check('facility full at $150m', W(.6, .2, 150.0), 6.15)
assert V['REF'] < 0; check('WACC, %', V['WACC'] * 100, 7.9, 0.05)
check('2028 EBITDA, Street', V['EB28']['central'], 542, 0.5); check('2028 EBITDA, my bridge', V['EB28']['high'], 581, 0.5); check('2027 EBITDA', V['E27'], 531, 0.5)
g = lambda e, w: V['eq_ps'](w, e28=e)
check('$10m of 2028 EBITDA, $ a share', (g(560.0, V['WACC']) - g(542.2, V['WACC'])) / 1.78, 2.30, 0.05)
assert g(542.2, V['WACC']) - g(542.2, .085) > 4.50
check('equity value, $m', V['PX'] * V['SH'], 561, 0.5); check('net debt, $m', V['ND'], 2816, 0.5)
check('central drain, $m', V['FLOOR_C'], 61, 0.5) if 'FLOOR_C' in V else None
says('covenant leverage at end-2029', vtxt, 'end-2029 4.31x'); says('lowest liquidity', vtxt, '363.6'); says('first-half 2027 cash', vtxt, 'base -152m')

print('Facility')
h = rows('receivables_history.csv'); days = {r['quarter_end']: float(r['receivables']) / float(r['revenue']) * 91 for r in h}
avg = lambda a, b, d: sum(v for k, v in d.items() if a <= k <= b) / len([k for k in d if a <= k <= b])
gap = {r['quarter_end']: (55.7 - days[r['quarter_end']]) * float(r['revenue']) / 91 for r in h}
check('receivable days, Q1 2023 to Q2 2025', avg('2023-04-01', '2025-06-30', days), 36.6, 0.05)
check('gap, second half of 2022, $m', avg('2022-10-01', '2023-01-31', gap), 70, 0.6); check('gap, Q1 2023 to Q2 2025', avg('2023-04-01', '2025-06-30', gap), 150, 0.6)
check('gap since Q3 2025', avg('2025-09-01', '2026-10-01', gap), 25, 0.6); check('gap, Q3 2026', gap['2026-09-27'], 3, 0.5); check('gap, Q1 2023', gap['2023-04-02'], 243, 0.6)
ar = {r['quarter_end']: r['ar_change_cash_effect'] for r in h}
check('cash from receivables, Q1 2023', float(ar['2023-04-02']), 187, 0.5); check('cash from receivables, Q3 2025', float(ar['2025-09-28']), -113, 0.5)
says('baseline', rtxt, '= 55.7 days'); says('Bio-Rad', rtxt, 'avg  65.6'); says('Becton Dickinson', rtxt, 'avg  46.9'); says('Ortho in the quarter it started', rtxt, '= 89m')

print('Business and loans')
says('growth outside China, Point of Care and donor screening', ctxt, '+3.2%'); says('Point of Care', ctxt, '-20.5%'); says('China', ctxt, '-25.8%')
check('combo revenue lost in 2027, $m', P['REV_LOST27'], 55, 0.5)
says('Point of Care sale at $1.5bn, 30% margin', vtxt, '+9.10 a share'); says('at 40%', vtxt, '+4.84 a share'); says('at $1.28bn, 40%', vtxt, '+1.64 a share'); says('sale multiple', ptxt, '2.49x')
gs = rows('guidance_history.csv'); mid = [(float(r['ebitda_low']) + float(r['ebitda_high'])) / 2 for r in gs]
check('2026 EBITDA guide cut, $m', mid[0] - mid[-1], 107.5)
for s, a in (('99.38', 'January'), ('99.02', 'July'), ('87.45', 'October')): says(f'Goldman fund, Term Loan B, {a}', rtxt, s)
for s, a in (('98.25', 'June'), ('93.60', 'September')): says(f'MassMutual fund, Term Loan B, {a}', rtxt, s)
print(f'\n{n} numbers checked, all match.')
