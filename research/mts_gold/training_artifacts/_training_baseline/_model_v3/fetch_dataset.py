"""Fetch source bars and append as-of data to the unchanged v2.1 row/target schema."""
import concurrent.futures as cf
import hashlib
import json
import time
import urllib.request
import urllib.parse
import zipfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'ma5_multihorizon_v21/Dataset_X_y.csv.gz'
RAW = ROOT / 'raw'
RAW.mkdir(exist_ok=True)
ARCHIVE = ROOT / 'raw_responses.zip'
if ARCHIVE.exists() and not any(RAW.iterdir()):
    with zipfile.ZipFile(ARCHIVE) as archive:
        for member in archive.infolist():
            if Path(member.filename).name != member.filename:
                raise ValueError('Unsafe archive member')
        archive.extractall(RAW)
INDICES = {'sp500':'^GSPC','nasdaq':'^IXIC','dow':'^DJI','nasdaq100':'^NDX','russell2000':'^RUT','set':'^SET.BK','nikkei225':'^N225','hangseng':'^HSI','straits_times':'^STI','ftse100':'^FTSE','dax':'^GDAXI','cac40':'^FCHI','eurostoxx50':'^STOXX50E','asx200':'^AXJO','kospi':'^KS11','shanghai':'000001.SS'}
AUDIT=[]

def request(url, filename):
    path=RAW/filename
    if path.exists(): return path.read_bytes()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=45) as response: body=response.read()
            path.write_bytes(body)
            return body
        except Exception:
            if attempt==2: raise
            time.sleep(attempt+1)

def crypto(symbol,start,end):
    pieces=[]; urls=[]
    cursor=start.floor('15min')
    while cursor<end:
        stop=min(cursor+pd.Timedelta(days=7),end)
        query=urllib.parse.urlencode(dict(symbol=symbol,interval='15m',startTime=int(cursor.timestamp()*1000),endTime=int(stop.timestamp()*1000)-1,limit=1000))
        url='https://api.binance.th/api/v1/klines?'+query
        payload=json.loads(request(url,hashlib.sha256(url.encode()).hexdigest()+'.json'))
        if not isinstance(payload,list) or len(payload)>=1000: raise ValueError(str(payload)[:120])
        pieces.extend(payload);urls.append(url);cursor=stop
    cols=['open_time','open','high','low','close','volume','close_time','quote_volume','trade_count','taker_buy_volume','taker_buy_quote_volume','ignore']
    d=pd.DataFrame(pieces,columns=cols).drop_duplicates('open_time').sort_values('open_time')
    for col in cols: d[col]=pd.to_numeric(d[col],errors='raise')
    d['timestamp']=pd.to_datetime(d.open_time,unit='ms',utc=True)
    d['available_at']=d.timestamp+pd.Timedelta(minutes=15)
    d=d[d.available_at<=end].copy()
    AUDIT.append(dict(series=symbol,provider='Binance TH API',urls=urls,availability='bar end; historical publication latency unknown',volume_units='base token; quote volume USDT'))
    return symbol.lower(),d[['timestamp','available_at','open','high','low','close','volume','quote_volume','trade_count','taker_buy_volume','taker_buy_quote_volume']]

def index(name,symbol,start,end):
    url='https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(symbol,safe='')+'?'+urllib.parse.urlencode(dict(period1=int(start.timestamp()),period2=int((end+pd.Timedelta(days=1)).timestamp()),interval='1d'))
    payload=json.loads(request(url,name+'.json'))['chart']
    if payload.get('error'): raise ValueError(str(payload['error']))
    item=payload['result'][0];d=pd.DataFrame(item['indicators']['quote'][0]);d['timestamp']=pd.to_datetime(item['timestamp'],unit='s',utc=True)
    # UTC date + two days is a declared conservative daily availability assumption.
    d['available_at']=d.timestamp.dt.normalize()+pd.Timedelta(days=2)
    d=d[d.close.notna() & (d.timestamp<end)].copy()
    AUDIT.append(dict(series=name,symbol=symbol,provider='Yahoo Finance chart',url=url,currency=item['meta'].get('currency'),availability='observation UTC date + 2 calendar days (assumption, not verified original release)',volume_units='provider reported index volume; definition differs by index, zero treated as unavailable'))
    if 'volume' in d: d.loc[d.volume<=0,'volume']=float('nan')
    return name,d[['timestamp','available_at','open','high','low','close','volume']]

def main():
    base=pd.read_csv(SOURCE);decisions=pd.to_datetime(base.decision_at,utc=True)
    start=decisions.min()-pd.Timedelta(days=40);end=decisions.max()
    jobs=[];failures=[];sources={}
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for symbol in ['PAXGUSDT','BTCUSDT','XAUTUSDT']:jobs.append((symbol,pool.submit(crypto,symbol,start,end)))
        for name,symbol in INDICES.items():jobs.append((name,pool.submit(index,name,symbol,start,end)))
        for name,job in jobs:
            try:
                key,d=job.result();sources[key]=d
                print(key,len(d),flush=True)
            except Exception as exc:failures.append(dict(series=name,error=str(exc)));print(name,'FAILED',str(exc),flush=True)
    output=base.copy();coverage=[]
    for name,d in sources.items():
        d.to_csv(ROOT/(name+('_15m.csv.gz' if name.endswith('usdt') else '_1d.csv.gz')),index=False)
        left=pd.DataFrame({'decision':decisions,'row':range(len(base))}).sort_values('decision')
        right=d.sort_values('available_at')
        tolerance=pd.Timedelta(minutes=15) if name.endswith('usdt') else pd.Timedelta(days=7)
        joined=pd.merge_asof(left,right,left_on='decision',right_on='available_at',direction='backward',tolerance=tolerance).sort_values('row')
        for col in ['close','volume','quote_volume','trade_count','taker_buy_volume','taker_buy_quote_volume','available_at']:
            if col in joined:output['v3_'+name+'_'+col]=joined[col].to_numpy()
        output['v3_'+name+'_age_minutes']=((joined.decision-joined.available_at).dt.total_seconds()/60).to_numpy()
        coverage.append(dict(series=name,source_rows=len(d),first=str(d.timestamp.min()),last=str(d.timestamp.max()),close_match_rate=float(joined.close.notna().mean()),volume_match_rate=float(joined.volume.notna().mean()),volume_nonzero_rows=int(d.volume.gt(0).sum()),resolution='15m' if name.endswith('usdt') else '1d'))
    output.to_csv(ROOT/'Dataset_X_y_v3.csv.gz',index=False)
    pd.DataFrame(coverage).to_csv(ROOT/'coverage.csv',index=False)
    columns=[dict(column=c,origin='unchanged v2.1' if c in base else 'new fetched source',null_rate=float(output[c].isna().mean())) for c in output]
    pd.DataFrame(columns).to_csv(ROOT/'column_inventory.csv',index=False)
    manifest=dict(created_at=pd.Timestamp.now(tz='UTC').isoformat(),source=str(SOURCE.relative_to(ROOT.parent)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),source_rows=len(base),source_columns=len(base.columns),output_rows=len(output),output_columns=len(output.columns),study_first=str(decisions.min()),study_last=str(end),sources=AUDIT,failures=failures,models_trained=False)
    (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2))
    # Original values and labels must survive the append operation.
    pd.testing.assert_frame_equal(output[base.columns],base)
    assert len(output)==len(base) and output.decision_at.equals(base.decision_at)
    print('SAVED',output.shape,'failures',failures,flush=True)

if __name__=='__main__':main()
