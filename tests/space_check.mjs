// Kontrola strony hf/space w Node: ranking bazowy bez zmian i zakładka „Modele instruct”.
// Uruchamiane przez tests/test_space.py (pytest pomija, gdy brak Node).
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const require=createRequire(import.meta.url);
const SP=new URL('../hf/space/', import.meta.url);
const czytaj=nazwa=>readFileSync(new URL(nazwa,SP),'utf8');
const logic=require('../hf/space/logic.js');
const instr=require('../hf/space/instruct.js');
const rows=JSON.parse(czytaj('results.json'));
const benchRows=JSON.parse(czytaj('benchmarks.json'));
const bench=Object.fromEntries(benchRows.map(b=>[b.benchmark,b]));
const arena=JSON.parse(czytaj('arena.json'));
const baseline=JSON.parse(readFileSync(new URL('./data/ranking_baseline.json',import.meta.url),'utf8'));

// 1. Ranking bazowy: te same 16 średnich co przed zmianą.
const rank=logic.computeRanking(rows,bench);
assert.deepEqual(Object.keys(rank.avg).sort(),Object.keys(baseline).sort());
for(const m of Object.keys(baseline)) assert.ok(Math.abs(rank.avg[m]-baseline[m])<1e-9, 'średnia się zmieniła: '+m);

// 2. Zakładka „Modele instruct” zawiera oba modele.
const modele=instr.buildInstruct(rows,arena);
const html=instr.renderInstruct(modele,{sort:{k:'model',dir:1},search:''});
assert.ok(html.body.includes('LFM3-1.7B Instruct'),'brak LFM3-1.7B Instruct');
assert.ok(html.body.includes('Wróbel 1.7B SFT'),'brak Wróbla');

// 3. Szukanie działa na lfm, instruct, wrobel i wróbel.
for(const q of ['lfm','instruct','wrobel','wróbel']){
  const r=instr.renderInstruct(modele,{sort:{k:'model',dir:1},search:q});
  assert.ok(r.count>0,'szukanie nie znajduje: '+q);
}

// 3a. Domyślne sortowanie: IFEval malejąco; LFM3 Instruct i Wróbel w pierwszych dwóch wierszach.
assert.ok(/instrSort:\{k:'ifeval',dir:-1\}/.test(czytaj('index.html')),'index.html nie sortuje domyślnie IFEval malejąco');
const domyslne=instr.renderInstruct(modele,{});
assert.ok(domyslne.head.includes('IFEval ▼'),'nagłówek nie pokazuje sortowania IFEval malejąco');
const pierwszeWiersze=domyslne.body.split('<tr>').slice(1,3).join('');
assert.ok(pierwszeWiersze.includes('LFM3-1.7B Instruct'),'LFM3-1.7B Instruct nie jest na górze');
assert.ok(pierwszeWiersze.includes('Wróbel 1.7B SFT'),'Wróbel 1.7B SFT nie jest na górze');

// 4. Wróbel: liczby z PR #390 zespołu Bench i etykieta oczekiwania.
const wrobel=modele.find(m=>m.id==='wrobel-1.7b-sft');
assert.equal(wrobel.cells.ifeval.primary.score,66.54);
assert.equal(wrobel.cells.ifbench.primary.score,13.67);
assert.equal(wrobel.cells.ifstruct.primary.score,30.6);
assert.ok(instr.oczekujeNaPrScalenie(wrobel.cells.ifeval.primary));
assert.ok(html.body.includes('>O</span>'),'brak znaku O przy wyniku oczekującym');
assert.ok(html.body.includes('oczekuje na zatwierdzenie w zespole Bench'),'brak pełnego opisu znaku O');
assert.ok(czytaj('index.html').includes('oczekuje na zatwierdzenie w zespole Bench'),'brak legendy znaków nad tabelą');

// 5. Przy tym samym teście Bench ma pierwszeństwo przed areną.
const lfm=modele.find(m=>m.id==='lfm3-1.7b');
assert.equal(lfm.cells.ifeval.primary.measured_by,'bench-team');
assert.ok(lfm.cells.gpqa.primary && lfm.cells.gpqa.arena);

// 5a. Warianty (-nothink, -cardsampling, -vllm, -modal) to „inne ustawienia” przy modelu, nie osobny wiersz.
assert.ok(lfm.cells.lcb_v6.warianty.some(r=>r._wariant==='cardsampling'));
assert.ok(lfm.cells.scicode.warianty.some(r=>r._wariant==='nothink'));
assert.ok(!modele.some(m=>/-(nothink|cardsampling|vllm|vllm-no-provider|vllm-t0.3|modal)$/.test(m.id)));
assert.ok(html.body.includes('inne ustawienia'),'brak rozwijanych „innych ustawień”');
// 5c. Główna liczba przy wielu wynikach: reguła docs/GLOWNA_LICZBA.md, nigdy „najwyższa”.
assert.equal(lfm.cells.gpqa.primary.score,58.59,'GPQA LFM3: główna liczba to czysty przebieg 16384, nie kompozycja 64.65');
assert.ok(lfm.cells.gpqa.wyniki.some(r=>r.score===64.65&&instr.czyZlozony(r)),'kompozycja 32k nie jest oznaczona jako złożona');
const bielik=modele.find(m=>m.id==='bielik-11b-v3.1');
assert.equal(bielik.cells.ifeval.primary.score,55.27,'IFEval Bielik: wiersz główny z README to API');
assert.equal(bielik.cells.gpqa.primary.score,37.88,'GPQA Bielik: większy budżet tokenów');
assert.equal(bielik.cells.ifbench.primary._wariant,'vllm','IFBench Bielik: domyślne ustawienia vllm przed t0.3');
assert.equal(modele.find(m=>m.id==='slayer1b-1.08').cells.ifeval.primary.score,18.11,'IFEval Slayer: lokalny wiersz przed Modal');

// 5b. Wszystkie kolumny zadania są w nagłówku (poza usuniętą pustą Claw-Eval PL).
assert.ok(!instr.INSTRUCT_COLUMNS.some(c=>c.label==='Claw-Eval PL'),'pusta kolumna Claw-Eval PL nie została usunięta');
for(const col of instr.INSTRUCT_COLUMNS) assert.ok(html.head.includes(col.label),'brak kolumny '+col.label);
// 5d. Modele bazowe bez wyników: jedno zdanie pod tabelą z linkiem do Rankingu, nie wiersze tabeli.
assert.ok(!html.body.includes('LFM3-1.7B Base'),'LFM3-1.7B Base nie powinien być wierszem tabeli');
assert.ok(html.bez.includes('LFM3-1.7B Base')&&html.bez.includes('Wrobel-1.7B-Preview (CPT)'),'brak modeli bazowych w zdaniu pod tabelą: '+html.bez.join(', '));
const strona=czytaj('index.html');
assert.ok(/id="instr-bez"[^>]*>[\s\S]*?data-tab="ranking"/.test(strona),'zdanie pod tabelą bez linku do zakładki Ranking');

// 6. Modele z areny, których u nas brak, są z etykietą; arena nie udaje Bench.
const zAreny=modele.filter(m=>m.spoza);
assert.ok(zAreny.length>0);
assert.ok(html.body.includes('zgłoszone przez autora'));

// 6a. Nazwy dla ludzi, link do areny opisany, przyklejona pierwsza kolumna, karty na telefonie.
assert.equal(modele.find(m=>m.id==='slayer1b-1.08').name,'Slayer 1B 1.08');
assert.ok(html.body.includes('źródło: arena autora'),'link areny nie jest opisany „źródło: arena autora”');
assert.ok(strona.includes('position:sticky;left:0'),'pierwsza kolumna nie jest przyklejona przy przewijaniu w bok');
assert.ok(html.cards.includes('LFM3-1.7B Instruct')&&html.cards.includes('IFEval:'),'karty na telefon bez nazwy lub listy testów');
assert.ok(strona.includes('.instr-cards{display:grid'),'karty nie pokazują się na telefonie');
assert.ok(strona.includes("['Wyniki',state.rows.length]")&&strona.includes("['Zmierzone',measured]"),'liczniki: brak Wyniki/Zmierzone');
assert.ok(!strona.includes("'Measured'")&&!strona.includes("'Rekordy'"),'liczniki wciąż po angielsku');
assert.ok(strona.includes('.cards{grid-template-columns:repeat(2,1fr)}'),'liczniki nie są 2x2 na telefonie');
// 6b. Zdanie nad tabelą: różne ustawienia, porównanie nie jest w pełni równe.
assert.ok(strona.includes('w różnych ustawieniach')&&strona.includes('z włączonym myśleniem')&&strona.includes('Wróbel 1.7B SFT bez'),'brak zdania o różnych ustawieniach nad tabelą');

// 7. Cała strona uruchamia się bez błędu w stubie DOM i renderuje zakładkę.
const els={};
const el=()=>({innerHTML:'',textContent:'',value:'',style:{},dataset:{},classList:{add(){},remove(){},toggle(){}},appendChild(){},addEventListener(){},querySelectorAll:()=>[],setAttribute(){},getAttribute:()=>'light',getBoundingClientRect:()=>({left:0,top:0,bottom:0,right:0}),offsetWidth:0,offsetHeight:0});
const document={getElementById:id=>els[id]||(els[id]=el()),querySelectorAll:()=>[],createElement:()=>el(),body:{},documentElement:{getAttribute:()=>'light',setAttribute(){}},addEventListener(){}};
const dane={'results.json':rows,'benchmarks.json':benchRows,'arena.json':arena};
const fetch=async p=>({json:async()=>dane[p]});
const Chart=class{constructor(){}destroy(){}resize(){}};
const ctx={document,Chart,fetch,console,setTimeout,getComputedStyle:()=>({color:'#000'}),innerWidth:1280,innerHeight:800,addEventListener(){}};
ctx.window=ctx; ctx.globalThis=ctx;
vm.createContext(ctx);
vm.runInContext(czytaj('logic.js'),ctx);
vm.runInContext(czytaj('instruct.js'),ctx);
const htmlPage=czytaj('index.html');
const scripts=[...htmlPage.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
vm.runInContext(scripts[scripts.length-1]+'\n;globalThis.__state=state;',ctx);
await new Promise(r=>setTimeout(r,200));
assert.ok(!String(els['count'].textContent).startsWith('Błąd'),els['count'].textContent);
assert.ok(els['instr-body'].innerHTML.includes('LFM3-1.7B Instruct'));
assert.ok(els['instr-body'].innerHTML.includes('Wróbel 1.7B SFT'));
const avgStrony=ctx.__state.rankData.avg;
assert.deepEqual(Object.keys(avgStrony).sort(),Object.keys(baseline).sort());
console.log('OK: ranking 16 średnich bez zmian; zakładka instruct ma LFM3-1.7B Instruct i Wróbel 1.7B SFT; modeli',ctx.__state.instrModele.length);
