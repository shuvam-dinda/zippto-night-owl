"""Clean the data, answer the 12 questions, export the dashboard files. Run: python run.py"""
import duckdb, re
db = duckdb.connect()
db.execute(open('sql/clean.sql').read())
md = ['# Answer table\n']
for block in re.split(r'^-- (?=Q\d)', open('sql/questions.sql').read(), flags=re.M)[1:]:
    title, q = block.split('\n', 1)
    d = db.sql(q.strip().rstrip(';')).df()
    head = '| ' + ' | '.join(d.columns) + ' |\n|' + '---|' * len(d.columns)
    rows = '\n'.join('| ' + ' | '.join(map(str, r)) + ' |' for r in d.astype(object).values)
    md.append(f'## {title}\n\n{head}\n{rows}\n\n```sql\n{q.strip()}\n```\n')
    print(title, d.to_dict('records'))
open('ANSWERS.md', 'w').write('\n'.join(md))
db.execute("copy econ to 'data/orders_clean.parquet' (compression zstd)")
db.execute("copy store_nights to 'data/store_nights.parquet'")
