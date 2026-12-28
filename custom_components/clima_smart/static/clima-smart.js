(() => {
function splitOptions(hass, cfg, name) {
  const add=(parent,tag,text)=>{
    const node=document.createElement(tag);
    if(text!=null)node.textContent=text;
    parent.append(node);
    return node;
  };
  const host=add(document.body,"div"), root=host.attachShadow({mode:"open"});
  add(root,"style",`
    dialog{width:min(440px,82vw);max-height:80dvh;overflow:auto;background:var(--card-background-color,#162634);color:var(--primary-text-color,#eff7ff);border:1px solid #879aad66;border-radius:20px;padding:20px;font:14px/1.45 system-ui}
    dialog::backdrop{background:#03132199}
    h2{margin:0 0 6px;font-size:19px}small{display:block;opacity:.82;margin:6px 0 12px}
    label{display:block;font-weight:550;margin-top:8px}select,button{box-sizing:border-box;font:inherit;color:inherit;background:#8395a51a;border:1px solid #8395a566;border-radius:10px;padding:9px;min-height:42px}
    select{width:100%;margin-top:4px}option{background:Canvas;color:CanvasText}
    footer,section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(158px,100%),1fr));gap:4px 10px}
    footer{margin-top:16px}button{cursor:pointer}button:last-child{background:#5de1c7;color:#07252d;font-weight:600}
    p{overflow-wrap:anywhere}button:disabled{opacity:.55}
  `);
  const dlg=add(root,"dialog"), vmc=cfg.domain==="vmc_smart";
  dlg.setAttribute("aria-label","Opzioni split");
  dlg.onclose=()=>host.remove();
  add(dlg,"h2","Opzioni split · "+name);
  add(dlg,"small","Solo in caldo o freddo, quando "+(vmc?"VMC Smart":"Clima Smart")+" controlla lo split. Il salvataggio non accende il dispositivo e non attiva il profilo.");
  const pick=add(add(dlg,"label","Profilo"),"select");
  for(const [key,label] of Object.entries(cfg.profiles)){
    const o=add(pick,"option",label+(key===cfg.active?" · attivo":""));o.value=key;o.selected=key===cfg.active;
  }
  const fields=add(dlg,"div"), note=add(dlg,"p",cfg.note);
  note.setAttribute("role","status");
  const actions=add(dlg,"footer"), close=add(actions,"button","Annulla"), save=add(actions,"button","Salva opzioni");
  close.onclick=()=>dlg.close();
  let inherit, inputs, dirty=false;
  function draw(){
    dirty=false;
    fields.replaceChildren();inputs=new Map();inherit=null;
    const profile=pick.value, saved=cfg.values[profile]||{};
    if(vmc && profile!=="*"){
      const line=add(fields,"label");
      inherit=add(line,"input");inherit.type="checkbox";inherit.checked=!(profile in cfg.values);
      line.append(" Usa il predefinito VMC");
    }
    const grid=add(fields,"section");
    const labels={on:"Attivo",off:"Disattivato",auto:"Automatico",low:"Bassa",medium:"Media",high:"Alta"};
    for(const [key,f] of Object.entries(cfg.fields)){
      const select=add(add(grid,"label",f.label),"select");
      select.title=key;
      add(select,"option","Non modificare").value="";
      for(const value of f.choices){
        const o=add(select,"option",Object.hasOwn(labels,value)?labels[value]:value);
        o.value=value;o.selected=value===saved[key];
      }
      inputs.set(key,select);
    }
    const sync=()=>{grid.hidden=!!inherit?.checked;grid.style.display=grid.hidden?"none":"grid"};
    if(inherit)inherit.onchange=sync;
    sync();
    const missing=Object.entries(saved).filter(([k,v])=>!cfg.fields[k]?.choices.includes(v));
    if(missing.length)add(fields,"small","Non disponibili, verranno rimossi al salvataggio · "+missing.map(([k])=>k).join(", "));
    if(!inputs.size)add(fields,"small","Nessuna opzione esposta. Controlla la disponibilità dello split e le entità abilitate.");
    save.disabled=!inputs.size;
    add(fields,"small","Health compare solo se esposto dal dispositivo. Le modifiche vengono inviate una alla volta nei cicli di regolazione.");
  }
  fields.onchange=()=>{dirty=true};
  let prev=pick.value;
  pick.onchange=()=>{
    if(dirty&&!window.confirm("Scartare le modifiche a questo profilo?")){pick.value=prev;return}
    prev=pick.value;draw();
  };
  save.onclick=async()=>{
    const options={};
    if(!inherit?.checked)for(const [k,s] of inputs)if(s.value)options[k]=s.value;
    save.disabled=pick.disabled=true;
    try{
      await hass.callService(cfg.domain,"split_options",{entry_id:cfg.entry_id,split:cfg.split,revision:cfg.revision,
        profile:pick.value,options,inherit:!!inherit?.checked});
      dlg.close();
    }catch(e){note.textContent=e.message||"Salvataggio non riuscito";save.disabled=pick.disabled=false}
  };
  draw();dlg.showModal();
}
const label={heat:'Caldo',cool:'Freddo',off:'Spento',dry:'Deumidifica',fan_only:'Ventola',auto:'Auto',heat_cool:'Auto',unavailable:'Non disponibile',unknown:'Dato assente'};
const valid=s=>s && !['unknown','unavailable'].includes(s.state);
const fmt=v=>v==null?'—':Number(v).toLocaleString('it-IT',{maximumFractionDigits:1});
const css=`
:host{display:block;container-type:inline-size;--ink:#f2f7ff;--dim:#a1b6ca;--mint:#4fe4cd;--sky:#74c6ff;--amber:#ffb77c;--line:#ffffff1a}
*{box-sizing:border-box}
ha-card{display:block;background:radial-gradient(ellipse at 12% 9%,#193345,transparent 58%),linear-gradient(145deg,#111e30,#0b1421);color:var(--ink);border:1px solid #33475b;border-radius:22px;overflow:hidden;font:14px/1.35 var(--primary-font-family,system-ui);font-variant-numeric:tabular-nums;box-shadow:0 12px 30px #04132721}
main,header{padding:clamp(12px,4cqw,25px)}
header{padding-bottom:0}header p{margin:8px 0 0;color:var(--dim)}header strong{color:var(--mint)}
h2,h3,p{margin:0}h2{font-size:clamp(18px,4cqw,24px);font-weight:600;letter-spacing:-.4px}h3{font-size:17px;font-weight:600;overflow-wrap:anywhere;max-width:100%}
.row,nav,.adjust{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.row{justify-content:space-between}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(274px,100%),1fr));gap:13px}
article{--tone:var(--mint);border:1px solid var(--line);border-radius:19px;padding:15px;min-width:0;background:linear-gradient(150deg,#ffffff06,#030d1a42);display:flex;flex-direction:column;gap:10px}
article.hot{--tone:var(--amber)}article.cold{--tone:var(--sky)}
button,select,a{font:inherit;min-width:0;cursor:pointer;border:1px solid var(--line);background:#ffffff06;color:var(--ink);border-radius:11px;padding:9px 11px;min-height:42px}
button:disabled,select:disabled{opacity:.42;cursor:default}button:enabled:hover,select:hover,a:hover{background:#ffffff14}button:focus-visible,select:focus-visible,a:focus-visible{outline:2px solid var(--sky)}select{max-width:100%;flex:1}option{background:#112335;color:white}
small,footer,summary{font-size:12px;color:var(--dim);overflow-wrap:anywhere}footer{margin-top:auto;line-height:1.55}
.tag{border-radius:20px;padding:5px 9px;font-size:12px;background:#ffffff0b}
.heat{background:#ffad6414;color:var(--amber)}.cool{background:#74c6ff14;color:var(--sky)}.vmc,.eco{background:#50e5cb10;color:var(--mint)}
.adjust button{font-size:21px;min-width:42px;padding:5px}.adjust strong{font-size:16px}
nav{margin:8px 0 17px}nav button{flex:1}nav button:nth-child(2){color:var(--mint)}nav button:last-child{color:#ffa69c}details{margin-top:16px}summary{cursor:pointer;font-size:14px}a{display:inline-block;text-decoration:none}
.msg{font-size:13px;overflow-wrap:anywhere;margin-bottom:8px;color:var(--mint)}.missing{margin:12px 0;overflow-wrap:anywhere}
.dial{width:192px;max-width:100%;aspect-ratio:1;margin:0 auto -2px;position:relative;display:grid;place-items:center;isolation:isolate;border-radius:50%;background:radial-gradient(circle,#172e42 0%,#0b1929 61%,transparent 62%)}
.dial:before,.dial:after{content:"";position:absolute;inset:0;border-radius:50%;z-index:-1;background:conic-gradient(from 220deg,var(--tone) var(--arc),#ffffff1c var(--arc) 280deg,transparent 280deg);mask:radial-gradient(transparent 65%,black 66% 70%,transparent 71%);-webkit-mask:radial-gradient(transparent 65%,black 66% 70%,transparent 71%)}
.dial:after{inset:10px;background:repeating-conic-gradient(from 220deg,#aacce067 0deg 1deg,transparent 1deg 5deg);clip-path:polygon(0 0,100% 0,100% 100%,92% 100%,50% 50%,8% 100%,0 100%)}
.needle{position:absolute;inset:0;transform:rotate(var(--target));pointer-events:none}
.needle:after{content:"";display:block;width:9px;height:9px;border-radius:50%;background:white;box-shadow:0 0 9px var(--tone);margin:auto}
.core{display:grid;justify-items:center;gap:3px}.core b{font-size:33px;font-weight:500;letter-spacing:-1.3px}.cap{letter-spacing:1.5px;text-transform:uppercase;font-size:10px;color:var(--dim)}
.air{display:flex;gap:4px;height:20px;align-items:center;color:var(--tone)}
.air i{height:16px;width:3px;border-radius:6px;background:currentColor;opacity:.28;transform:skewX(-19deg)}
.live .air i{animation:flow 1.65s ease-in-out infinite}.live .air i:nth-child(2){animation-delay:-.32s}.live .air i:nth-child(3){animation-delay:-.64s}
.live .dial:before{animation:pulse 3s ease-in-out infinite}
 .rotor{width:26px;height:26px;display:inline-block;position:relative;vertical-align:middle;margin-right:9px;color:var(--mint);border-radius:50%;background:radial-gradient(circle,currentColor 0 11%,transparent 12%)}
.rotor i{position:absolute;background:currentColor;width:44%;height:34%;top:12%;left:49%;border-radius:80% 45% 88% 14%;transform-origin:2% 112%}
.rotor i:nth-child(2){transform:rotate(90deg)}.rotor i:nth-child(3){transform:rotate(180deg)}.rotor i:nth-child(4){transform:rotate(270deg)}
.spinning{animation:rotate 3.2s linear infinite}
@keyframes rotate{to{transform:rotate(360deg)}}
.insight{color:var(--tone);font-size:12px;text-align:center;min-height:17px}
@keyframes pulse{50%{opacity:.62}}@keyframes flow{0%,100%{transform:translateY(-3px) skewX(-19deg);opacity:.2}50%{transform:translateY(3px) skewX(-19deg);opacity:1}}
@media(prefers-reduced-motion:reduce){.live .air i,.live .dial:before,.spinning{animation:none}}
@container(max-width:325px){article{padding:11px}.row{gap:5px}.adjust{gap:5px}.core b{font-size:28px}}
`;
class ClimaSmart extends HTMLElement {
 constructor(){super();this.attachShadow({mode:'open'})}
 setConfig(config){this.conf=config;this.key=null;if(this.h)this.render()}
 getCardSize(){return 3+4*(this.count||1)}
 set hass(h){this.h=h;this.render()}
 more(id){this.dispatchEvent(new CustomEvent('hass-more-info',{detail:{entityId:id},bubbles:true,composed:true}))}
 async send(domain,ids,value){
  if(this.busy||!ids.length)return;
  this.busy=true;this.msg='Invio in corso…';this.key=null;this.render();
  try{
   if(domain==='select')await this.h.callService('select','select_option',{entity_id:ids,option:value});
   else await this.h.callService('number','set_value',{entity_id:ids,value});
   this.msg='Richiesta inviata · '+ids.length+' '+(ids.length===1?'zona':'zone')+'. Verifica lo stato dopo la regolazione.';
  }catch(e){this.msg='Comando non completato · '+(e.message||String(e))}
  finally{this.busy=false;this.key=null;this.render()}
 }
 render(){
  const states=this.h.states, all=Object.values(states);
  const zones=all.filter(s=>s.entity_id.startsWith('sensor.')&&s.attributes.clima_smart&&s.attributes.split)
   .sort((a,b)=>a.attributes.priority-b.attributes.priority||a.attributes.room.localeCompare(b.attributes.room));
  const linked=new Set(zones.map(z=>z.attributes.split));
  const extra=all.filter(s=>s.entity_id.startsWith('climate.')&&!linked.has(s.entity_id)&&!(this.conf?.exclude||[]).includes(s.entity_id));
  const key=JSON.stringify([zones.map(z=>{const a=z.attributes;return [a,z.state,states[a.split]?.state,states[a.profile_entity]?.state,states[a.target_entity]?.state]}),extra.map(s=>[s.entity_id,s.state,s.attributes.friendly_name])]);
  if(key===this.key)return;
  this.key=key;this.count=zones.length;
  const root=this.shadowRoot,open=root.querySelector('details')?.open;
  root.replaceChildren();
  const el=(parent,tag,text,cls)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!=null)x.textContent=text;parent.append(x);return x};
  const button=(p,title,fn,disabled=false)=>{const b=el(p,'button',title);b.disabled=disabled||!!this.busy;b.onclick=fn;return b};
  const row=p=>el(p,'div',null,'row');
  el(root,'style',css);const card=el(root,'ha-card'),top=el(card,'header'),title=row(top);
  const heading=el(title,'h2');
  const spinning=zones.some(z=>valid(z)&&valid(states[z.attributes.split])&&['heating','cooling','drying','fan'].includes(z.attributes.hvac_action));
  const rotor=el(heading,'span',null,'rotor'+(spinning?' spinning':''));
  for(let i=0;i<4;i++)el(rotor,'i');
  el(heading,'span',this.conf?.title||'Clima sede');
  const power=zones.find(z=>z.attributes.power!=null)?.attributes.power;
  if(power!=null)el(title,'strong',fmt(power)+' W · sede');
  const online=z=>valid(z)&&valid(states[z.attributes.split]);
  const local=z=>online(z)&&z.attributes.owner==='Clima Smart'&&z.attributes.enabled&&valid(states[z.attributes.profile_entity]);
  const active=zones.filter(z=>online(z)&&states[z.attributes.split].state!=='off').length;
  el(top,'p',zones.length+' zone · '+active+' accese · '+zones.filter(z=>!online(z)).length+' non disponibili');
  const main=el(card,'main'),eligible=zones.filter(local);
  el(main,'small','Comandi collettivi · '+eligible.length+' zone locali abilitate su '+zones.length);
  const nav=el(main,'nav');
  for(const [name,opt] of [['Auto','Automatica'],['Eco','Eco'],['Spegni','Spento']]){
   button(nav,name,()=>{
    const targets=eligible.filter(z=>opt!=='Spento'||states[z.attributes.split].attributes.hvac_modes?.includes('off'));
    if(!targets.length){this.msg='Nessuna zona compatibile';this.key=null;this.render();return}
    if(window.confirm(opt+' per '+targets.map(z=>z.attributes.room).join(', ')+'? I profili locali verranno sostituiti.'))
      this.send('select',targets.map(z=>z.attributes.profile_entity),opt);
   },!eligible.length);
  }
  if(this.msg)el(main,'p',this.msg,'msg').setAttribute('role','status');
  const grid=el(main,'div',null,'grid');
  for(const z of zones){
   const a=z.attributes,device=states[a.split],mode=device?.state||'unavailable',vmc=a.owner==='VMC Smart';
   const box=el(grid,'article'),head=row(box);
   el(head,'h3',a.room);el(head,'span',label[mode]||mode,'tag '+(mode==='heat'||mode==='cool'?mode:''));
   const meta=row(box);el(meta,'span',a.enabled?a.owner:(a.owner||'')+' · Monitor','tag'+(vmc?' vmc':''));
   el(meta,'small',a.group||'Singolo');
   const live=online(z)&&['heating','cooling','drying','fan'].includes(a.hvac_action);
   box.className=(mode==='heat'?'hot':mode==='cool'?'cold':'')+(live?' live':'');
   const dial=el(box,'div',null,'dial');
   const angle=n=>Math.max(0,Math.min(280,(Number(n)-16)*20));
   if(dial.style.setProperty){
    dial.style.setProperty('--arc',angle(a.temperature)+'deg');
    dial.style.setProperty('--target',(220+angle(a.goal))+'deg');
   }
   if(a.goal!=null)el(dial,'span',null,'needle');
   const core=el(dial,'div',null,'core');
   const air=el(core,'div',null,'air');
   for(let i=0;i<3;i++)el(air,'i');
   el(core,'span','Ambiente','cap');
   el(core,'b',fmt(a.temperature)+' °C');
   el(core,'small','UR '+fmt(a.humidity)+' %');
   const facts=[];
   if(!online(z))facts.push('In attesa di dati');
   else{
    if(a.away_eco||a.profile==='Eco'&&!vmc)facts.push('Eco'+(a.away_eco?' · assenza':''));
    if(a.early)facts.push('Anticipo attivo');
    if(a.starts_in!=null)facts.push('Fascia tra '+a.starts_in+' min');
    if(a.eta>0&&!vmc)facts.push('Obiettivo in circa '+a.eta+' min');
    else if(a.samples<3&&a.samples!=null)facts.push('Apprendimento '+a.samples+'/3');
    else if(!facts.length)facts.push(a.hvac_action==='idle'?'In attesa':live?'In funzione':a.samples>=3?'Modello termico pronto':'Monitoraggio');
   }
   el(box,'div',facts.join(' · '),'insight');
   const num=states[a.target_entity],profile=states[a.profile_entity],value=Number(num?.state);
   const adjust=row(box);el(adjust,'small',vmc?'Obiettivo VMC':'Obiettivo');
   const group=el(adjust,'div',null,'adjust');
   const can=!a.away_eco&&online(z)&&a.enabled&&valid(num)&&Number.isFinite(value)&&(vmc||(local(z)&&!['Manuale','Spento'].includes(profile.state)));
   const step=Number(num?.attributes.step)||1;
   const shift=sign=>{const next=value+step*sign;const b=button(group,sign>0?'+':'−',()=>this.send('number',[a.target_entity],next),!can||next<(num?.attributes.min??16)||next>(num?.attributes.max??30));b.setAttribute('aria-label',(sign>0?'Aumenta ':'Riduci ')+a.room)};
   shift(-1);el(group,'strong',fmt(valid(num)?value:a.goal)+' °C');shift(1);
   if(can&&a.suggestion!=null&&!vmc&&profile.state!=="Eco"){
    button(box,'Applica abitudine · '+fmt(a.suggestion)+' °C',()=>this.send('number',[a.target_entity],a.suggestion));
   }
   if(a.split_options && this.h.user?.is_admin){
    button(box,"Opzioni split per profilo",()=>splitOptions(this.h,a.split_options,a.room));
    if(a.split_options.note)el(box,"small",a.split_options.note);
   }
   if(local(z)){
    const controls=row(box),select=el(controls,'select');select.setAttribute('aria-label','Profilo '+a.room);select.disabled=!!this.busy;
    for(const opt of profile.attributes.options||[]){
     const o=el(select,'option',opt);o.selected=profile.state===opt;
     const req={Caldo:'heat',Freddo:'cool',Spento:'off'}[opt];o.disabled=!!req&&!device.attributes.hvac_modes?.includes(req);
    }
    select.onchange=()=>this.send('select',[a.profile_entity],select.value);
    if(device.attributes.hvac_modes?.includes('off'))button(controls,'Spegni',()=>this.send('select',[a.profile_entity],'Spento'),profile.state==='Spento');
   }
   if(a.vmc?.changes!=null)el(box,'small',fmt(a.vmc.changes)+' ACH · '+(a.vmc.ac_period||'VMC')+(a.vmc.ac_goal!=null?' · Effettivo '+fmt(a.vmc.ac_goal)+' °C':''));
   el(box,'footer',online(z)?z.state:'Dati non disponibili');
   button(box,'Dettagli zona',()=>this.more(z.entity_id));
  }
  if(!zones.length)el(main,'p','Aggiungi una zona per ciascuno split nelle impostazioni di Clima Smart.');
  if(extra.length){
   const d=el(main,'details');d.open=open||!zones.length;el(d,'summary','Entità climate da verificare ('+extra.length+')');
   for(const s of extra)el(d,'p',(s.attributes.friendly_name||s.entity_id)+' · '+s.entity_id+' · '+(label[s.state]||s.state),'missing');
  }
  const link=el(main,'a','Configura ambienti');link.href='/config/integrations/integration/clima_smart';link.style.marginTop='16px';
 }
}
if(!customElements.get('clima-smart'))customElements.define('clima-smart',ClimaSmart);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='clima-smart'))window.customCards.push({type:'clima-smart',name:'Clima Smart',description:'Tutti gli ambienti, comandi di zona e priorità VMC.'});
})();
