"""Experiment readout, repeat-behaviour bonus and 4-week night forecast. Run after run.py."""
import pandas as pd, numpy as np
from scipy import stats
o = pd.read_parquet('data/orders_clean.parquet')
u = pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'), on='customer_id').set_index('customer_id')
g = u.experiment_group
o['var_cm'] = o.net_rev - o.rider - 7
def per_user(mask, col=None):
    x = o[mask].groupby('customer_id')
    return (x[col].sum() if col else x.size()).reindex(u.index, fill_value=0).astype(float)
def diff(name, y):
    a, b = y[g == 'free_delivery'], y[g == 'control']
    d = a.mean() - b.mean(); se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    return dict(metric=name, control=b.mean(), free=a.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se,
                lift_pct=100*d/b.mean(), p=stats.ttest_ind(a, b, equal_var=False).pvalue)
def ratio(name, mask, col):
    s, n = per_user(mask, col), per_user(mask); r = {}
    for k in ['control', 'free_delivery']:
        a, b = s[g == k], n[g == k]; m = a.sum()/b.sum()
        r[k] = (m, (a - m*b).var()/len(a)/b.mean()**2)
    d = r['free_delivery'][0]-r['control'][0]; se = np.sqrt(r['free_delivery'][1]+r['control'][1])
    return dict(metric=name, control=r['control'][0], free=r['free_delivery'][0], diff=d, lo=d-1.96*se,
                hi=d+1.96*se, lift_pct=100*d/r['control'][0], p=2*stats.norm.sf(abs(d/se)))
pre, post, night = ~o.post, o.post, o.night & o.post
# randomisation checks
n = g.value_counts()
bal = [diff('Pre-period orders/user', per_user(pre)), diff('Pre-period GMV/user', per_user(pre, 'gmv')),
       diff('Pre-period variable margin/user', per_user(pre, 'var_cm'))]
srm = stats.chisquare(n.values).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.city, g)).pvalue
signup_p = stats.ks_2samp(*[pd.to_datetime(u.signup_date[g == k]).astype('int64') for k in n.index]).pvalue
eff = [diff('Night conversion (any night order)', (per_user(night) > 0)*1.0),
       diff('Night orders/user', per_user(night)), diff('Day orders/user', per_user(post & ~o.night)),
       diff('All orders/user', per_user(post)), ratio('Night AOV (Rs)', night, 'gmv'),
       ratio('Night variable margin/order (Rs)', night, 'var_cm'),
       diff('Night variable margin/user (Rs)', per_user(night, 'var_cm')),
       diff('All-day variable margin/user (Rs)', per_user(post, 'var_cm'))]
# CUPED: adjust night frequency by pre-period frequency
y, x = per_user(night), per_user(pre)
eff.append(diff('Night orders/user (CUPED)', y - np.cov(y, x)[0, 1]/x.var()*(x - x.mean())))
# novelty: weekly lift and trend
wk = []
for i, w in enumerate(sorted(o[post].week.unique()), 1):
    r = diff(str(i), per_user(night & (o.week == w))); wk.append(r)
wk = pd.DataFrame(wk)
se = (wk.hi - wk.lo)/3.92; t = np.arange(1, len(wk)+1); W = 1/se**2; tb = (W*t).sum()/W.sum()
slope = (W*(t-tb)*wk['diff']).sum()/(W*(t-tb)**2).sum(); sse = np.sqrt(1/(W*(t-tb)**2).sum())
slope_p = 2*stats.norm.sf(abs(slope/sse))
# by city and group, scaled as if that policy applied to all users
sn = pd.read_parquet('data/store_nights.parquet')
cost = sn.groupby('city').cost.sum()
share = n/n.sum()
pol = o[night].groupby(['city', 'grp']).var_cm.agg(['sum', 'size']).reset_index()
pol['orders_at_100pct'] = pol['size']/pol.grp.map(share)
pol['cm_per_order_at_100pct'] = (pol['sum']/pol.grp.map(share) - pol.city.map(cost))/pol.orders_at_100pct
# bonus 1: day ordering of night users, measured BEFORE night existed (selection) and after
nu = per_user(night) > 0
dayu = pd.DataFrame({'night_user': nu, 'day_before': per_user(pre), 'day_after': per_user(post & ~o.night)}).groupby('night_user').mean()
# bonus 2: forecast = recent level x weekday factor x damped-free trend-free baseline
def fc(s, h):
    last = s.iloc[-28:]; f = last.groupby(last.index.dayofweek).mean()
    idx = pd.date_range(s.index[-1] + pd.Timedelta(days=1), periods=h)
    return pd.Series(f.loc[idx.dayofweek].values, index=idx)
daily = o[night].groupby([o[night].ts.dt.normalize(), 'city']).size().unstack()
mape = 100*(abs(fc(daily.sum(axis=1).iloc[:-14], 14) - daily.sum(axis=1).iloc[-14:])/daily.sum(axis=1).iloc[-14:]).mean()
f = pd.DataFrame({c: fc(daily[c], 28) for c in daily}).round()
f.rename_axis('date').to_csv('data/night_forecast.csv')
out = {'Balance (pre-period)': pd.DataFrame(bal), 'Effects since launch (8 weeks)': pd.DataFrame(eff),
       'Weekly night orders/user': wk, 'City x fee policy': pol.drop(columns='sum'),
       'Night vs non-night users, orders/user': dayu.reset_index()}
txt = (f"Group sizes {n.to_dict()}; SRM p={srm:.3f}; city mix p={city_p:.3f}; signup date KS p={signup_p:.3f}\n"
       f"Weekly lift slope {slope:.5f} orders/user/week (p={slope_p:.3f})\n"
       f"Forecast: {f.values.sum():.0f} night orders next 28 days; 14-day holdout MAPE {mape:.1f}%\n\n")
txt += ''.join(f'## {k}\n{v.to_string(index=False, float_format=lambda z: f"{z:.4f}")}\n\n' for k, v in out.items())
open('experiment_results.txt', 'w').write(txt); print(txt)
