"""Eseguire con Python, Playwright e Chromium installati."""
from pathlib import Path

from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={"width":360,"height":800})
    page.set_content('<style>body{font:14px Arial;--secondary-text-color:#556479;--divider-color:#d6dde4}ha-card{display:block}</style><clima-smart></clima-smart>')
    page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'custom_components/clima_smart/static/clima-smart.js'))
    page.evaluate("""()=>{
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
    }""")
    assert page.locator('article').count()==6
    assert page.locator('select').count()==3
    assert page.locator('summary').inner_text().endswith('(1)')
    assert page.evaluate('document.documentElement.scrollWidth<=360')
    page.get_by_role('button',name='Aumenta Ambulatorio').click()
    assert page.evaluate("calls[0]")==['number','set_value',{'entity_id':['number.t0'],'value':22}]
    page.locator('nav button').last.click()
    assert page.evaluate("calls[1]")==['select','select_option',{'entity_id':['select.p1','select.p2','select.p3'],'option':'Spento'}]
    page.locator('select').first.select_option('Freddo')
    assert page.evaluate("calls[2][2]")=={'entity_id':['select.p1'],'option':'Freddo'}
    page.set_viewport_size({'width':1080,'height':900})
    page.evaluate("card.h.states['sensor.z0'].attributes.owner='Attesa VMC';card.hass=card.h")
    assert page.get_by_role('button',name='Aumenta Ambulatorio').is_disabled()
    assert page.evaluate('document.documentElement.scrollWidth<=1080')
    print("OK: 6 zone, VMC, monitor, offline, profilo, gruppo, scoperta, mobile e desktop")
    browser.close()
