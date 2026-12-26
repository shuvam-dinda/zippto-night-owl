-- Q1 Delivered orders after cleaning
select count(*) delivered_orders from orders;
-- Q2 Net GMV by city since launch
select city, round(sum(gmv-refund)) net_gmv from orders where post group by 1 order by 2 desc;
-- Q3 Night share of orders since launch (%)
select round(100*avg(night::int),2) night_share_pct from orders where post;
-- Q4 AOV (GMV), night vs day
select if(night,'night','day') period, round(avg(gmv),2) aov from orders where post group by 1 order by 1;
-- Q5 On-time %
select if(night,'night','day') period, round(100*avg(on_time::int),2) on_time_pct from orders where post group by 1 order by 1;
-- Q6 Contribution margin per order (empty store-nights included)
with x as (
 select night, sum(net_rev-rider-7) v, count(*) n from orders where post group by 1)
select if(night,'night','day') period,
 round((v - if(night,(select sum(cost) from store_nights),0))/n,2) cm_per_order from x order by 1;
-- Q7 Night contribution margin per order by city (most negative first)
with v as (select city, sum(net_rev-rider-7) v, count(*) n from orders where post and night group by 1),
s as (select city, sum(cost) c from store_nights group by 1)
select city, round((v-c)/n,2) night_cm_per_order from v join s using(city) order by 2;
-- Q8 Night repeat rate (%)
select round(100*avg((n>=2)::int),2) night_repeat_pct from
 (select customer_id, count(*) n from orders where post and night group by 1);
-- Q9 Refunded GMV as % of GMV
select if(night,'night','day') period, round(100*sum(refund)/sum(gmv),2) refund_rate_pct from orders where post group by 1 order by 1;
-- Q10 Duplicate order rows removed
select (select count(*) from std)-(select count(*) from dedup) duplicate_rows_removed;
-- Q11 Raw rows stamped in UTC
select count(*) utc_rows from raw where created_at like '%Z';
-- Q12 Night orders per assigned user and % lift
with u as (
 select e.experiment_group grp, e.customer_id, count(o.order_id) n
 from read_csv_auto('data/experiment_assignment.csv') e
 left join orders o on o.customer_id=e.customer_id and o.night and o.post group by 1,2),
g as (select grp, avg(n) per_user from u group by 1)
select f.per_user free_delivery, c.per_user control, round(100*(f.per_user/c.per_user-1),2) lift_pct
from g f, g c where f.grp='free_delivery' and c.grp='control';
