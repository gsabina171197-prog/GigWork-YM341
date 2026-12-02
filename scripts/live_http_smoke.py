import requests as rq, json
from datetime import datetime,timedelta
from pathlib import Path
base='http://127.0.0.1:8000/api/v1'; ev=[]
def call(method,path,token=None,body=None,expect=200):
 r=rq.request(method,base+path,headers={'Authorization':'Bearer '+token} if token else {},json=body,timeout=10);ev.append({'method':method,'path':path,'status':r.status_code,'expected':expect});assert r.status_code==expect,(path,r.status_code,r.text[:500]);return r.json()
def login(email):return call('POST','/auth/login',body={'email':email,'password':'Demo12345!'})['access_token']
try:
 call('POST','/demo/reset');w=login('calisan1@gigwork.local');b=login('ik@etkinlikpro.local');a=login('admin@gigwork.local');u=call('GET','/me',w);biz=call('GET','/me',b);rows=call('GET',f'/workers/{u["id"]}/assignments',w);s=next(x for x in rows if 'Kongre karşılama' in x['title']);sid=s['shift_id'];aid=s['assignment_id'];detail=call('GET',f'/shifts/{sid}',w)
 call('POST','/demo/clock',body={'at':s['start_at']}); point={'lat':detail['lat'],'lng':detail['lng'],'accuracy_m':10};call('POST',f'/assignments/{aid}/check-in',w,point)
 now=datetime.fromisoformat(s['start_at'])+timedelta(minutes=31);j=call('POST','/demo/clock',body={'at':now.isoformat()});assert j['jobs']['no_show']>=1
 candidate=None
 for n in range(2,9):
  try:
   t=login(f'calisan{n}@gigwork.local')
  except Exception:continue
  offers=call('GET','/backup-offers',t)
  if offers:
   candidate=(t,offers[0]);break
 assert candidate,'No candidate offer'
 t,offer=candidate;call('POST',f'/backup-offers/{offer["id"]}/accept',t)
 # Checkout and pay Ali, without assuming candidate's own attendance.
 call('POST','/demo/clock',body={'at':s['end_at']});check=call('POST',f'/assignments/{aid}/check-out',w,point);assert check['status']=='COMPLETED'
 final=call('POST',f'/assignments/{aid}/approve-hours',b,{});assert final['status']=='PAYMENT_RECORDED';pay=call('GET',f'/assignments/{aid}/earnings',b);assert pay['business_total']=='1305.00',pay
 logs=call('GET','/admin/audit-log',a);print('PAY',pay);print('PASS',len(ev),'HTTP requests, confirmed payment record')
 out={'result':'PASS','requests':ev,'earnings':pay,'scope':'Actual local Uvicorn HTTP flow: reset, roles, check-in, no-show, backup acceptance, checkout, approved pay. Not browser testing.'}
except Exception as e:
 print('FAIL',repr(e));out={'result':'INCOMPLETE','requests':ev,'error':str(e),'scope':'Local HTTP flow; browser not tested'}
(Path(__file__).resolve().parents[1] / 'docs/evidence/live-http-smoke.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))

if out["result"] != "PASS": raise SystemExit(1)
