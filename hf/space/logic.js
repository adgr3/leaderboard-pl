/* Czysta logika strony: ranking główny i wspólne funkcje pomocnicze.
   Ten sam plik działa w przeglądarce (window.LB) i w testach Node (module.exports). */
const LM15=["arc-challenge","arc-easy","blimp","ewok","hellaswag","lambada","mathqa","medmcqa","multiblimp-pl","piqa","pubmedqa","social-iqa","wikitext-2","winogrande","wsc273"];

function isComparable(r){ return r.status==='measured' && !(r.deviations||'') && r.verification!=='unverified' && r.comparable!==false; }

function computeRanking(rows, bench){
  const byMB={};
  for(const r of rows){
    if(!LM15.includes(r.benchmark)) continue;
    if(!isComparable(r)) continue;
    const key=r.model+'||'+r.benchmark;
    const cur=byMB[key];
    if(!cur){ byMB[key]=r; }
    else { // whoever measured it: more items first, then the newer one, then file name
      const a=[r.n||0,r.date||''], c=[cur.n||0,cur.date||''];
      const i=a.findIndex((v,j)=>v!==c[j]);
      if(i<0 ? (r.file||'')<(cur.file||'') : a[i]>c[i]) byMB[key]=r;
    }
  }
  const chosen={};
  for(const key in byMB){
    const [m,b]=key.split('||');
    (chosen[m]=chosen[m]||{})[b]=byMB[key];
  }
  const benchStats={};
  for(const b of LM15){
    const vals=Object.values(chosen).map(m=>m[b]).filter(Boolean).map(r=>r.score_display??r.score).filter(v=>v!=null);
    if(vals.length) benchStats[b]={min:Math.min(...vals),max:Math.max(...vals)};
  }
  const avg={};
  for(const m in chosen){
    const recs=chosen[m];
    let complete=true; const norms=[];
    for(const b of LM15){
      const r=recs[b];
      if(!r || (r.score_display??r.score)==null){ complete=false; break; }
      const st=benchStats[b]; const v=r.score_display??r.score;
      let nv=(v-st.min)/((st.max-st.min)||1);
      const d=(bench[b]||{}).direction;
      if(d==='lower') nv=1-nv;
      norms.push(nv);
    }
    if(complete && norms.length===LM15.length) avg[m]=100*norms.reduce((a,b)=>a+b,0)/norms.length;
  }
  const star={};
  for(const m in chosen) star[m]=Object.values(chosen[m]).some(r=>r.measured_by==='adgr3');
  const rankData={models:Object.keys(chosen),chosen,avg,star};
  rankData.models.sort((a,b)=>{
    const aHas=avg[a]!=null, bHas=avg[b]!=null;
    if(aHas!==bHas) return aHas?-1:1;
    if(aHas) return (avg[b]-avg[a]) || a.localeCompare(b);
    return a.localeCompare(b);
  });
  return rankData;
}

function bestPerColumn(rankData, bench){
  const best={avg:null};
  for(const b of LM15) best[b]=null;
  for(const b of LM15){
    let bestVal=null,bestModel=null;
    const dir=(bench[b]||{}).direction||'higher';
    for(const m of rankData.models){
      const r=(rankData.chosen[m]||{})[b];
      if(!r) continue;
      const v=r.score_display??r.score;
      if(v==null) continue;
      if(bestVal===null){bestVal=v;bestModel=m;}
      else if(dir==='lower'){ if(v<bestVal){bestVal=v;bestModel=m;} }
      else { if(v>bestVal){bestVal=v;bestModel=m;} }
    }
    best[b]=bestModel;
  }
  let ba=null,bm=null;
  for(const m of rankData.models){
    if(rankData.avg[m]==null) continue;
    if(ba===null||rankData.avg[m]>ba){ba=rankData.avg[m];bm=m;}
  }
  best.avg=bm;
  return best;
}

const LB={LM15,isComparable,computeRanking,bestPerColumn};
if(typeof window!=='undefined') window.LB=Object.assign(window.LB||{},LB);
if(typeof module!=='undefined' && module.exports) module.exports=LB;
