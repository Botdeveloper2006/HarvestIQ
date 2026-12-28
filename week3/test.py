from pathlib import Path
import tempfile,shutil,subprocess,sys,csv
with tempfile.TemporaryDirectory() as p:
    r=Path(p)
    for f in ['run.py','measures.sql']: shutil.copy(Path(__file__).parent/f,r)
    (r/'BTT_book_test.csv').write_text("""TXN_NO,TXN_DATE,TYPE,PARTY_CODE,PARTY_NAME,MOBILE,VILLAGE,VARIETY,GRADE,QTY,UNIT,RATE,AMOUNT,MARKET,PAY_DATE,REMARKS,CROP_YEAR,CURCUMIN
A,2026-03-01,PUR,F1,,,,Bulb,P,100,Kg,100,10000,Erode,,,New,
B,2026-10-01,SALE,C1,,,,Bulb,P,1,Qtl,15000,15000,Erode,04-10-2026,,New,
""")
    (r/'market.csv').write_text("""d,market,form,finish,age,modal,arrivals_q
2026-03-01,Erode,finger,polished,new,12500,25
2026-10-01,Erode,finger,polished,new,14000,10
2026-10-01,Erode,bulb,polished,new,13000,20
""")
    subprocess.run([sys.executable,str(r/'run.py'),p,'0.02'],check=True)
    def data(name):
        with (r/'results'/(name+'.csv')).open() as f: return list(csv.DictReader(f))
    assert [float(x['benchmark']) for x in data('comparisons')]==[11000,13000]
    m=data('margins')[0]
    assert float(m['scenario_gain'])==3220 and float(m['holding_gain'])==3422
    assert float(data('delays')[0]['avg_days'])==3
