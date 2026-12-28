import duckdb,sys,collections,csv
from pathlib import Path
root=Path(__file__).parent
out=root/'results'
out.mkdir(exist_ok=True)
c=duckdb.connect()
db=c.execute
db("set threads=1")
db("create view source_rows as from read_csv('"+str(Path(sys.argv[1]).resolve().as_posix()).replace("'","''")+"/BTT_book_*.csv',all_varchar=true,filename=true)")
db("create table market(d date,market varchar,form varchar,finish varchar,age varchar,modal double,arrivals_q double,primary key(d,market,form,finish,age))")
if (root/'market.csv').exists():
    db("insert into market select * from read_csv_auto(?)",[str(root/'market.csv')])
db("create table cost(daily double)")
db("insert into cost values (?)",[float(sys.argv[2]) if len(sys.argv)>2 else None])
sql=(root/'measures.sql').read_text()
a,b=sql.split('create table margins as')
db(a)
db("update audit set filename=parse_filename(filename);update excluded set filename=parse_filename(filename);update trades set filename=parse_filename(filename);update comparisons set filename=parse_filename(filename)")
db('create table allocations(bid bigint,sid bigint,units decimal(16,4))')
queues=collections.defaultdict(collections.deque)
rows=[]
for i,k,side,q in db("select id,form||finish||age,side,q from trades order by id").fetchall():
    queue=queues[k]
    if side=='buy':
        queue.append([i,q])
        continue
    while queue and q:
        lot=queue[0]
        used=min(q,lot[1])
        rows.append((lot[0],i,used))
        lot[1]-=used
        q-=used
        if not lot[1]: queue.popleft()
    if q: rows.append((None,i,q))
db('begin')
c.executemany('insert into allocations values(?,?,?)',rows)
db('commit')
db('create table margins as'+b)
assert db("select sum(n)=(select count(*) from source_rows) from audit").fetchone()[0]
assert db("select sum(units)=(select sum(q) from trades where side='sale') from margins").fetchone()[0]
assert not db('select count(*) from margins where held_days<0').fetchone()[0]
assert db('select count(*)=(select count(*) from trades) from comparisons').fetchone()[0]
with (out/'coverage.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['table','rows','all_null_columns'])
    for name in 'audit excluded comparisons purchases sales delays weekly stock monthly margins'.split():
        cols=[x[0] for x in db('describe '+name).fetchall()]
        n,*counts=db('select count(*),'+','.join('count("'+x+'")' for x in cols)+' from '+name).fetchone()
        w.writerow([name,n,' '.join(x for x,y in zip(cols,counts) if not y)])
        db(f"copy (from {name} order by all) to ? (header, null 'NA')",[str(out/(name+'.csv'))])
for q in ["select status,count(*) from staged group by 1","select side,count(*),sum(q),countif(abs(discrepancy)>1) from trades group by 1","select sum(invoices),sum(unpaid),sum(negative_dates),sum(settled) from delays","select sum(units),sum(gross_margin),countif(held_months=7 and month(purchased)=3) from margins where bid is not null"]:
    print(db(q).fetchall())
