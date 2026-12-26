"""Build REPORT.pdf and CFO_MEMO.pdf from ANSWERS.md and experiment_results.txt."""
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Table, Preformatted, Spacer
S = getSampleStyleSheet(); S['Code'].fontSize = 6.5; S['Code'].leading = 8; S['Code'].leftIndent = 0
def H(t): return P(t, S['Heading2'])
def T(t): return P(t, S['BodyText'])
def B(items): return [P(i, S['BodyText'], bulletText='•') for i in items]
def G(rows):
    s = S['BodyText'].clone('c', fontSize=8, leading=10)
    return Table([[P(str(c), s) for c in r] for r in rows], style=[('GRID', (0,0), (-1,-1), .4, '#999999'),
                 ('BACKGROUND', (0,0), (-1,0), '#e8e8e8'), ('VALIGN', (0,0), (-1,-1), 'TOP')])
def build(name, story):
    SimpleDocTemplate(name, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=36, bottomMargin=36).build(story)

memo = [P('CFO memo: night delivery (00:00-04:00)', S['Title']),
 T('<b>Decision:</b> (1) End free night delivery now. (2) Close night service in Gurugram and Hyderabad. '
   '(3) Keep Bengaluru and Mumbai, with the fee, for an 8-week trial with a stop rule. Nights lose money today; '
   'the two larger cities are only near break-even even after the fee returns.'),
 H('Evidence'), *B([
 '<b>Nights burn cash.</b> Since launch, contribution is Rs -21.52 per night order against Rs +97.17 by day, about Rs 6.3 lakh lost in 8 weeks before refunds. All four cities are negative.',
 '<b>Free delivery does not build a habit.</b> Its lift in night orders per user fell from 37% in week 1 to 0% in week 8. Over 8 weeks it added 14.9% more night orders, but cut night variable margin per user by 31% (Rs 40.3 to Rs 27.8). It did not raise the share of users who tried night delivery (21.5% vs 21.2%, p=0.38).',
 '<b>The gap between cities is store utilisation.</b> Store cost per night order is about Rs 51-57 in Bengaluru and Mumbai and Rs 98-102 in Gurugram and Hyderabad. Projected with everyone paying the fee, margin per order is Rs +8 Bengaluru, -1 Mumbai, -46 Gurugram, -43 Hyderabad.']),
 H('Risks and what we do not know'), *B([
 '<b>Refunds.</b> The margin definition leaves them out. They cost about Rs 13 per night order, which turns the Bengaluru projection to about Rs -5 and Mumbai to about -14.',
 '<b>Closing nights may cost day business.</b> Day orders did not fall after launch and free delivery did not change them, so little sign of a link; this is not a test of closing.',
 '<b>The projection</b> scales the control group to all users. It assumes paying users behave the same when nobody gets free delivery, and capacity effects stay the same.',
 '<b>Eight weeks is short.</b> A long-run habit cannot be ruled out, although control-group night ordering has been roughly flat (0.079 to 0.084 per user per week).']),
 H('Stop rule for the trial'),
 T('At week 8, continue a city only if margin per night order, after refunds and store cost, is zero or better. Levers to test: one fewer night store per city (saves Rs 1.29 lakh per store per 8 weeks, if demand moves to the remaining stores), a higher night fee, and fixes for the 2.72% night refund rate.')]
build('CFO_MEMO.pdf', memo)

ans = open('ANSWERS.md').read(); res = open('experiment_results.txt').read()
story = [P('Zippto Night Owl: analysis report', S['Title']), H('1. Data quality'),
 G([['Issue', 'Rows affected (raw)', 'Fix'],
  ['Duplicate order_id', '3,702 extra rows', 'Keep one per order_id. Pairs agree on time (after timezone fix), amount and status'],
  ['UTC (legacy_pos) mixed with IST (app)', '102,224 UTC rows; 17,710 change night/day flag; 10,423 change date', 'Add 5h30m to legacy_pos'],
  ['City spellings (13 variants)', '102,359 non-standard rows', 'Map to 4 cities'],
  ['Test orders (is_test, T ids, Rs 1)', '917 rows; 900 after de-duplication', 'Exclude'],
  ['Refunds as negative rows', '10,128 rows; 10,005 unique', 'Sum by order_id, attach to the original order (refund rows are stamped 6h later)'],
  ['Cancelled orders', '8,661 after de-duplication', 'Exclude']]), Spacer(1, 6),
 T('Reconciliation: 340,249 raw - 3,702 duplicates = 336,547; less 900 test, 8,661 cancelled and 10,005 refund rows = <b>316,981</b> delivered orders.'),
 H('2. Unit economics (since launch)'),
 T('Margin = 22% x (GMV - discount) + delivery fee - rider cost for the IST hour - Rs 7 packaging - night store cost. Store cost is Rs 2,300 x 16 stores x 56 nights = Rs 20.6 lakh, spread over each store-night (none were empty). Rs per order:'),
 G([['Night (00-04) by city','Orders','Net revenue','Rider','Packaging','Store','Margin','After refunds'],
  ['Bengaluru','10,070','114.4','58','7','51.2','-1.8','-15.1'], ['Mumbai','8,973','113.0','58','7','57.4','-9.4','-22.7'],
  ['Gurugram','5,239','112.7','58','7','98.3','-50.7','-63.5'], ['Hyderabad','5,061','114.7','58','7','101.8','-52.1','-63.6']]), Spacer(1, 6),
 G([['Hour band','Margin per order, range across cities'], ['00-04','-52 to -2'], ['04-08','96 to 101'], ['08-12','96 to 99'],
    ['12-16','98 to 100'], ['16-20','97 to 98'], ['20-24','94 to 96']]),
 T('<b>Night orders are not margin-positive.</b> Before store cost they earn Rs 62 (fee paid) or Rs 37 (free delivery), so a store-night needs about 37 or 62 orders respectively to cover Rs 2,300. The average was 33.'),
 H('3. Experiment readout'),
 T('<b>Randomisation:</b> 21,098 free vs 20,902 control (sample-ratio p=0.34); city mix p=0.49; pre-launch orders, GMV and margin per user balanced (p from 0.48 to 0.83). Signup-date distribution differs (p=0.02); adjusting night frequency for pre-period orders (CUPED) leaves the result unchanged. Fees were applied as designed.'),
 T('<b>Method:</b> intention to treat over all assigned users; Welch 95% intervals for per-user metrics; delta method (clustered by user) for AOV and margin per order. Margin here is variable margin (no fixed store cost). No multiple-testing correction.'),
 Preformatted(res.split('## Balance')[0] + '## ' + res.split('## ', 2)[2].split('## City')[0], S['Code']),
 T('<b>Novelty:</b> the weekly lift declines significantly (slope p&lt;0.001) and is nil in week 8, so the 8-week average of +14.9% overstates the lasting effect.'),
 T('<b>Could it be wrong?</b> Users share stores and riders, so one group can affect the other. The 8-week window is short, the weekly trend has noisy points, and seasonality affecting only one group is unlikely but untested.'),
 H('4. Dashboard'), T('Streamlit app (app.py): filters for city, hour band, week and group; drill-down from city to store to order. Add the deployed link here: ____________'),
 H('5. Bonus: day ordering and forecast'),
 T('Night users ordered about the same by day as others, before launch (3.45 vs 3.40 orders per user) and after (3.44 vs 3.44). Randomised free delivery did not change day orders (+0.03 per user, interval -0.03 to +0.09).'),
 T('<b>Night demand, next 28 days:</b> about 14,284 orders (day-of-week average of the last 4 weeks; 14-day holdout error 3.7%). Daily values by city are in data/night_forecast.csv. It assumes the current fee mix, so ending free delivery could change it.'),
 H('6. AI judgment'),
 T('AI (Claude) wrote the SQL, Python, dashboard and drafts of this report and memo in one session.'),
 *B(['<b>Checks run:</b> Q1 and Q6 recomputed separately in pandas and matched; row counts reconciled; timezone rule confirmed on duplicate pairs; sample ratio and pre-period balance tested.',
     '<b>Where AI was wrong:</b> its first SQL used "week" as a column alias without AS, which DuckDB rejected; later the store cost came out as a DECIMAL type and crashed the experiment script. Both surfaced on running and were fixed.',
     '<b>Where a correct number can mislead:</b> Q12 reports a 14.9% lift, but the weekly view shows it had gone by week 8.']),
 H('7. Answer table and queries')]
for block in ans.split('\n## ')[1:]:
    title, rest = block.split('\n', 1)
    table = [l.strip('| ').split(' | ') for l in rest.split('```')[0].strip().split('\n') if not l.startswith('|---')]
    story += [P(title, S['Heading4']), G(table), Preformatted(re.search(r'```sql\n(.*?)```', rest, re.S)[1].strip(), S['Code'], maxLineLength=115)]
story += [T('The queries run on the tables built by sql/clean.sql in the repository.')]
build('REPORT.pdf', story)
