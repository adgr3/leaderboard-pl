/* Zakładka „Modele instruct”: jeden wiersz na model, kolumny = testy po treningu.
   Wyniki zespołu Bench mają pierwszeństwo przed areną autora Wróbla.
   Główna liczba komórki z wieloma wynikami: reguła w docs/GLOWNA_LICZBA.md (porownajRekordy).
   Ten sam plik działa w przeglądarce (window.INSTR) i w testach Node (module.exports). */
const ARENA_URL='https://huggingface.co/spaces/SlayerLab/post-training-arena';

const INSTRUCT_COLUMNS=[
  {key:'ifeval', label:'IFEval', benches:['IFEval'], arena:['ifeval']},
  {key:'ifbench', label:'IFBench', benches:['IFBench'], arena:['ifbench']},
  {key:'ifstruct', label:'IFStruct', benches:['IFStruct'], arena:['ifstruct']},
  {key:'multi_if', label:'Multi-IF', benches:['Multi-IF'], arena:['multi_if']},
  {key:'gpqa', label:'GPQA Diamond', benches:['GPQA Diamond (exploratory, CoT zero-shot)'], arena:['gpqa_diamond']},
  {key:'lcb_v6', label:'LiveCodeBench v6', benches:['LiveCodeBench v6 (code generation, release_v6)'], arena:['livecodebench_v6']},
  {key:'scicode', label:'SciCode', benches:['SciCode'], arena:['scicode']},
  {key:'ruler', label:'RULER', benches:['RULER'], arena:['ruler_128k','ruler']},
  {key:'bfcl', label:'BFCL V4', benches:['BFCL V4'], arena:['bfcl_v4']},
  {key:'terminal', label:'Terminal-Bench 2.1', benches:['Terminal-Bench 2.1'], arena:['terminal_bench_2_1']},
  {key:'claw_en', label:'Claw-Eval EN', benches:['Claw-Eval General (EN)'], arena:[]},
];

const MODEL_NAZWY={
  'lfm3-1.7b':{name:'LFM3-1.7B Instruct', alias:['instruct']},
  'lfm3-1.7b-base':{name:'LFM3-1.7B Base', alias:['base']},
  'wrobel-1.7b-sft':{name:'Wróbel 1.7B SFT', alias:['wrobel','slayer']},
  'bielik-11b-v3.1':{name:'Bielik 11B v3.1 Instruct'},
  'slayer1b-1.08':{name:'Slayer 1B 1.08', alias:['slayer']},
  'slayer1b-60000':{name:'Slayer 1B (60000)'},
};

/* modele z areny, które już mamy w leaderboardzie (dopasowanie po ręcznej liście) */
const ARENA_DO_NAS={
  'wrobel-sft':'wrobel-1.7b-sft',
  'wrobel-base':'lfm3-1.7b-base',
  'ref-lfm3-instruct':'lfm3-1.7b',
  'ref-bielik-11b':'bielik-11b-v3.1',
  'ref-bielik-1.5b':'bielik-1.5b-v3',
  'ref-qwen35-0.8b':'qwen3.5-0.8b-base',
};

/* warianty serwowania/ustawień tego samego modelu: jeden wiersz, resztę schowaj w „inne ustawienia”.
   p = kolejność głównej liczby, gdy są tylko warianty (mniejsze = bliżej ustawień domyślnych) */
const WARIANTY=[
  {n:'vllm-no-provider',p:5},
  {n:'vllm-t0.3',p:6},
  {n:'cardsampling',p:4},
  {n:'nothink',p:3},
  {n:'modal',p:2},
  {n:'vllm',p:1},
];

function escI(s){ return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

function bezAkcentow(s){
  return String(s??'').toLowerCase().replace(/ł/g,'l').normalize('NFD').replace(/[\u0300-\u036f]/g,'');
}

function rozlozModel(id){
  const low=String(id??'').toLowerCase();
  for(const w of WARIANTY){
    const suf='-'+w.n;
    if(low.endsWith(suf)) return {base:low.slice(0,-suf.length), wariant:w.n};
  }
  return {base:low, wariant:null};
}

function nazwaModelu(id){ return (MODEL_NAZWY[id]||{}).name||id; }

function fmtWartosc(v){
  if(v==null||Number.isNaN(Number(v))) return '—';
  return Number(v).toFixed(1)+'%';
}

function oczekujeNaPrScalenie(r){
  const s=r.source_pr_status||(r.source||{}).pr_status||'';
  return !!s && !s.startsWith('merged');
}

function priorytetWariantu(w){
  if(!w) return 0;
  const x=WARIANTY.find(v=>v.n===w);
  return x?x.p:9;
}

/* Wynik złożony z kilku przebiegów (np. kompozycja 32k GPQA) nie jest jedną liczbą nagłówkową. */
function czyZlozony(r){
  return !!(r.rerun_subset || (r.settings||{}).rerun_subset);
}

function budzetTokenow(r){
  const v=r.max_gen_toks!=null?r.max_gen_toks:(r.settings||{}).max_gen_toks;
  return typeof v==='number'?v:-1;
}

/* Reguła głównej liczby (docs/GLOWNA_LICZBA.md): najpierw oficjalny wiersz README testu,
   potem ustawienia zalecone przez autora modelu, potem czysty przebieg z największym budżetem. */
function porownajRekordy(a,b){
  const pw=priorytetWariantu(a._wariant)-priorytetWariantu(b._wariant);
  if(pw) return pw;
  const pz=(czyZlozony(a)?1:0)-(czyZlozony(b)?1:0);
  if(pz) return pz;
  const at=a.measured_by==='bench-team'?1:0, bt=b.measured_by==='bench-team'?1:0;
  if(at!==bt) return bt-at;
  const ak=/card_settings/.test(a.source_path||'')?1:0, bk=/card_settings/.test(b.source_path||'')?1:0;
  if(ak!==bk) return bk-ak;
  const ab=budzetTokenow(a), bb=budzetTokenow(b);
  if(ab!==bb) return bb-ab;
  const an=a.n||0, bn=b.n||0;
  if(an!==bn) return bn-an;
  return String(b.date||'').localeCompare(String(a.date||'')) || String(a.file||'').localeCompare(String(b.file||''));
}

function opisUstawien(settings){
  if(!settings||typeof settings!=='object') return 'brak';
  const czesci=Object.entries(settings).filter(([,v])=>v!=null&&v!=='').map(([k,v])=>`${k}: ${typeof v==='object'?JSON.stringify(v):v}`);
  return czesci.length?czesci.join(', '):'brak';
}

function znak(cls, sym, opis){
  return `<span class="pill znak${cls?' '+cls:''}" tabindex="0" data-opis="${escI(opis)}">${sym}</span>`;
}

function flagiRekordu(r){
  const out=[];
  if(r.measured_by==='adgr3') out.push(znak('','★','nasz pomiar (adgr3)'));
  if(r.measured_by==='model-card') out.push(znak('','ⓡ','wartość z karty modelu'));
  if(r.verification==='unverified') out.push(znak('','◇','wynik niepowtórzony (zgłoszenie niepowtórzone)'));
  if(r.deviations) out.push(znak('','†','odstępstwa od metodyki - opis w dymku wyniku'));
  if(oczekujeNaPrScalenie(r)) out.push(znak('oczek','O','oczekuje na zatwierdzenie w zespole Bench (otwarty PR)'));
  return out.join(' ');
}

function tipRekordu(r){
  const d=[];
  d.push(`<div><b>Wynik:</b> ${escI(fmtWartosc(r.score_display??r.score))}${r._wariant?` <span class="war">(wariant: ${escI(r._wariant)})</span>`:''}${r.n!=null?` · n: ${escI(r.n)}`:''}${r.stderr!=null?` · ± ${escI(r.stderr)}`:''}</div>`);
  d.push(`<div><b>Test:</b> ${escI(r.benchmark)} · <b>Metryka:</b> ${escI(r.metric)}</div>`);
  d.push(`<div><b>Ustawienia:</b> ${escI(opisUstawien(r.settings))}</div>`);
  d.push(`<div><b>Data:</b> ${escI(r.date||'brak')} · <b>Mierzył:</b> ${escI(r.measured_by||'brak')}</div>`);
  const pr=r.source_pr||(r.source||{}).pr;
  if(oczekujeNaPrScalenie(r)) d.push(`<div><b>Status:</b> czeka na zatwierdzenie w zespole Bench${pr?` (PR #${escI(pr.number)})`:''}</div>`);
  if(r.deviations) d.push(`<div><b>Odstępstwa:</b> ${escI(r.deviations)}</div>`);
  if(r.source_url) d.push(`<div><a href="${escI(r.source_url)}" target="_blank" rel="noopener">źródło: ${escI(String(r.source_path||'link').split('/').pop())}</a></div>`);
  return d.join('');
}

function tipAreny(a){
  const d=[`<div><b>Arena autora Wróbla:</b> ${escI(a.name||'')}${a.stage?` · etap ${escI(a.stage)}`:''}${a.params_b?` · ${escI(a.params_b)}B`:''}</div>`];
  if(a.hf_repo) d.push(`<div><b>Model:</b> ${escI(a.hf_repo)}</div>`);
  if(a.author) d.push(`<div><b>Zgłosił:</b> ${escI(a.author)}</div>`);
  d.push(`<div><a href="${escI(ARENA_URL)}" target="_blank" rel="noopener">post-training-arena</a></div>`);
  return d.join('');
}

function metaAreny(a){
  return {url:ARENA_URL, id:a.id, name:a.name, hf_repo:a.hf_repo, stage:a.stage, params_b:a.params_b, author:a.author, is_base_only:a.is_base_only};
}

function wierszModelu(modele, id, name, alias){
  if(!modele[id]) modele[id]={id, name:name||nazwaModelu(id), alias:alias||((MODEL_NAZWY[id]||{}).alias||[]), arena:null, cells:{}, spoza:false};
  return modele[id];
}

function buildInstruct(rows, arena){
  const modele={};
  const kolumnaDla=b=>INSTRUCT_COLUMNS.find(c=>c.benches.includes(b))||null;
  for(const r of rows){
    const kol=kolumnaDla(r.benchmark);
    if(!kol) continue;
    if(r.status!=='measured'||(r.score_display??r.score)==null) continue;
    const {base,wariant}=rozlozModel(r.model);
    const m=wierszModelu(modele, base);
    const cell=m.cells[kol.key]||(m.cells[kol.key]={wyniki:[]});
    cell.wyniki.push(Object.assign({}, r, {_wariant:wariant}));
  }
  const areny=(arena&&arena.models)||[];
  for(const a of areny){
    const nas=ARENA_DO_NAS[a.id];
    let m=null;
    if(nas){
      m=modele[nas]||null;
      if(!m) continue; // model jest u nas, ale nie w tej zakładce
      if(!m.arena) m.arena=metaAreny(a);
    } else {
      m=modele['arena:'+a.id]={id:'arena:'+a.id, name:a.name||a.id, alias:['arena'], arena:metaAreny(a), cells:{}, spoza:true};
    }
    for(const kol of INSTRUCT_COLUMNS){
      for(const k of kol.arena){
        if(a.metrics && a.metrics[k]!=null){
          const cell=m.cells[kol.key]||(m.cells[kol.key]={wyniki:[]});
          if(cell.arena==null) cell.arena={value:a.metrics[k], model:a, kolumna:kol.label};
        }
      }
    }
  }
  // nazwy wymagane przez zadanie zawsze mają wiersz (nawet gdy brak pomiaru)
  wierszModelu(modele,'lfm3-1.7b');
  wierszModelu(modele,'lfm3-1.7b-base');
  wierszModelu(modele,'wrobel-1.7b-sft');
  for(const m of Object.values(modele)){
    for(const kol of INSTRUCT_COLUMNS){
      const cell=m.cells[kol.key];
      if(!cell) continue;
      const posortowane=cell.wyniki.slice().sort(porownajRekordy);
      cell.primary=posortowane[0]||null;
      cell.others=posortowane.slice(1);
      cell.warianty=posortowane.filter(r=>r._wariant && r!==cell.primary);
    }
    m.liczba=INSTRUCT_COLUMNS.filter(k=>{const c=m.cells[k.key]; return c&&(c.primary||c.arena);}).length;
  }
  return Object.values(modele).sort((a,b)=>a.name.localeCompare(b.name,'pl'));
}

function renderKomorke(cell){
  if(!cell || (!cell.primary && !cell.arena && !cell.others.length)) return '<td class="ic">—</td>';
  let wart='', flagi='';
  const tipy=[];
  if(cell.primary){
    const r=cell.primary;
    wart=fmtWartosc(r.score_display??r.score)+(r._wariant?` <span class="war">(${escI(r._wariant)})</span>`:'');
    flagi=flagiRekordu(r);
    tipy.push(tipRekordu(r));
  } else if(cell.arena){
    wart=fmtWartosc(cell.arena.value);
    flagi=znak('arena','A','zgłoszone przez autora - arena autora Wróbla');
    tipy.push(tipAreny(cell.arena.model));
  }
  if(cell.arena && cell.primary){
    tipy.push(`<div class="muted">Arena autora Wróbla (bez pierwszeństwa, bo Bench ma pomiar): ${escI(fmtWartosc(cell.arena.value))}</div>`);
    tipy.push(tipAreny(cell.arena.model));
  }
  const warianty=cell.warianty||[];
  const detW=warianty.length?`<details class="more warianty"><summary>inne ustawienia</summary><ul>${warianty.map(r=>`<li>${escI(r._wariant)}: ${escI(fmtWartosc(r.score_display??r.score))} · n ${escI(r.n??'?')} · ${escI(r.date||'brak daty')}</li>`).join('')}</ul></details>`:'';
  const extra=cell.others||[];
  let det='';
  if(extra.length){
    det=`<details class="more"><summary>+${extra.length}</summary><ul>${extra.map(r=>`<li>${escI(fmtWartosc(r.score_display??r.score))}${r._wariant?` (${escI(r._wariant)})`:''} · n ${escI(r.n??'?')} · ${escI(r.date||'brak daty')} · ${escI(r.measured_by||'')}${r.source_url?` · <a href="${escI(r.source_url)}" target="_blank" rel="noopener">link</a>`:''}</li>`).join('')}</ul></details>`;
  }
  return `<td class="ic"><span class="val" tabindex="0">${wart}</span> ${flagi}${detW}${det}<div class="tip-src">${tipy.join('')}</div></td>`;
}

function renderWiersz(m){
  const cells=INSTRUCT_COLUMNS.map(k=>renderKomorke(m.cells[k.key])).join('');
  const znacznik=m.spoza?znak('arena','A','zgłoszone przez autora - arena autora Wróbla'):(m.arena?' <a class="arena-link" href="'+escI(ARENA_URL)+'" target="_blank" rel="noopener">źródło: arena autora</a>':'');
  return `<tr><td class="model"><div class="nm">${escI(m.name)}${znacznik}</div><div class="mid muted">${escI(m.id)}</div></td>${cells}</tr>`;
}

/* Karta modelu na telefon: nazwa i lista zmierzonych testów (zamiast szerokiej tabeli). */
function renderKarta(m){
  const pozycje=INSTRUCT_COLUMNS.map(k=>{
    const c=m.cells[k.key];
    if(!c) return '';
    let w='', zn='';
    if(c.primary){ w=fmtWartosc(c.primary.score_display??c.primary.score); zn=flagiRekordu(c.primary); }
    else if(c.arena){ w=fmtWartosc(c.arena.value); zn=znak('arena','A','zgłoszone przez autora - arena autora Wróbla'); }
    if(!w) return '';
    return `<li><span class="lk">${escI(k.label)}:</span> <b>${escI(w)}</b> ${zn}</li>`;
  }).join('');
  const znacznik=m.spoza?znak('arena','A','zgłoszone przez autora - arena autora Wróbla'):(m.arena?`<a class="arena-link" href="${escI(ARENA_URL)}" target="_blank" rel="noopener">źródło: arena autora</a>`:'');
  return `<div class="icard"><div class="nm">${escI(m.name)} ${znacznik}</div><div class="mid muted">${escI(m.id)}</div><ul>${pozycje}</ul></div>`;
}

function renderInstruct(models, opts){
  const o=opts||{};
  const sort=o.sort||{k:'ifeval',dir:-1};
  const fraza=bezAkcentow(o.search||'');
  const widoczne=models.filter(m=>!fraza||bezAkcentow([m.name,m.id,(m.alias||[]).join(' ')].join(' ')).includes(fraza));
  const wartosc=(m,k)=>{
    if(k==='model') return m.name;
    const c=m.cells[k];
    if(!c) return null;
    if(c.primary) return c.primary.score_display??c.primary.score;
    if(c.arena) return c.arena.value;
    return null;
  };
  const lista=widoczne.slice().sort((a,b)=>{
    const va=wartosc(a,sort.k), vb=wartosc(b,sort.k);
    if(va==null&&vb==null) return a.name.localeCompare(b.name,'pl');
    if(va==null) return 1;
    if(vb==null) return -1;
    if(typeof va==='string') return va.localeCompare(vb,'pl')*sort.dir;
    return (va<vb?-1:va>vb?1:0)*sort.dir;
  });
  const head='<th data-k="model">Model'+(sort.k==='model'?(sort.dir>0?' ▲':' ▼'):'')+'</th>'+
    INSTRUCT_COLUMNS.map(c=>`<th data-k="${c.key}">${escI(c.label)}${sort.k===c.key?(sort.dir>0?' ▲':' ▼'):''}</th>`).join('');
  let body;
  const bezPomiarow=lista.filter(m=>m.liczba===0).map(m=>m.name);
  const zPomiarami=lista.filter(m=>m.liczba>0);
  if(!zPomiarami.length){
    body=`<tr><td colspan="${1+INSTRUCT_COLUMNS.length}" class="muted">Brak modeli z pomiarami dla „${escI(o.search||'')}”.</td></tr>`;
  } else {
    body=zPomiarami.map(renderWiersz).join('');
  }
  return {head, body, cards:zPomiarami.map(renderKarta).join(''), count:zPomiarami.length, bez:bezPomiarow};
}

const INSTR={INSTRUCT_COLUMNS,MODEL_NAZWY,ARENA_DO_NAS,ARENA_URL,WARIANTY,bezAkcentow,rozlozModel,nazwaModelu,fmtWartosc,oczekujeNaPrScalenie,czyZlozony,porownajRekordy,buildInstruct,renderInstruct};
if(typeof window!=='undefined') window.INSTR=INSTR;
if(typeof module!=='undefined' && module.exports) module.exports=INSTR;
