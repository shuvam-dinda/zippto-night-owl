import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    d = pd.read_parquet('zippto/data/orders_clean.parquet')
    d['band'] = (d.hr//4*4).map(lambda h: f'{h:02d}-{h+4:02d}')
    d['week'] = d.week.astype(str).str[:10]
    return d

d = load()
st.title('Zippto Night Owl')
def pick(label, col, default=None):
    opts = sorted(d[col].dropna().unique())
    return st.sidebar.multiselect(label, opts, default) or opts
f = d[d.city.isin(pick('City', 'city')) & d.band.isin(pick('Hour band (IST)', 'band'))
      & d.week.isin(pick('Week (blank = all 16)', 'week', sorted(d[d.post].week.unique())))
      & d.grp.isin(pick('Experiment group', 'grp'))]
if f.empty:
    st.warning('No orders match these filters.'); st.stop()

c = st.columns(6)
for col, (k, v) in zip(c, {
        'Orders': f'{len(f):,}', 'GMV (Rs cr)': f'{f.gmv.sum()/1e7:.2f}', 'AOV (Rs)': f'{f.gmv.mean():.0f}',
        'Margin/order (Rs)': f'{f.cm.mean():.1f}', 'Repeat rate': f'{(f.customer_id.value_counts() >= 2).mean():.1%}',
        'On-time': f'{f.on_time.mean():.1%}'}.items()):
    col.metric(k, v)
st.caption('Weeks default to since launch. Margin excludes refunds (as in the question definition) and includes '
           'night store cost allocated per order. Repeat rate = customers with 2+ orders within the selection.')

def table(by):
    return f.groupby(by).agg(orders=('gmv', 'size'), gmv=('gmv', 'sum'), aov=('gmv', 'mean'),
                             margin_per_order=('cm', 'mean'), on_time=('on_time', 'mean')).reset_index()

metric = st.selectbox('Chart metric', ['orders', 'gmv', 'aov', 'margin_per_order', 'on_time'], index=3)
a, b = st.columns(2)
a.plotly_chart(px.line(table(['week', 'grp']), x='week', y=metric, color='grp', markers=True, title='By week and group'))
b.plotly_chart(px.bar(table(['band', 'city']), x='band', y=metric, color='city', barmode='group', title='By hour band and city'))

st.subheader('Drill down: city, store, orders')
city = st.selectbox('City', sorted(f.city.unique()))
g = f[f.city == city]
f = g
st.dataframe(table('store_id'), hide_index=True)
store = st.selectbox('Store', sorted(g.store_id.unique()))
st.dataframe(g[g.store_id == store][['order_id', 'ts', 'grp', 'gmv', 'discount', 'fee', 'rider', 'store_cost',
             'cm', 'refund', 'on_time']].sort_values('ts', ascending=False).head(500), hide_index=True)
