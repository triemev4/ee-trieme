/* Design System EE V4 · motor de gráficos, diagramas e navegação. Sem dependências.
   Uso: <figure data-viz="funil"><script type="application/json">{...}</script></figure>
   Formatos de dados: ver componentes.md. Textos entram por textContent, nunca como HTML. */
{
document.documentElement.classList.add('js');
const $$=(s,e=document)=>[...e.querySelectorAll(s)],$=(s,e=document)=>e.querySelector(s);
const NS='http://www.w3.org/2000/svg';
const poe=(e,a,f)=>{for(const k in a||{})if(a[k]!=null&&a[k]!==false)e.setAttribute(k,a[k]);for(const x of f.flat(9))if(x!=null&&x!==false)e.append(x);return e};
const S=(n,a,...f)=>poe(document.createElementNS(NS,n),a,f),H=(n,a,...f)=>poe(document.createElement(n),a,f);
const svg=(w,h,rot,...f)=>S('svg',{viewBox:`0 0 ${w} ${h}`,height:h,role:'img','aria-label':rot||'Gráfico'},...f);
const nf=(v,c=0)=>v.toLocaleString('pt-BR',{minimumFractionDigits:c,maximumFractionDigits:c});
const fmt=(v,d)=>(d.pre||'')+nf(v,d.casas||0)+(d.pos||'');
const T=(x,y,t,a={})=>S('text',{x,y,...a},t);
const linhas=(t,n)=>{const r=[''];for(const p of String(t).split(' ')){const u=r.length-1;if((r[u]+' '+p).trim().length>n&&r[u])r.push(p);else r[u]=(r[u]+' '+p).trim()}return r};
const ML=(x,y,t,n,a={},lh=17)=>S('text',{x,y,...a},linhas(t,n).map((l,i)=>S('tspan',{x,dy:i?lh:0},l)));
const clic=(e,f)=>{e.addEventListener('click',f);if(!(e instanceof HTMLButtonElement)){e.setAttribute('tabindex',0);e.setAttribute('role','button');e.addEventListener('keydown',v=>{if(v.key==='Enter'||v.key===' '){v.preventDefault();f()}})}return e};
const teto=m=>{const p=10**Math.floor(Math.log10(m));return [1,1.5,2,2.5,3,4,5,6,8,10].map(k=>k*p).find(k=>k>=m)};
const COR=['var(--s1)','var(--s2)','var(--s3)','var(--s4)'];
const leg=n=>H('div',{class:'leg'},n.map(([t,c])=>H('span',{style:'--k:'+c},t)));
const tabela=(cab,lin)=>H('details',{class:'mais'},H('summary',{},'Ver os números em tabela'),H('div',{class:'scroll'},H('table',{},H('thead',{},H('tr',{},cab.map(c=>H('th',{},c)))),H('tbody',{},lin.map(l=>H('tr',{},l.map(c=>H('td',{},String(c)))))))));
const V={};

/* barras horizontais: {itens:[[rotulo,valor,destaque?]],pre,pos,casas} */
V.barras=(el,d)=>{const m=Math.max(...d.itens.map(i=>i[1]));el.append(H('div',{class:'hb'},d.itens.map(([r,v,on])=>H('div',{class:on?'on':''},H('span',{},r),H('span',{class:'t'},H('i',{style:`width:${v/m*100}%`})),H('span',{class:'val'},fmt(v,d))))))};

/* colunas com meta: {itens:[[rotulo,valor,destaque?]],meta,metaRotulo,todos} */
V.colunas=(el,d,w)=>{const h=300,b=h-30,M=teto(Math.max(d.meta||0,...d.itens.map(i=>i[1]))*1.05),y=v=>b-(b-26)*v/M,p=(w-4)/d.itens.length,lg=Math.min(56,p-8);
 if(d.itens.some(([rotulo,v])=>Math.max(rotulo.length,fmt(v,d).length)*8+8>p)){
   V.barras(el,d);
   if(d.meta)el.append(H('p',{},(d.metaRotulo||'Meta')+': '+fmt(d.meta,d)));
   return;
 }
 el.append(svg(w,h,d.rotulo,S('line',{x1:0,x2:w,y1:b,y2:b,class:'gr'}),d.itens.map(([r,v,on],i)=>{const x=i*p+(p-lg)/2;return S('g',{'data-tip':`${r}: ${fmt(v,d)}`},S('rect',{x:i*p,y:0,width:p,height:b,fill:'transparent'}),S('path',{class:'cresce',style:`animation-delay:${i*50}ms`,d:`M${x} ${b}V${y(v)+4}q0-4 4-4h${lg-8}q4 0 4 4V${b}z`,fill:on?'var(--red)':'var(--rosa)'}),(on||d.todos)&&T(x+lg/2,y(v)-8,fmt(v,d),{class:on?'tv':'tt','text-anchor':'middle'}),T(x+lg/2,h-8,r,{'text-anchor':'middle'}))}),
 d.meta&&[S('line',{x1:0,x2:w,y1:y(d.meta),y2:y(d.meta),stroke:'var(--green)','stroke-width':2,'stroke-dasharray':'6 5'}),T(0,y(d.meta)-8,(d.metaRotulo||'Meta')+' '+fmt(d.meta,d),{style:'fill:var(--green);font-weight:600'})]),tabela(['Período','Valor'],d.itens.map(i=>[i[0],fmt(i[1],d)])))};

/* linha, histórico e projeção: {x:[],series:[{nome,v:[]}],corte:indice,horizontes:[[nome,de,ate]],meta} */
V.linha=(el,d,w)=>{const h=w<600?310:350,R=w<600?14:80,t=34,b=h-30,n=d.x.length,mx=Math.max(d.meta||0,...d.series.flatMap(s=>s.v.filter(v=>v!=null)))*1.02,ps=teto(mx/5),M=Math.ceil(mx/ps)*ps;
 const eixo=v=>v.toLocaleString('pt-BR',{maximumFractionDigits:d.casas||0,notation:M>=1e6?'compact':'standard'});
 const marcas=Array.from({length:Math.round(M/ps)+1},(_,i)=>i*ps);
 const E=Math.max(45,...marcas.map(v=>14+eixo(v).length*9)),X=i=>E+(w-E-R)*i/(n-1),Y=v=>b-(b-t)*v/M;
 const g=svg(w,h,d.rotulo),pt=v=>v.map((k,i)=>k==null?null:[X(i),Y(k)]),cam=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+' '+q[1].toFixed(1)).join('');
 (d.horizontes||[]).forEach(([nm,a,z],i)=>g.append(S('rect',{x:X(a),y:t-24,width:X(z)-X(a),height:b-t+24,fill:['#FDECEC','#FBDCDD','#F7CBCD'][i],opacity:.65}),T((X(a)+X(z))/2,t-8,nm,{'text-anchor':'middle',style:'fill:#B8060F;font-weight:600'})));
 for(const v of marcas){g.append(S('line',{x1:E,x2:w-R,y1:Y(v),y2:Y(v),class:'gr'}),T(E-10,Y(v)+4,eixo(v),{'text-anchor':'end'}))}
 const salto=Math.ceil(n/(w<600?6:13));d.x.forEach((r,i)=>i%salto===0&&g.append(T(X(i),h-8,r,{'text-anchor':i===n-1?'end':i===0?'start':'middle'})));
 d.series.forEach((s,k)=>{const p=pt(s.v).filter(Boolean),c=d.corte??n,A=p.slice(0,c+1),B=p.slice(c),f=p.at(-1);
  if(d.series.length===1)g.append(S('path',{d:cam(A)+`L${A.at(-1)[0]} ${b}L${A[0][0]} ${b}z`,fill:'rgba(229,9,20,.08)'}));
  g.append(S('path',{d:cam(A),fill:'none',stroke:COR[k],'stroke-width':2.5,'stroke-linejoin':'round'}));if(B.length>1)g.append(S('path',{d:cam(B),fill:'none',stroke:COR[k],'stroke-width':2.5,'stroke-dasharray':'3 6','stroke-linecap':'round'}));
  g.append(S('circle',{cx:f[0],cy:f[1],r:5,fill:COR[k],stroke:'#fff','stroke-width':2}));if(R>20)g.append(T(f[0]+11,f[1]+5,fmt(s.v.filter(v=>v!=null).at(-1),d),{class:'tt'}))});
 const cr=S('line',{y1:t,y2:b,stroke:'var(--ink)',opacity:0}),cap=S('rect',{x:E,y:t-24,width:w-E-R,height:b-t+24,fill:'transparent','data-cap':1});
 cap.addEventListener('pointermove',e=>{const q=g.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.round(((e.clientX-q.left)*w/q.width-E)/(w-E-R)*(n-1))));cr.setAttribute('x1',X(i));cr.setAttribute('x2',X(i));cr.setAttribute('opacity',.35);dica(d.x[i]+(d.corte!=null&&i>d.corte?' (projeção)':'')+'\n'+d.series.map(s=>(d.series.length>1?s.nome+': ':'')+(s.v[i]==null?'sem dado':fmt(s.v[i],d))).join('\n'),e)});
 cap.addEventListener('pointerleave',()=>{cr.setAttribute('opacity',0);some()});g.append(cr,cap);
 const unidade=((d.pre||'')+' '+(d.pos||'')).trim();
 el.append(leg(d.series.map((s,k)=>[s.nome+(unidade?' ('+unidade+')':''),COR[k]])));
 if(d.corte!=null&&d.corte<n-1)el.append(H('p',{},'Linha pontilhada: projeção a partir de '+d.x[d.corte+1]+'.'));
 el.append(g,tabela(['Período',...d.series.map(s=>s.nome)],d.x.map((r,i)=>[r+(d.corte!=null&&i>d.corte?' (projeção)':''),...d.series.map(s=>s.v[i]==null?'':fmt(s.v[i],d))])))};

/* cascata hoje até a meta: {itens:[[rotulo,valor,'total'|nada]]} */
V.cascata=(el,d,w)=>{if(w<620){let a=0;const M=Math.max(...d.itens.filter(i=>i[2]).map(i=>i[1]));el.append(H('div',{class:'hb'},d.itens.map(([r,v,t])=>{const de=t?0:a;a=t?v:a+v;return H('div',{class:t?'on':''},H('span',{},r),H('span',{class:'t'},H('i',{style:`margin-left:${de/M*100}%;width:${v/M*100}%;${t?'':'background:var(--green)'}`})),H('span',{class:'val'},(t?'':'+')+fmt(v,d)))})));return}
 const h=350,b=h-52,M=teto(Math.max(...d.itens.map(i=>i[1]))),y=v=>b-(b-26)*v/M,p=w/d.itens.length,lg=Math.min(110,p-18);let a=0;const g=svg(w,h,d.rotulo,S('line',{x1:0,x2:w,y1:b,y2:b,class:'gr'}));
 d.itens.forEach(([r,v,t],i)=>{const de=t?0:a,x=i*p+(p-lg)/2;a=t?v:a+v;g.append(S('g',{'data-tip':`${r}: ${t?'':'+'}${fmt(v,d)}`+(t?'':`\nAcumulado: ${fmt(a,d)}`)},S('rect',{class:'cresce',style:`animation-delay:${i*130}ms`,x,y:y(a),width:lg,height:y(de)-y(a),rx:5,fill:t?(i?'var(--red)':'var(--red-deep)'):'var(--green)'}),T(x+lg/2,y(a)-9,(t?'':'+')+fmt(v,d),{'text-anchor':'middle',class:'tt',style:'font-size:17px'}),ML(x+lg/2,b+21,r,Math.max(12,p/7.4),{'text-anchor':'middle'}),i<d.itens.length-1&&S('line',{x1:x+lg,x2:x+p,y1:y(a),y2:y(a),stroke:'#B9B0B0','stroke-dasharray':'3 4'})))});el.append(g)};

/* rosca: {itens:[[rotulo,valor]],centro:[grande,pequeno]}, até 4 fatias */
V.rosca=(el,d,w)=>{const tot=d.itens.reduce((s,i)=>s+i[1],0),R=100,C=2*Math.PI*R;let a=0;const g=svg(280,280,d.rotulo,d.itens.map(([r,v],i)=>{const f=v/tot,c=S('circle',{cx:140,cy:140,r:R,fill:'none',stroke:COR[i],'stroke-width':40,'stroke-dasharray':`${Math.max(0,f*C-3)} ${C}`,'stroke-dashoffset':-a*C,transform:'rotate(-90 140 140)','data-tip':`${r}: ${fmt(v,d)} (${nf(f*100)}%)`});a+=f;return c}),T(140,143,d.centro[0],{'text-anchor':'middle',class:'tt',style:'font-size:30px;font-weight:400;letter-spacing:-.03em'}),T(140,166,d.centro[1],{'text-anchor':'middle'}));
 g.style.cssText=`max-width:${Math.min(w,290)}px;height:auto;margin:0 auto`;el.append(H('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:24px;align-items:center'},g,H('div',{},d.itens.map(([r,v],i)=>H('div',{style:'display:grid;grid-template-columns:12px minmax(0,1fr) auto;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);font-size:15px'},H('span',{style:`width:12px;height:12px;border-radius:4px;background:${COR[i]}`}),r,H('b',{style:'font-weight:500;white-space:nowrap'},`${fmt(v,d)} · ${nf(v/tot*100)}%`))))))};

/* TAM SAM SOM: {niveis:[{sigla,nome,valor,empresas,conta} x3],meta:{rotulo,texto}} */
V.mercado=(el,d,w)=>{const z=w<700?1.3:1,W=560,H0=540,rs=[258,168,84],cy=i=>H0-12-rs[i],cor=['#FBE3E3','#EFA4A7','#E50914'];const ops=H('div',{class:'ops'}),circ=[],bts=[];const sel=k=>{bts.forEach((b,i)=>b.setAttribute('aria-pressed',i===k));circ.forEach((c,i)=>{c.setAttribute('stroke',i===k?'#7A0A02':'#fff');c.setAttribute('stroke-width',i===k?5:2)})};
 const g=S('svg',{viewBox:`0 0 ${W} ${H0}`,role:'img','aria-label':'Tamanho do mercado em três níveis'});
 d.niveis.forEach((n,i)=>{const c=S('circle',{cx:W/2,cy:cy(i),r:rs[i],fill:cor[i]});c.addEventListener('click',()=>sel(i));c.addEventListener('pointerenter',()=>sel(i));circ.push(c);const ty=i===2?cy(2)-4:cy(i)-rs[i]+48;g.append(c,S('g',{'pointer-events':'none'},T(W/2,ty,n.sigla,{'text-anchor':'middle',style:`font-size:${17*z}px;font-weight:600;fill:${i===2?'#fff':'#7A0A02'}`}),String(n.valor).length<=(i===2?12:20)&&T(W/2,ty+(i===2?30:31),n.valor,{'text-anchor':'middle',style:`font-size:${i===2?25:29}px;letter-spacing:-.03em;fill:${i===2?'#fff':'#280000'}`})));
  const b=H('button',{type:'button'},H('b',{},n.nome),H('strong',{class:String(n.valor).length>16?'longo':null},n.valor),H('small',{},n.empresas),H('p',{},n.conta));b.addEventListener('click',()=>sel(i));bts.push(b);ops.append(b)});
 if(d.meta)ops.append(H('div',{class:'pausa',style:'margin-top:6px;font-size:16px'},H('b',{},d.meta.rotulo),H('span',{},d.meta.texto)));
 g.style.maxHeight='560px';el.append(H('div',{class:'merc'},g,ops));sel(2)};

/* funil: {etapas:[{nome,v,texto}],vaza:indice}, até 5 etapas */
V.funil=(el,d,w)=>{const E=d.etapas,cel=w<700,W=cel?390:640,hh=82,LG=cel?176:370,XT=cel?196:400,g=S('svg',{viewBox:`0 0 ${W} ${E.length*hh}`,role:'group','aria-label':'Funil de vendas'}),det=H('div',{class:'c cv det'}),M=E[0].v,lw=v=>Math.max(cel?64:104,LG*Math.sqrt(v/M)),gs=[];
 const sel=i=>{gs.forEach((q,k)=>q.style.opacity=k===i?1:.55);const p=i?E[i].v/E[i-1].v:null;det.replaceChildren(H('div',{class:'q'},E[i].nome),H('strong',{},nf(E[i].v)),H('p',{},p==null?'Entrada do funil':`${nf(p*100)}% de quem chegou à etapa anterior. ${nf(E[i-1].v-E[i].v)} ficaram pelo caminho.`),H('p',{style:'margin-top:12px'},E[i].texto))};
 E.forEach((e,i)=>{const a=lw(e.v),z=i<E.length-1?lw(E[i+1].v):a*.86,y=i*hh,cx=cel?90:190,v=i===d.vaza,q=S('g',{class:'et'},S('rect',{x:0,y,width:W,height:hh,fill:'transparent'}),S('path',{d:`M${cx-a/2} ${y+3}H${cx+a/2}L${cx+z/2} ${y+hh-3}H${cx-z/2}z`,fill:v?'var(--red)':['#560303','#7A0A02','#9A1A14','#A8342D','#B4443D'][i]}),T(cx,y+hh/2+8,nf(e.v),{'text-anchor':'middle',class:'tb',style:`font-size:${cel?20:24}px`}),T(XT,y+hh/2+(i?-2:6),e.nome,{class:'tt',style:`font-size:${cel?14.5:17}px`}),i>0&&T(XT,y+hh/2+20,`${nf(e.v/E[i-1].v*100)}% passam`+(v?' · maior perda':''),{class:v?'tv':'',style:`font-size:${cel?13.5:15}px`}));clic(q,()=>sel(i));q.addEventListener('pointerenter',()=>sel(i));gs.push(q);g.append(q)});
 el.append(H('div',{class:'fun'},g,det));sel(d.vaza??0)};

/* mapa de posição: {x:[min,max],y:[min,max],pontos:[[nome,x,y,cliente?,texto?]],vazio:[x0,y0,x1,y1,texto]}, escala 0 a 100 */
V.mapa=(el,d,w)=>{const h=Math.min(480,Math.max(360,w*.6)),m=34,X=v=>m+(w-2*m)*v/100,Y=v=>h-m-(h-2*m)*v/100;el.append(svg(w,h,d.rotulo,S('rect',{x:m,y:m,width:w-2*m,height:h-2*m,rx:18,fill:'#fff',stroke:'var(--line)'}),d.vazio&&[S('rect',{x:X(d.vazio[0]),y:Y(d.vazio[3]),width:X(d.vazio[2])-X(d.vazio[0]),height:Y(d.vazio[1])-Y(d.vazio[3]),rx:16,fill:'#FDECEC',stroke:'var(--red)','stroke-dasharray':'5 6'}),T(X(d.vazio[0])+14,Y(d.vazio[3])+24,d.vazio[4],{class:'tv'})],S('path',{d:`M${w/2} ${m}V${h-m}M${m} ${h/2}H${w-m}`,class:'gr'}),T(w/2,m-12,d.y[1],{'text-anchor':'middle',class:'tt'}),T(w/2,h-10,d.y[0],{'text-anchor':'middle',class:'tt'}),T(m+10,h/2-9,d.x[0],{class:'tt'}),T(w-m-10,h/2-9,d.x[1],{'text-anchor':'end',class:'tt'}),d.pontos.map(([n,x,y,c,t])=>S('g',{'data-tip':n+(t?'\n'+t:'')},c&&S('circle',{cx:X(x),cy:Y(y),r:19,fill:'rgba(229,9,20,.15)'}),S('circle',{cx:X(x),cy:Y(y),r:c?11:8,fill:c?'var(--cliente)':'#8A8A90',stroke:'#fff','stroke-width':2}),T(X(x),Y(y)+(c?36:26),n,{'text-anchor':'middle',class:c?'tv':'tt'})))))};

/* calor: {colunas:[],linhas:[[rotulo,[valores 0 a 100]]]} */
V.calor=(el,d)=>{const r=['#FBEDED','#F6CFD0','#EFA4A7','#E4666C','#D01822','#8E0B05'];el.append(H('div',{class:'scroll'},H('div',{class:'calor'},H('span'),d.colunas.map(c=>H('span',{class:'m'},c)),d.linhas.map(([n,v])=>[H('span',{},n),v.map((k,i)=>{const p=Math.min(5,Math.floor(k/17));return H('span',{class:'q',style:`background:${r[p]};color:${p>3?'#fff':'#4A0303'}`,'data-tip':`${n}, ${d.colunas[i]}: ${k} de 100`},String(k))})]))))};

/* anéis de nota: {itens:[[rotulo,nota 0 a 100,texto]]} */
V.aneis=(el,d)=>el.append(H('div',{class:'grid',style:'grid-template-columns:repeat(auto-fit,minmax(150px,1fr))'},d.itens.map(([r,v,t])=>{const C=2*Math.PI*46,c=v<40?'var(--red)':v<70?'var(--s3)':'var(--green)';return H('div',{style:'text-align:center'},S('svg',{viewBox:'0 0 120 120',style:'width:124px',role:'img','aria-label':`${r}: ${v} de 100`},S('circle',{cx:60,cy:60,r:46,fill:'none',stroke:'#EEE9E9','stroke-width':10}),S('circle',{cx:60,cy:60,r:46,fill:'none',stroke:c,'stroke-width':10,'stroke-linecap':'round','stroke-dasharray':`${C*v/100} ${C}`,transform:'rotate(-90 60 60)'}),T(60,71,String(v),{'text-anchor':'middle',class:'tt',style:'font-size:32px;font-weight:400;letter-spacing:-.03em'})),H('h3',{style:'font-size:17px;font-weight:500;margin-top:8px'},r),H('p',{style:'font-size:14px;line-height:1.45;color:var(--muted);margin-top:4px'},t))})));

/* impacto por esforço: {pontos:[[codigo,nome,esforco,impacto,primeiro?]]}, escala 0 a 100 */
V.matriz=(el,d,w)=>{const h=410,m=32,PY=v=>v>=50?Y(50)-14-(Y(50)-72)*(v-50)/50:Y(v),X=v=>m+(w-m-8)*v/100,Y=v=>h-m-(h-m-8)*v/100;el.append(svg(w,h,'Impacto por esforço',S('rect',{x:m,y:8,width:X(50)-m,height:Y(50)-8,rx:16,fill:'#FDECEC'}),S('rect',{x:m,y:8,width:w-m-8,height:h-m-8,rx:16,fill:'none',stroke:'var(--line)'}),S('path',{d:`M${X(50)} 8V${h-m}M${m} ${Y(50)}H${w-8}`,class:'gr'}),T(m+14,32,'Fazer primeiro',{class:'tv'}),T(w-22,32,'Planejar',{'text-anchor':'end'}),T(m+14,h-m-14,'Encaixar'),T(w-22,h-m-14,'Deixar para depois',{'text-anchor':'end'}),T(X(50),h-8,'Esforço →',{'text-anchor':'middle',class:'tt'}),S('text',{transform:`translate(17 ${h/2}) rotate(-90)`,'text-anchor':'middle',class:'tt'},'Impacto →'),d.pontos.map(([n,t,x,y,p])=>S('g',{'data-tip':t},S('circle',{cx:X(x),cy:PY(y),r:17,fill:p?'var(--red)':'#63636A',stroke:'#fff','stroke-width':2}),T(X(x),PY(y)+5,n,{'text-anchor':'middle',class:'tb'}),w>560&&T(X(x),PY(y)+35,t,{'text-anchor':'middle',class:'tt'})))));if(w<=560)el.append(H('ul',{class:'l',style:'margin-top:14px;font-size:15px'},d.pontos.map(p=>H('li',{},`${p[0]}. ${p[1]}`))))};

/* régua de CRM: {canais:[],passos:[{dia,canal:indice,titulo,msg:[],quem,meta}]} */
V.regua=(el,d)=>{const fone=H('div',{class:'fone'}),P=d.passos,n=P.length,caixa=H('div',{class:'reg-t'}),gs=[];let at=0;
 const sel=i=>{at=i;gs.forEach((g,k)=>{$('.bola',g).setAttribute('fill',k===i?'var(--red)':k<i?'var(--red-deep)':'#fff');$('.dia',g).style.fill=k<=i?'#fff':'#7A0A02';$('.halo',g).setAttribute('opacity',k===i?1:0)});const p=P[i];fone.replaceChildren(H('div',{},H('header',{},`${d.canais[p.canal]} · ${p.titulo}`,H('small',{},p.quem)),H('div',{class:'corpo'},p.msg.map((m,k)=>H('div',{class:'bal',style:`animation-delay:${k*.15}s;animation-fill-mode:both`},m))),H('footer',{},H('b',{},'Avança quando: '),p.meta)))};
 const des=()=>{const w=caixa.clientWidth;if(!w)return;const cel=w<640;gs.length=0;let g;
  if(cel){const ph=84;g=svg(w,n*ph,'Régua de CRM',S('path',{d:`M30 30V${n*ph-50}`,stroke:'var(--rosa)','stroke-width':3}));P.forEach((p,i)=>{const y=30+i*ph,q=S('g',{class:'reg-p'},S('rect',{x:0,y:y-30,width:w,height:ph,fill:'transparent'}),S('circle',{class:'halo',cx:30,cy:y,r:29,fill:'rgba(229,9,20,.16)'}),S('circle',{class:'bola',cx:30,cy:y,r:22,stroke:'var(--red-deep)','stroke-width':2}),T(30,y+5,'D'+p.dia,{'text-anchor':'middle',class:'dia',style:'font-weight:600'}),T(70,y-2,p.titulo,{class:'tt',style:'font-size:16px'}),T(70,y+18,d.canais[p.canal],{style:'font-size:14px'}));gs.push(clic(q,()=>sel(i)));g.append(q)})}
  else{const E=112,lh=92,X=i=>E+50+(w-E-104)*i/(n-1),Y=c=>54+c*lh,h=d.canais.length*lh+18;g=svg(w,h,'Régua de CRM',d.canais.map((c,i)=>[S('rect',{x:0,y:Y(i)-42,width:w,height:lh-8,rx:16,fill:i%2?'#FBF8F8':'#F5F0F0'}),T(16,Y(i)+5,c,{class:'tt',style:'font-size:14.5px'})]));
   let c='';P.forEach((p,i)=>{const x=X(i),y=Y(p.canal)-6;if(!i)c=`M${x} ${y}`;else{const a=X(i-1),b=Y(P[i-1].canal)-6,m=(a+x)/2;c+=`C${m} ${b} ${m} ${y} ${x} ${y}`}});g.append(S('path',{d:c,fill:'none',stroke:'var(--rosa)','stroke-width':3}),S('path',{d:c,class:'pulso'}));
   P.forEach((p,i)=>{const x=X(i),y=Y(p.canal),q=S('g',{class:'reg-p'},S('circle',{class:'halo',cx:x,cy:y-6,r:30,fill:'rgba(229,9,20,.16)'}),S('circle',{class:'bola',cx:x,cy:y-6,r:23,stroke:'var(--red-deep)','stroke-width':2}),T(x,y-1,'D'+p.dia,{'text-anchor':'middle',class:'dia',style:'font-weight:600;font-size:14px'}),T(x,y+33,p.titulo,{'text-anchor':'middle',class:'tt halo-t'}));gs.push(clic(q,()=>sel(i)));g.append(q)})}
  g.setAttribute('role','group');caixa.replaceChildren(g);sel(at)};
 el.append(H('div',{class:'regua'},caixa,fone));new ResizeObserver(des).observe(caixa);des()};

/* caminho com cantos arredondados para o BPMN */
const orto=(a,b,al)=>{const r=10;if(Math.abs(a.cy-b.cy)<2&&b.x>a.x)return{d:`M${a.x+a.w} ${a.cy}H${b.x-7}`,l:[(a.x+a.w+b.x)/2,a.cy]};
 if(b.x<=a.x+a.w){const y=Math.max(a.y+a.h,b.y+b.h)+18;return{d:`M${a.cx} ${a.y+a.h}V${y-r}q0 ${r} ${-r} ${r}H${b.cx+r}q${-r} 0 ${-r} ${-r}V${b.y+b.h+7}`,l:[(a.cx+b.cx)/2,y]}}
 const s=b.cy>a.cy?1:-1;if(al==='v')return{d:`M${a.cx} ${s>0?a.y+a.h:a.y}V${b.cy-s*r}q0 ${s*r} ${r} ${s*r}H${b.x-7}`,l:[a.cx,(s>0?a.y+a.h:a.y)+s*22]};
 const m=b.x-22;return{d:`M${a.x+a.w} ${a.cy}H${m-r}q${r} 0 ${r} ${s*r}V${b.cy-s*r}q0 ${s*r} ${r} ${s*r}H${b.x-7}`,l:[(a.x+a.w+m)/2,a.cy]}};
/* bpmn: {titulo,versoes:[{nome,raias:[],nos:[{id,raia,col,tipo:ini|task|gw|fim,t,dor?,novo?,dica?}],ligas:[[de,para,rotulo?,'v'?]],resumo:[[b,texto]]}]} */
let uid=0;
V.bpmn=(el,d)=>{const id='st'+(++uid),cena=H('div'),res=H('div',{class:'resumo'}),seg=H('div',{class:'seg',role:'group','aria-label':'Versão do processo'},d.versoes.map((v,i)=>{const b=H('button',{type:'button'},v.nome);b.addEventListener('click',()=>pinta(i));return b}));
 const pinta=k=>{const v=d.versoes[k],lh=124,E=62,nc=Math.max(...v.nos.map(n=>n.col))+1,cw=Math.max(138,Math.min(158,(el.clientWidth-76)/nc)),W=E+nc*cw+10,HH=v.raias.length*lh,P={};[...seg.children].forEach((b,i)=>b.setAttribute('aria-pressed',i===k));
  cena.style.cssText=`width:${W}px;height:${HH}px`;const nos=v.nos.map(n=>{const[w,h]={task:[124,68],gw:[92,92],ini:[66,66],fim:[70,70]}[n.tipo],x=E+n.col*cw+(cw-w)/2,y=n.raia*lh+(lh-h)/2;P[n.id]={x,y,w,h,cx:x+w/2,cy:y+h/2};return H('div',{class:`b ${n.tipo}${n.dor?' dor':''}${n.novo?' novo':''}`,style:`left:${x}px;top:${y}px;width:${w}px;height:${h}px`,'data-tip':n.dica,tabindex:n.dica?0:null},H('span',{},n.t),(n.dor||n.novo)&&H('b',{class:'pino'},n.dor||n.novo))});
  const g=S('svg',{viewBox:`0 0 ${W} ${HH}`,'aria-hidden':'true'},S('defs',{},S('marker',{id,viewBox:'0 0 10 10',refX:3,refY:5,markerWidth:7,markerHeight:7,orient:'auto-start-reverse'},S('path',{d:'M0 0L10 5L0 10z',fill:'#8E7C7C'})))),rots=[];
  v.ligas.forEach(([a,b,r,m])=>{const c=orto(P[a],P[b],m);g.append(S('path',{class:'sq',d:c.d,'marker-end':`url(#${id})`}));if(r)rots.push(H('span',{class:'rot',style:`left:${c.l[0]}px;top:${c.l[1]}px`},r))});
  cena.replaceChildren(...v.raias.map((r,i)=>H('div',{class:'raia',style:`top:${i*lh}px;height:${lh}px`},H('b',{},H('span',{},r)))),g,...nos,...rots);res.replaceChildren(...v.resumo.map(([b,t])=>H('span',{},H('b',{},b),' '+t)))};
 el.append(H('div',{class:'quadro'},H('header',{},H('h3',{},d.titulo),seg),H('div',{class:'palco-d',tabindex:0,'aria-label':'Diagrama do processo, role para o lado'},cena),res));pinta(0)};

/* fluxo (drawflow): {titulo,colunas:[],filtros:[[nome,[ids]]],nos:[{id,col,y,sel,t,s,tipo?:esc|bom}],ligas:[[de,para]],altura,passo,rodape} */
V.fluxo=(el,d)=>{const cw=d.passo||240,nw=184,E=26,topo=54,W=E*2+(d.colunas.length-1)*cw+nw,alt=d.altura||500,cena=H('div',{style:`width:${W}px;height:${alt}px`}),g=S('svg',{viewBox:`0 0 ${W} ${alt}`,'aria-hidden':'true'}),N={},L=[];
 cena.append(g);d.colunas.forEach((c,i)=>cena.append(H('span',{style:`position:absolute;top:16px;left:${E+i*cw}px;width:${nw}px;font-size:14px;font-weight:600;color:#7A0A02`},`${i+1}. ${c}`)));
 const todos=(id,dir,s=new Set)=>{d.ligas.forEach(([a,b])=>{const[x,y]=dir>0?[a,b]:[b,a];if(x===id&&!s.has(y)){s.add(y);todos(y,dir,s)}});return s};
 const acende=ids=>{cena.classList.toggle('apaga',!!ids);for(const k in N)N[k].classList.toggle('lig',!!ids&&ids.has(k));L.forEach(([p,a,b])=>p.classList.toggle('lig',!!ids&&ids.has(a)&&ids.has(b)))};
 let fixo=null;d.nos.forEach(n=>{const b=H('button',{type:'button',class:'no '+(n.tipo||''),style:`left:${E+n.col*cw}px;top:${topo+n.y}px`},n.sel&&H('em',{},n.sel),n.t,n.s&&H('small',{},n.s));const cam=()=>new Set([n.id,...todos(n.id,1),...todos(n.id,-1)]);b.addEventListener('pointerenter',()=>acende(cam()));b.addEventListener('pointerleave',()=>acende(fixo));b.addEventListener('click',()=>{marca(-1);fixo=cam();acende(fixo)});N[n.id]=b;cena.append(b)});
 const seg=H('div',{class:'seg',role:'group','aria-label':'Destacar campanha'},[['Tudo',null],...(d.filtros||[])].map(([t,ids],i)=>{const b=H('button',{type:'button'},t);b.addEventListener('click',()=>{marca(i);fixo=ids?new Set(ids):null;acende(fixo)});return b})),marca=i=>[...seg.children].forEach((b,k)=>b.setAttribute('aria-pressed',k===i));marca(0);
 const liga=()=>{if(!cena.offsetParent)return;g.replaceChildren();L.length=0;d.ligas.forEach(([a,b])=>{const p=N[a],q=N[b],x=p.offsetLeft+p.offsetWidth,y=p.offsetTop+p.offsetHeight/2,X=q.offsetLeft,Y=q.offsetTop+q.offsetHeight/2,m=Math.max(26,(X-x)/2),c=p.offsetLeft===X?`M${X+nw/2} ${p.offsetTop+p.offsetHeight}V${q.offsetTop}`:`M${x} ${y}C${x+m} ${y} ${X-m} ${Y} ${X} ${Y}`,e=S('path',{class:'el',d:c});L.push([e,a,b]);g.append(e,S('path',{class:'pulso',d:c,style:`animation-delay:${-((x/cw)%1)*2}s`}))});acende(fixo)};
 el.append(H('div',{class:'quadro'},H('header',{},H('h3',{},d.titulo),seg),H('div',{class:'palco-d',tabindex:0,'aria-label':'Fluxo de campanhas, role para o lado'},cena),H('div',{class:'resumo'},d.rodape||'Passe o mouse ou clique em um bloco para ver o caminho completo.')));new ResizeObserver(liga).observe(cena);(document.fonts?.ready||Promise.resolve()).then(liga)};

/* cronograma: {meses:[12 rotulos],horizontes:[[nome,de,ate,cor]],linhas:[[nome,[[de,ate,texto]]]]}, meses de 1 a 12 */
V.cronograma=(el,d)=>{const cr=m=>(d.horizontes.find(h=>m>=h[1]&&m<=h[2])||[])[3];el.append(H('div',{class:'scroll'},H('div',{class:'gantt'},H('span'),d.horizontes.map(([n,a,b,c])=>H('div',{class:'hz',style:`--c:${c};grid-column:${a+1}/${b+2}`},n)),H('span',{class:'h',style:'grid-column:1'}),d.meses.map(m=>H('span',{class:'h'},m)),d.linhas.map(([n,bs],i)=>[H('div',{class:'ln'},n),H('div',{class:'tr'},bs.map(([a,b,t],k)=>H('i',{style:`--c:${cr(a)};grid-column:${a}/${b+1};animation-delay:${(i+k)*90}ms`},t)))]))))};

/* simulador de verba: {verba,cpl,resp,fecha,ticket} */
V.simulador=(el,d)=>{const c={},o={},campo=(k,r,min,max,st,f)=>{const b=H('b'),i=H('input',{type:'range',min,max,step:st,id:'sim-'+k});i.value=d[k];c[k]=i;const p=()=>{b.textContent=f(+i.value);calc()};i.addEventListener('input',p);return[H('label',{},b,r,i),p]},out=(k,r)=>(o[k]=H('b'),H('div',{},H('span',{},r),o[k]));
 const calc=()=>{if(!o.rec)return;const v=k=>+c[k].value,l=v('verba')/v('cpl'),a=l*v('resp')/100,p=a*v('fecha')/100;o.lead.textContent=nf(l);o.at.textContent=nf(a);o.ped.textContent=nf(p);o.rec.textContent='R$ '+nf(Math.round(p)*d.ticket)};
 const C=[campo('verba','Verba de mídia por mês',2000,20000,500,v=>'R$ '+nf(v)),campo('cpl','Custo por contato',10,40,1,v=>'R$ '+v),campo('resp','Contatos respondidos no mesmo dia',20,100,5,v=>v+'%'),campo('fecha','Respondidos que fazem o primeiro pedido',4,20,1,v=>v+'%')];
 el.append(H('div',{class:'sim'},H('div',{},C.map(x=>x[0])),H('div',{class:'c cv res'},out('lead','Contatos gerados'),out('at','Respondidos no mesmo dia'),out('ped','Primeiros pedidos'),out('rec','Receita nova no mês'))));C.forEach(x=>x[1]())};

/* dica flutuante */
const tip=H('div',{class:'tip',role:'tooltip'});document.body.append(tip);
const dica=(t,e)=>{tip.textContent=t;tip.classList.add('on');const r=tip.getBoundingClientRect();tip.style.left=Math.max(8,Math.min(innerWidth-r.width-8,e.clientX-r.width/2))+'px';tip.style.top=(e.clientY-r.height-16<8?e.clientY+20:e.clientY-r.height-16)+'px'},some=()=>tip.classList.remove('on');
addEventListener('pointermove',e=>{const a=e.target.closest?.('[data-tip]');if(a)dica(a.dataset.tip,e);else if(!e.target.dataset?.cap)some()});
addEventListener('focusin',e=>{const a=e.target.closest?.('[data-tip]');if(a){const r=a.getBoundingClientRect();dica(a.dataset.tip,{clientX:r.left+r.width/2,clientY:r.top})}});addEventListener('scroll',some,{passive:true});

/* monta as figuras quando ficam visíveis; as que dependem da largura são redesenhadas */
const FIXAS=['barras','calor','aneis','regua','bpmn','fluxo','cronograma','simulador'];
const monta=el=>{const w=Math.round(el.clientWidth);if(!w||el._w===w)return;if(el._w&&FIXAS.includes(el.dataset.viz)){el._w=w;return}el._w=w;const s=el._s??=$('script',el);try{const d=el._d??=JSON.parse(s.textContent);el.replaceChildren(s);V[el.dataset.viz](el,d,w)}catch(x){console.error('[EE V4]',el.dataset.viz,x)}};
const ro=new ResizeObserver(es=>es.forEach(e=>monta(e.target)));$$('[data-viz]').forEach(e=>ro.observe(e));

/* revelação, contador, barra do topo, visões por #ancora e teclado */
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.06,rootMargin:'0px 0px -5% 0px'});$$('.sec>.wrap>*').forEach(e=>{e.classList.add('r');io.observe(e)});
$$('.luz').forEach(l=>{for(let i=0;i<9;i++)l.append(H('i',{style:`--w:${140+i*47%260}px;--t:${8+i*9.5}%;--d:${5+i*1.7%5}s;--a:${-i*1.3}s`}))});
const hd=$('.hd'),prog=$('.prog'),conta=$('.conta'),vis=$$('[data-visao]');let telas=[];const R=$('.scroller');
const atual=()=>{let k=0;telas.forEach((t,i)=>{if(t.getBoundingClientRect().top<innerHeight*.4)k=i});return k};
const rola=()=>{if(R){document.body.classList.toggle('no-palco',!!telas[atual()]?.matches('.hero,.capa-abertura'));return}const v=vis.find(x=>!x.hidden)||document,f=$('.folha',v),e=$('.fim-d',v);const claro=f&&f.getBoundingClientRect().top<60&&!(e&&e.getBoundingClientRect().top<60);hd?.classList.toggle('claro',!!claro);if(prog)prog.style.transform=`scaleX(${scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight)})`;if(conta)conta.textContent=`${atual()+1} de ${telas.length}`;if(!vis.length){const id='#'+telas[atual()]?.id,l=$$('.pill a');if(l.some(x=>x.getAttribute('href')===id))l.forEach(x=>{const on=x.getAttribute('href')===id;if(on&&x.getAttribute('aria-current')!=='true'){const p=x.parentNode;p.scrollLeft=x.offsetLeft-p.offsetLeft-(p.clientWidth-x.offsetWidth)/2}x.setAttribute('aria-current',on)});else l.forEach(x=>x.setAttribute('aria-current',false))}};
const abre=()=>{if(R){telas=$$('section',R);rola();return}const h=location.hash.slice(1),alvo=h?document.getElementById(h):null;const v=alvo?.closest('[data-visao]')||vis[0];vis.forEach(x=>x.hidden=x!==v);$$('.pill a').forEach(a=>a.setAttribute('aria-current',a.getAttribute('href')==='#'+v?.id));telas=$$('.hero,.sec,.fim-d',v||document);const p=$('.pill'),q=$('.pill [aria-current=true]');if(p&&q)p.scrollLeft=q.offsetLeft-p.offsetLeft-(p.clientWidth-q.offsetWidth)/2;if(!alvo||alvo===v)scrollTo({top:0,behavior:'instant'});else alvo.scrollIntoView();rola()};
R?.addEventListener('scroll',rola,{passive:true});addEventListener('hashchange',abre);addEventListener('scroll',rola,{passive:true});addEventListener('resize',rola);
addEventListener('keydown',e=>{if(R||e.target.closest?.('input,button,[role=button],.palco-d,summary')||e.altKey||e.ctrlKey||e.metaKey)return;const s={ArrowRight:1,PageDown:1,ArrowLeft:-1,PageUp:-1}[e.key];if(!s||(R&&e.key[0]==='P'))return;e.preventDefault();const cx=telas[atual()]?.getBoundingClientRect();if(cx&&!telas[atual()].matches('.hero')&&(s>0?cx.bottom>innerHeight+120:cx.top<-120)){(R||window).scrollBy({top:s*innerHeight*.75,behavior:'smooth'});return}const k=Math.max(0,Math.min(telas.length-1,atual()+s));if(R){telas[k].scrollIntoView({behavior:'smooth'});return}scrollTo({top:k?telas[k].getBoundingClientRect().top+scrollY-60:0})});
abre();
}
