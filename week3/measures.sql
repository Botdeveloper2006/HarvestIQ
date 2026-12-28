create macro dt(x) as try_strptime(x,['%Y-%m-%d','%d-%m-%Y','%d/%m/%y','%d-%b-%y'])::date;
create table staged as
select filename,txn_no,dt(txn_date) d,dt(pay_date) paid,
case when upper(type) in ('SALE','DESP') then 'sale' else 'buy' end side,
case when side='sale' then party_code end buyer,
case when upper(variety) in ('VIRAL','FNGR','FINGER') then 'finger' else 'bulb' end form,
case when grade in ('P','Pol','Polished') then 'polished' else 'unpolished' end finish,
case when crop_year='Old' then 'old' when crop_year is null then 'unknown' else 'new' end age,
round(qty::double*case unit when 'Bags' then .7 when 'Kg' then .01 else 1 end,4)::decimal(16,4) q,
round(rate::double*if(rate::double<300,100,1),2) price,amount::double billed,
case when rn>1 then 'duplicate' when contains(lower(coalesce(party_name,'')),'test') then 'test'
when d is null or d not between date '2025-12-01' and date '2026-11-30' then 'date'
else 'kept' end status
from (select *,row_number() over(partition by txn_no,txn_date,type,party_code,party_name,mobile,village,variety,grade,qty,unit,rate,amount,market,pay_date,remarks,crop_year,curcumin order by filename) rn from source_rows);
create table audit as select filename,status,count(*) n from staged group by all;
create table excluded as select filename,txn_no,status from staged where status!='kept';
create table trades as select row_number() over(order by d,txn_no,filename,side,form,finish,age,q,price,billed,buyer,paid) id,
* exclude(status),date_trunc('month',d) m,round(q*price,2) trade_value,
round(billed-q*price,2) discrepancy from staged where status='kept';
create table benchmarks as
select a.d,a.finish,a.age,f.form,coalesce(max(a.modal) filter(a.form=f.form),
if(f.form='bulb',.88*max(a.modal) filter(a.form='finger'),null)) benchmark,
count(a.modal) filter(a.form=f.form)=0 estimated
from market a cross join (values ('finger'),('bulb')) f(form)
where lower(a.market)='erode' group by 1,2,3,4;
create table comparisons as select t.*,benchmark,estimated,price-benchmark gap_inr_q,
case when benchmark is null then 'no data' when estimated then '88% finger' else 'direct' end basis
from trades t left join benchmarks using(d,form,finish,age);
create table purchases as select m,form,finish,age,sum(q) bought,sum(trade_value)/sum(q) avg_buy,
count(benchmark) matched,sum(benchmark*q)/sum(q) filter(benchmark is not null) market_avg,
sum(gap_inr_q*q)/sum(q) filter(benchmark is not null) paid_gap from comparisons where side='buy' group by all;
create table sales as select m,buyer,form,finish,age,sum(q) sold,sum(trade_value)/sum(q) avg_sell,
count(benchmark) matched,sum(gap_inr_q*q)/sum(q) filter(benchmark is not null) received_gap
from comparisons where side='sale' group by all;
create table delays as select m,buyer,count(*) invoices,count(*) filter(paid is null) unpaid,
count(*) filter(paid<d) negative_dates,count(*) filter(paid>=d) settled,
avg(paid-d) filter(paid>=d) avg_days,max(paid-d) filter(paid>=d) max_days
from trades where side='sale' group by all;
create table weekly as with daily as (select d,sum(arrivals_q) arrivals,avg(modal) price from market where lower(market)='erode' group by d)
select date_trunc('week',day) week_start,count(price) price_days,sum(arrivals) arrivals_q,avg(price) modal_inr_q
from generate_series(date '2025-12-01',date '2026-11-30',interval 1 day) c(day) left join daily on day=d group by all;
create table stock as with flow as (
select months.m,k.form,k.finish,k.age,coalesce(sum(q) filter(side='buy'),0) bought,
coalesce(sum(q) filter(side='sale'),0) sold
from (select distinct m from trades) months cross join (select distinct form,finish,age from trades) k
left join trades using(m,form,finish,age) group by all)
select flow.*,sum(bought-sold) over(partition by form,finish,age order by m) closing,
closing-bought+sold opening from flow;
create table monthly as select m,form,finish,sum(opening) opening,sum(bought) bought,sum(sold) sold,sum(closing) closing,
(select sum(trade_value)/sum(q) from trades t where t.m=s.m and t.form=s.form and t.finish=s.finish and side='buy') avg_buy,
(select sum(trade_value)/sum(q) from trades t where t.m=s.m and t.form=s.form and t.finish=s.finish and side='sale') avg_sell
from stock s group by 1,2,3;
create table margins as
with ref as (select date_trunc('month',d) m,form,finish,age,avg(benchmark) ref_price,count(benchmark) days_observed from benchmarks group by all)
select x.*,b.txn_no purchase_id,s.txn_no sale_id,b.d purchased,s.d sold,s.form,s.finish,s.age,
s.price sale_rate,b.price buy_rate,ref_price,days_observed,
s.d-b.d held_days,date_diff('month',b.d,s.d) held_months,
round(x.units*(s.price-b.price),2) gross_margin,
round(x.units*if(s.finish='polished',150,0),2) polish,
round(x.units*100*held_days*cost.daily,2) holding_cost,
round(x.units*held_months*90,2) scenario_cost,
gross_margin-polish-holding_cost net_margin,
round(x.units*(s.price-ref_price)-polish-holding_cost,2) holding_gain,
round(x.units*(s.price-ref_price)-polish-scenario_cost,2) scenario_gain
from allocations x join trades s on s.id=x.sid left join trades b on b.id=x.bid
left join ref on (b.m,b.form,b.finish,b.age)=(ref.m,ref.form,ref.finish,ref.age) cross join cost;
