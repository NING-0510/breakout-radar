import unittest, tempfile, sqlite3, datetime as dt, json
from pathlib import Path
from unittest.mock import patch
import update
class Tests(unittest.TestCase):
 def test_twse(self):
  j={'tables':[{'fields':['證券代號','開盤價','最高價','最低價','收盤價','成交股數'],'data':[['2330','100','110','90','105','1,000'],['bad','--','110','90','105','1']]}]}
  with patch.object(update,'get',return_value=j):
   self.assertEqual(update.daily(dt.date(2026,1,5),'TWSE'),[('2330','2026-01-05',100,110,90,105,1000)])
 def test_tpex(self):
  j={'tables':[{'fields':['代號','開盤','最高','最低','收盤','成交股數'],'data':[['6488','100','110','90','105','1,000']]}]}
  with patch.object(update,'get',return_value=j): self.assertEqual(update.daily(dt.date(2026,1,5),'TPEX')[0][-1],1000)
 def test_export(self):
  db=sqlite3.connect(':memory:');db.execute('create table prices(code,day,o,h,l,c,v)')
  db.executemany('insert into prices values(?,?,?,?,?,?,?)',[('2330',str(dt.date(2025,1,1)+dt.timedelta(days=i)),i+1,i+1,i+1,i+1,100) for i in range(120)])
  with tempfile.TemporaryDirectory() as d,patch.object(update,'DATA',Path(d)):
   update.export(db,{'2330':('TWSE','測試')});s=json.loads((Path(d)/'index.json').read_text())['stocks'][0];self.assertEqual(s['ma20'],110.5);self.assertEqual(s['ma120'],60.5)
 def test_unknown_schema(self):
  with patch.object(update,'get',return_value={}):
   with self.assertRaises(ValueError):update.daily(dt.date(2026,1,5),'TWSE')
if __name__=='__main__':unittest.main()
