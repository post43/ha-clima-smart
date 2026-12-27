class ClimaSmart extends HTMLElement {
 setConfig(config){this.config=config}
 getCardSize(){return 6}
 set hass(h){
  const zones=Object.values(h.states).filter(x=>x.attributes.clima_smart);
  zones.sort((a,b)=>a.attributes.priority-b.attributes.priority);
  const card=document.createElement('ha-card');
  card.innerHTML=`<style>
  .cs{padding:18px}.cs h2{margin:0 0 6px;font-weight:550}.cs small{color:var(--secondary-text-color)}
  .csgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:10px;margin-top:16px}
  .cs button{background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:16px;color:inherit;text-align:left;padding:15px;cursor:pointer;font:inherit}
  .cs strong{display:block;font-size:26px;margin:12px 0}.cs span{float:right;color:var(--primary-color)}.cs footer{margin-top:12px;font-size:13px}
  </style><div class="cs"><h2>Clima sede</h2><small></small><div class="csgrid"></div></div>`;
  card.querySelector('small').textContent=zones.length?zones.filter(z=>['heat','cool'].includes(z.attributes.current)).length+' in caldo o freddo · '+zones.length+' ambienti':'Nessun ambiente configurato';
  for(const z of zones){
   const a=z.attributes,b=document.createElement('button');
   const add=(tag,txt)=>{const el=document.createElement(tag);el.textContent=txt;b.append(el)};
   add('span',a.current??'—');add('b',a.room);add('strong',(a.temperature??'—')+' °C');
   add('small','Obiettivo '+(a.goal??'—')+' °C · UR '+(a.humidity??'—')+' %');
   add('footer',a.owner+' · '+z.state);
   if(a.vmc?.changes!=null)add('footer',a.vmc.changes+' ACH · '+(a.vmc.ac_period??''));
   if(a.power!=null)add('footer','Sede '+Math.round(a.power)+' W');
   b.onclick=()=>this.dispatchEvent(new CustomEvent('hass-more-info',{detail:{entityId:z.entity_id},bubbles:true,composed:true}));
   card.querySelector('.csgrid').append(b);
  }
  this.replaceChildren(card);
 }
}
if(!customElements.get('clima-smart'))customElements.define('clima-smart',ClimaSmart);
