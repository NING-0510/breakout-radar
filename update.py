import datetime as dt, sqlite3, json, time, argparse
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
ROOT=Path(__file__).parent; DATA=ROOT/'docs/data'; DATA.mkdir(parents=True,exist_ok=True)
S=requests.Session(); S.headers['User-Agent']='BreakoutRadar research/1.0'
def get(url,params=None):
 for i in range(3):
  try:
   r=S.get(url,params=params,timeout=45); r.raise_for_status(); return r.json()
  except (requests.RequestException,ValueError):
   if i==2: raise
   time.sleep(5*(i+1))
def num(v): return float(str(v).replace(',','').strip())
def universe():
    out = {}
    sources = [
        ('TWSE', 'https://openapi.twse.com.tw/v1/opendata/t187ap03_L'),
        ('TPEX', 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O')
    ]
    for market, url in sources:
        rows = get(url)
        found = {}

        for r in rows:
            code = str(
                r.get('公司代號') or
                r.get('SecuritiesCompanyCode') or ''
            ).strip()

            name = str(
                r.get('公司簡稱') or
                r.get('CompanyAbbreviation') or ''
            ).strip()

            if code.isdigit() and len(code) == 4 and name:
                found[code] = (market, name)

        print(f'{market} 股票名冊: {len(found)} 檔', flush=True)

        if len(found) < 100:
            raise ValueError('股票名冊不完整 ' + market)

        out.update(found)

    return out
def daily(day,market):
 if market=='TWSE':
  j=get('https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX',{'date':day.strftime('%Y%m%d'),'type':'ALLBUT0999','response':'json'})
  tables=j.get('tables',[]); table=next((t for t in tables if '證券代號' in t.get('fields',[]) and '收盤價' in t.get('fields',[])),None)
  if table is None:
   if '沒有' in j.get('stat',''): return []
   raise ValueError(str(j.get('stat','TWSE schema changed')))
  fields=table['fields']; rows=table['data']; keys=['證券代號','開盤價','最高價','最低價','收盤價','成交股數']
 else:
  j=get('https://www.tpex.org.tw/www/zh-tw/afterTrading/dailyQuotes',{'date':day.strftime('%Y/%m/%d'),'response':'json'})
  table=next((t for t in j.get('tables',[]) if '收盤' in t.get('fields',[]) or '收盤價' in t.get('fields',[])),None)
  if table is None:
   if j.get('stat')=='ok' and not j.get('tables'): return []
   raise ValueError('TPEx schema/no data: '+str(j.get('stat')))
  fields=table['fields']; rows=table['data']; keys=[next(k for k in choices if k in fields) for choices in [('代號','證券代號'),('開盤','開盤價'),('最高','最高價'),('最低','最低價'),('收盤','收盤價'),('成交股數',)]]
 result=[]
 for row in rows:
  try:
   code,*values=[row[fields.index(k)] for k in keys]; o,h,l,c,v=map(num,values)
   if min(o,h,l,c)>0 and l<=min(o,c)<=max(o,c)<=h and v>=0: result.append((str(code).strip(),day.isoformat(),o,h,l,c,int(v)))
  except (ValueError,TypeError,IndexError): continue
 return result

def export(db,u):
 summary=[]; latest=db.execute('select max(day) from prices').fetchone()[0]
 for code,(market,name) in u.items():
  rows=db.execute('select day,o,h,l,c,v from prices where code=? order by day desc limit 300',(code,)).fetchall()[::-1]
  if not rows: continue
  closes=[r[4] for r in rows]; ma=lambda n:round(sum(closes[-n:])/n,2) if len(rows)>=n else None
  item=dict(code=code,name=name,market=market,date=rows[-1][0],close=closes[-1],ma20=ma(20),ma60=ma(60),ma120=ma(120),bars=len(rows),volume=rows[-1][5]); summary.append(item)
  (DATA/f'{code}.json').write_text(json.dumps(rows),encoding='utf8')
 (DATA/'index.json').write_text(json.dumps(dict(date=latest,stocks=summary),ensure_ascii=False),encoding='utf8')
def main():
 p=argparse.ArgumentParser(); p.add_argument('--days',type=int,default=10); a=p.parse_args();
 if not 1<=a.days<=730: p.error('--days must be 1..730')
 u=universe(); db=sqlite3.connect(ROOT/'prices.sqlite'); db.executescript('create table if not exists prices(code text,day text,o real,h real,l real,c real,v integer,primary key(code,day)); create table if not exists completed(day text,market text,primary key(day,market));')
 now=dt.datetime.now(ZoneInfo('Asia/Taipei')); today=now.date() if now.hour>=16 else now.date()-dt.timedelta(days=1); errors=[]
 for offset in range(a.days-1,-1,-1):
  day=today-dt.timedelta(days=offset)
  if day.weekday()>4: continue
  for market in ('TWSE','TPEX'):
   if db.execute('select 1 from completed where day=? and market=?',(day.isoformat(),market)).fetchone(): continue
   try:
    rows=[r for r in daily(day,market) if r[0] in u and u[r[0]][0]==market]
    if rows and len(rows) < max(100, int(sum(m==market for m,n in u.values())*0.65)):
     raise ValueError('行情覆蓋率不足: '+str(len(rows)))
    if rows:
     with db:
      db.executemany('insert or replace into prices values(?,?,?,?,?,?,?)',rows); db.execute('insert or replace into completed values(?,?)',(day.isoformat(),market))
    print(day,market,len(rows),flush=True)
   except Exception as e: errors.append(f'{day} {market}: {e}'); print(errors[-1],flush=True)
   time.sleep(3)
 if errors: raise RuntimeError('\n'.join(errors))
 if not db.execute('select 1 from prices limit 1').fetchone(): raise RuntimeError('No prices')
 dates=[db.execute('select max(day) from completed where market=?',(m,)).fetchone()[0] for m in ('TWSE','TPEX')]
 if not dates[0] or dates[0]!=dates[1]: raise RuntimeError('兩市場更新日期不一致: '+str(dates))
 export(db,u)
if __name__=='__main__': main()
