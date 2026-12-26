create or replace table raw as select * from read_csv_auto('data/orders.csv', all_varchar=true);
-- legacy_pos stamps UTC (trailing Z), app stamps IST
create or replace table std as
select order_id, regexp_replace(order_id,'-R$','') base_id, customer_id, store_id, rider_id,
 case lower(trim(city)) when 'bombay' then 'Mumbai' when 'mumbai' then 'Mumbai'
  when 'blr' then 'Bengaluru' when 'bangalore' then 'Bengaluru' when 'bengaluru' then 'Bengaluru'
  when 'gurgaon' then 'Gurugram' when 'gurugram' then 'Gurugram'
  when 'hyd' then 'Hyderabad' when 'hyderabad' then 'Hyderabad' end city,
 replace(rtrim(created_at,'Z'),'T',' ')::timestamp
  + case when source_system='legacy_pos' then interval 330 minute else interval 0 minute end ts,
 status, gmv::double gmv, discount::double discount, delivery_fee::double fee, promo_code,
 promised_minutes::double promised, delivered_minutes::double delivered, is_test::boolean is_test
from raw;
create or replace table dedup as select * from std
 qualify row_number() over (partition by order_id order by ts)=1;
create or replace table refunds as
 select base_id, sum(-gmv) refund from dedup where status='REFUNDED' and not is_test group by 1;
create or replace table orders as
select d.order_id, d.customer_id, d.store_id, d.city, d.ts, hour(d.ts) hr, hour(d.ts)<4 night,
 d.ts>=timestamp '2026-09-28' post, date_trunc('week',d.ts)::date as week,
 d.gmv, d.discount, d.fee, coalesce(r.refund,0) refund, d.delivered<=d.promised on_time,
 e.experiment_group grp, c.rider_cost_per_order rider,
 0.22*(d.gmv-d.discount)+d.fee net_rev
from dedup d
left join refunds r on r.base_id=d.order_id
left join read_csv_auto('data/experiment_assignment.csv') e using(customer_id)
join read_csv_auto('data/cost_rider_by_hour.csv') c on c.hour=hour(d.ts)
where d.status='DELIVERED' and not d.is_test;
-- every night-enabled store x every night since launch, including empty ones
create or replace table store_nights as
with n as (select unnest(generate_series(date '2026-09-28',
   (select max(ts)::date from orders), interval 1 day))::date d),
s as (select store_id, city from read_csv_auto('data/stores.csv') where night_enabled)
select s.store_id, s.city, n.d, date_trunc('week',n.d)::date as week, count(o.order_id) n_orders, 2300::double cost
from s cross join n left join orders o on o.store_id=s.store_id and o.night and o.ts::date=n.d
group by all;
create or replace table econ as
select o.*, coalesce(s.cost/s.n_orders,0) store_cost,
 net_rev-rider-7-coalesce(s.cost/s.n_orders,0) cm
from orders o left join store_nights s on o.night and s.store_id=o.store_id and s.d=o.ts::date;
