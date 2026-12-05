"""Copy upstream v2/v2.1 source history and preserve provenance; no network or model fitting."""
import gzip,hashlib,json,shutil
from pathlib import Path
import pandas as pd
OUT=Path(__file__).resolve().parent
GOLD=OUT.parents[3]
records=[]
def copy(src, dest, compress=False, role='source'):
 dst=OUT/dest;dst.parent.mkdir(parents=True,exist_ok=True)
 if compress:
  with src.open('rb') as a,gzip.open(dst,'wb') as b:shutil.copyfileobj(a,b)
  assert gzip.open(dst,'rb').read()==src.read_bytes()
 else:
  shutil.copy2(src,dst);assert src.read_bytes()==dst.read_bytes()
 records.append(dict(original_path=str(src.relative_to(GOLD)),copied_path=str(dst.relative_to(OUT)),role=role,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),copy_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),compression='gzip' if compress else 'unchanged'))
for f in sorted((GOLD/'feature_data').glob('*.csv')):copy(f,'reference_history/'+f.name+'.gz',True)
for name in ['manifest.json'] :copy(GOLD/'feature_data'/name,'metadata/reference_'+name)
for name in ['source_metadata.json','manifest.json']:copy(GOLD/'data'/name,'metadata/mts_'+name)
for name in ['bars.csv','native_bars.csv']:copy(GOLD/'data'/name,'mts_history/'+name+'.gz',True)
for f in sorted((GOLD/'data').glob('SP500*.csv')):copy(f,'uploaded_unverified/'+f.name+'.gz',True,role='auxiliary upload; not established v2 training input')
for f in sorted((GOLD/'data').glob('XAUUSDT*.csv')):copy(f,'uploaded_unverified/'+f.name+'.gz',True,role='auxiliary upload; not established v2 training input')
for src,dest in [('snapshots/mts_gold_2025_2026_asof_2026-11-07.zip','raw_archives/mts_snapshot.zip'),('snapshots/snapshot.json','metadata/mts_snapshot.json'),('feature_artifacts/reference_sources_asof_2026-11-07.zip','raw_archives/reference_snapshot.zip'),('feature_artifacts/manifest.json','metadata/market_features_manifest.json'),('feature_artifacts/coverage.csv','metadata/market_features_coverage.csv'),('analysis/docs/feature_sources.md','metadata/feature_sources.md'),('feature_artifacts/market_features_15m.csv.gz','upstream/market_features_15m.csv.gz'),('training_artifacts/_training_baseline/model1_15m_priceMA/prepared_X_y_context.csv.gz','upstream/prepared_X_y_context.csv.gz'),('training_artifacts/_training_baseline/ma5_multihorizon_v2/experiment.py','lineage_code/v2_experiment.py'),('training_artifacts/_training_baseline/ma5_multihorizon_v21/experiment.py','lineage_code/v21_experiment.py'),('code/model1_15m_waterfall.py','lineage_code/model1_15m_waterfall.py'),('code/model1_15m_priceMA.py','lineage_code/model1_15m_priceMA.py'),('code/features.py','lineage_code/features.py')]:copy(GOLD/src,dest,role='lineage or archived source')
(OUT/'copy_manifest.json').write_text(json.dumps(records,indent=2))
inventory=[]
for folder in ['reference_history','mts_history','uploaded_unverified']:
 for f in sorted((OUT/folder).glob('*.gz')):
  d=pd.read_csv(f,low_memory=False);t=next((c for c in ['timestamp','Date'] if c in d),None)
  inventory.append(dict(file=str(f.relative_to(OUT)),rows=len(d),columns='|'.join(d.columns),first=str(d[t].min()) if t else '',last=str(d[t].max()) if t else '',has_available_at='available_at' in d,volume_null_rate=float(d['volume' if 'volume' in d else 'Volume'].isna().mean()) if any(c in d for c in ['volume','Volume']) else None))
pd.DataFrame(inventory).to_csv(OUT/'source_inventory.csv',index=False)
print('Copied',len(records),'files; inventoried',len(inventory),'histories')
