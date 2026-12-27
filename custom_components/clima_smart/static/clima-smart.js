(() => {
const label={heat:'Caldo',cool:'Freddo',off:'Spento',dry:'Deumidifica',fan_only:'Ventola',auto:'Auto',heat_cool:'Auto',unavailable:'Non disponibile',unknown:'Dato assente'};
const valid=s=>s && !['unknown','unavailable'].includes(s.state);
const fmt=v=>v==null?'—':Number(v).toLocaleString('it-IT',{maximumFractionDigits:1});
const css=`
:host{display:block;color:var(--primary-text-color);--mint:var(--primary-color,#008c84)}
ha-card{overflow:hidden}*{box-sizing:border-box}main{padding:16px}
header{background:linear-gradient(115deg,#11354b,#116563);color:white;padding:21px}
h2,h3,p{margin:0}h2{font-size:21px;font-weight:600}h3{font-size:16px;overflow-wrap:anywhere;line-height:1.35}
.row,nav,.adjust{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.row{justify-content:space-between}
header p{opacity:.9;margin-top:8px;font-size:13px}header strong{font-size:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
article{border:1px solid var(--divider-color,#aaa5);border-radius:16px;padding:14px;min-width:0;display:flex;flex-direction:column;gap:12px}
button,select,a{font:inherit;font-size:14px;cursor:pointer;border:1px solid var(--divider-color,#aaa6);background:var(--card-background-color,#fff);color:var(--primary-text-color,#202b32);border-radius:10px;padding:8px 11px;min-height:40px}
button:disabled,select:disabled{opacity:.5;cursor:default}button:enabled:hover{border-color:var(--mint)}select{max-width:100%;flex:1}
small,footer,summary{font-size:12px;color:var(--secondary-text-color);overflow-wrap:anywhere}footer{margin-top:auto;line-height:1.5}
.tag{border-radius:16px;padding:5px 9px;font-size:12px;background:var(--secondary-background-color,#eee)}
.heat{background:#ffead6;color:#994700}.cool{background:#ddf0ff;color:#135a8e}.vmc{background:#d6f5ee;color:#165f53}
b{font-size:27px;font-weight:500;letter-spacing:-.7px}.adjust button{font-size:20px;min-width:40px;padding:5px}.adjust strong{font-size:16px}
nav{margin:7px 0 16px}nav button{flex:1}details{margin-top:16px}summary{cursor:pointer;font-size:14px}a{display:inline-block;text-decoration:none}
.msg{font-size:13px;overflow-wrap:anywhere;margin-bottom:8px}.missing{margin:12px 0;overflow-wrap:anywhere}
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
  el(title,'h2',this.conf?.title||'Clima sede');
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
   const reading=row(box);el(reading,'b',fmt(a.temperature)+' °C');el(reading,'small','UR '+fmt(a.humidity)+' %');
   const num=states[a.target_entity],profile=states[a.profile_entity],value=Number(num?.state);
   const adjust=row(box);el(adjust,'small',vmc?'Obiettivo VMC':'Obiettivo');
   const group=el(adjust,'div',null,'adjust');
   const can=online(z)&&a.enabled&&valid(num)&&Number.isFinite(value)&&(vmc||(local(z)&&!['Manuale','Spento'].includes(profile.state)));
   const step=Number(num?.attributes.step)||1;
   const shift=sign=>{const next=value+step*sign;const b=button(group,sign>0?'+':'−',()=>this.send('number',[a.target_entity],next),!can||next<(num?.attributes.min??16)||next>(num?.attributes.max??30));b.setAttribute('aria-label',(sign>0?'Aumenta ':'Riduci ')+a.room)};
   shift(-1);el(group,'strong',fmt(valid(num)?value:a.goal)+' °C');shift(1);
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
