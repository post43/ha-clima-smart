const assert=require("node:assert/strict");
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.style={}}
 attachShadow(){return this.shadowRoot=new Element("shadow")}
 append(x){this.children.push(x)}
 replaceChildren(){this.children=[]}
 setAttribute(k,v){this[k]=v}
 querySelector(tag){return this.all(tag)[0]}
 all(tag){return this.children.flatMap(c=>[...(c.tag===tag?[c]:[]),...c.all(tag)])}
}
global.HTMLElement=Element;global.window=global;
global.customElements={get:()=>false,define:(_,c)=>global.card=new c()};
global.document={createElement:t=>new Element(t),querySelector:()=>card};
require("../custom_components/clima_smart/static/clima-smart.js");
(async()=>{

    window.calls=[];window.confirm=()=>true;
    const states={}, add=(entity_id,state,attributes={})=>states[entity_id]={entity_id,state,attributes};
    for(let i=0;i<6;i++){
      add('climate.s'+i,i===5?'unavailable':'heat',{hvac_modes:['off','heat','cool']});
      add('select.p'+i,'Automatica',{options:['Automatica','Eco','Caldo','Freddo','Spento']});
      add('number.t'+i,'21',{step:1,min:16,max:30});
      add('sensor.z'+i,'Regolazione',{clima_smart:true,split:'climate.s'+i,room:['Ambulatorio','Reception','Ufficio','Sala riunioni','Segreteria','Studio'][i],temperature:19+i/2,humidity:51,owner:i?'Clima Smart':'VMC Smart',priority:i+1,enabled:i!==4,target_entity:'number.t'+i,profile_entity:'select.p'+i,group:i<4?'Dual '+Math.floor(1+i/2):'',vmc:i?{}:{changes:15,ac_period:'Comfort'}});
    }
    add('climate.altro','off');
    window.card=document.querySelector('clima-smart');
    card.setConfig({});card.hass={states,callService:async(...a)=>calls.push(a)};
    
const root=card.shadowRoot;
assert.equal(root.all("article").length,6);
assert.equal(root.all("select").length,3);
assert.match(root.querySelector("summary").textContent,/\(1\)/);
await root.all("button").find(b=>b["aria-label"]==="Aumenta Ambulatorio").onclick();
assert.deepEqual(calls[0],["number","set_value",{entity_id:["number.t0"],value:22}]);
root.querySelector("nav").all("button")[2].onclick();
await Promise.resolve();
assert.deepEqual(calls[1],["select","select_option",{entity_id:["select.p1","select.p2","select.p3"],option:"Spento"}]);
const profile=root.querySelector("select");profile.value="Freddo";await profile.onchange();
assert.deepEqual(calls[2][2],{entity_id:["select.p1"],option:"Freddo"});
states["sensor.z0"].attributes.owner="Attesa VMC";card.hass=card.h;
assert(root.all("button").find(b=>b["aria-label"]==="Aumenta Ambulatorio").disabled);
for(let i=0;i<6;i++){states["sensor.z"+i].attributes.enabled=true;states["sensor.z"+i].attributes.owner="Clima Smart";states["climate.s"+i].state="cool"}
card.hass=card.h;
assert.equal(root.all('select').length,6);
root.querySelector("nav").all("button")[1].onclick();
assert.equal(calls[3][2].entity_id.length,6);
await Promise.resolve();
Object.assign(states["sensor.z1"].attributes,{samples:4,eta:20,hvac_action:'cooling',suggestion:23});
card.hass=card.h;
assert(root.all("article").some(b=>b.className.includes("live")));
assert(root.all("div").some(b=>b.textContent?.includes("20 min")));
await root.all("button").find(b=>b.textContent==="Applica abitudine · 23 °C").onclick();
assert.equal(calls.at(-1)[2].value,23);
console.log("OK: 6 zone, VMC, monitor, offline, profilo, gruppo, scoperta");
})();
