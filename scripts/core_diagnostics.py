# Core Diagnostics in numbers: the businesses that are about two-thirds of EBITDA.
# Segment revenue from the quarterly releases (segments_quarterly.csv), China from the Q3 2026 10-Q segment note.
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data')
S = {r['quarter']: r for r in csv.DictReader(open(os.path.join(D, 'segments_quarterly.csv')))}
H = {r['item']: float(r['value_musd']) for r in csv.DictReader(open(os.path.join(D, 'cash_flow_history.csv')))}
q25, q26 = ['Q1 2025', 'Q2 2025', 'Q3 2025'], ['Q1 2026', 'Q2 2026', 'Q3 2026']
nine = lambda qs, k: sum(float(S[q][k]) for q in qs)
print(f'{"9M revenue, $m":32} {"2025":>8} {"2026":>8} {"change":>8}')
for k, lab in [('labs', 'Labs'), ('immunohematology', 'Immunohematology'), ('donor_screening', 'Donor screening (Grifols exit)'),
               ('point_of_care', 'Point of Care'), ('molecular', 'Molecular'), ('total', 'Total')]:
    a, b = nine(q25, k), nine(q26, k); print(f'{lab:32} {a:8.1f} {b:8.1f} {b/a-1:+8.1%}')
c25, c26 = H['china_revenue_9m_2025'], H['china_revenue_9m_2026']
print(f'{"China (all businesses)":32} {c25:8.1f} {c26:8.1f} {c26/c25-1:+8.1%}')
print(f'{"China segment adjusted EBITDA":32} {H["china_segment_ebitda_9m_2025"]:8.1f} {H["china_segment_ebitda_9m_2026"]:8.1f} {H["china_segment_ebitda_9m_2026"]/H["china_segment_ebitda_9m_2025"]-1:+8.1%}')
x25 = nine(q25, 'total') - c25 - nine(q25, 'point_of_care') - nine(q25, 'donor_screening')
x26 = nine(q26, 'total') - c26 - nine(q26, 'point_of_care') - nine(q26, 'donor_screening')
print(f'{"Total less China, POC, donor":32} {x25:8.1f} {x26:8.1f} {x26/x25-1:+8.1%}   (China includes a little POC, so this is approximate)')
print(f'Q3 China revenue {H["china_revenue_q3_2025"]} -> {H["china_revenue_q3_2026"]} ({H["china_revenue_q3_2026"]/H["china_revenue_q3_2025"]-1:+.0%})')
print(f'China segment EBITDA margin {H["china_segment_ebitda_9m_2025"]/c25:.1%} -> {H["china_segment_ebitda_9m_2026"]/c26:.1%} (9M)')
