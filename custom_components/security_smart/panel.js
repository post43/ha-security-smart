/* Security Smart Card 0.3.0 */
{
const names={away:'Totale',home:'Parziale',night:'Notte',disarm:'Disinserisci'};
const states={armed_away:'Totale',armed_home:'Parziale',armed_night:'Notte',pending:'In attesa',arming:'Inserimento',disarming:'Disinserimento',disarmed:'Disinserito',triggered:'Allarme in corso',unavailable:'Non disponibile',unknown:'Sconosciuto'};
const safe=x=>String(x??'').replace(/[<>&"']/g,t=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[t]));
const problems={busy:'Operazione in corso',blocked:'Verifica i sensori del profilo',state:'Stato cambiato o profilo non supportato',disabled:'Comandi disattivati',limited:'Troppi tentativi. Attendi 5 minuti.',invalid_pin:'PIN errato',native_code:'Usa il pannello nativo per il codice della centrale',service:'Errore della centrale. Verifica lo stato.'};
class SmartCard extends HTMLElement {
  static getStubConfig(){return {title:'Security Smart'}}
  getCardSize(){return 5}
  constructor(){
    super();this.attachShadow({mode:'open'});this.opts={};
    this.shadowRoot.addEventListener('click',e=>this.clickKey(e.target.closest('button')?.dataset.k));
    this.shadowRoot.addEventListener('keydown',e=>{if(e.key==='Escape')this.cancel()});
  }
  setConfig(config){this.opts=config;this.render()}
  set hass(h){
    const changed=this.h?.user?.id!==h.user?.id||this.h?.connection!==h.connection;
    this.h=h;
    if(changed){this.info=null;this.cancel();this.load()}
    this.render();
  }
  connectedCallback(){if(this.h)this.load()}
  disconnectedCallback(){this.ticket={};this.info=null;clearTimeout(this.timer);clearTimeout(this.wait);this.mode=null;this.pending=null;this.shadowRoot.innerHTML='';this.last=null}
  async load(){
    if(!this.h?.user?.is_admin){this.note='Riservato agli amministratori';this.render();return}
    const ticket=this.ticket={};
    try{
      const data=await this.h.callWS({type:'security_smart/info'});
      if(ticket!==this.ticket)return;
      this.info=data;this.note='';
    }catch{if(ticket!==this.ticket)return;this.info=null;this.note='Configura Security Smart 0.3.0 in Home Assistant'}
    this.render();
  }
  cancel(){clearTimeout(this.timer);this.mode=null;this.note='';this.render()}
  clickKey(k){
    if(!k||this.sending)return;
    if(k==='refresh'){this.cancel();this.load();return}
    if(k==='cancel'){this.cancel();return}
    if(k==='zones'){this.open=!this.open;this.render();return}
    if(Object.hasOwn(names,k)){
      this.note='';this.mode=k;this.expected=this.h.states[this.info.panel]?.state;
      clearTimeout(this.timer);this.timer=setTimeout(()=>this.cancel(),45000);
      this.render();return;
    }
    const input=this.shadowRoot.querySelector('input');
    if(!input)return;
    if(k==='send'){this.send(input);return}
    if(k==='back')input.value=input.value.slice(0,-1);
    else if(/^\d$/.test(k)&&input.value.length<12)input.value+=k;
  }
  async send(input){
    if(!this.mode||(this.pending&&this.mode!=='disarm')||!/^\d{6,12}$/.test(input.value)){input.reportValidity();return}
    clearTimeout(this.wait);this.pending=null;
    const mode=this.mode, panel=this.info.panel, expected=this.expected;
    const request={type:'security_smart/command',mode,panel,expected,pin:input.value};
    input.value='';this.mode=null;clearTimeout(this.timer);this.sending=true;this.note='Invio…';this.render();
    try{
      await this.h.callWS(request);
      this.pending={target:mode==='disarm'?'disarmed':'armed_'+mode};
      this.note='Inviato · attendo conferma dalla centrale';
      clearTimeout(this.wait);
      this.wait=setTimeout(()=>{this.pending=null;this.note='Conferma non ricevuta. Verifica la centrale.';this.render()},330000);
    }catch(e){this.note=problems[e.code]||'Esito incerto. Controlla la centrale.'}
    finally{this.sending=false;this.render()}
  }
  render(){
    if(!this.h)return;
    const cfg=this.info, all=this.h.states, panel=cfg&&all[cfg.panel], state=panel?.state||'unavailable';
    if(this.mode&&state!==this.expected){this.mode=null;this.note='Stato cambiato, operazione annullata'}
    if(this.pending&&state===this.pending.target){clearTimeout(this.wait);this.pending=null;this.note='Stato confermato'}
    if(this.pending&&this.pending.target!=="disarmed"&&["triggered","pending"].includes(state)){this.pending=null;clearTimeout(this.wait);this.note='Verifica lo stato della centrale'}
    const flags=panel?.attributes.supported_features||0;
    const modes=state==='disarmed'?['away','home','night'].filter((_,i)=>flags&(1<<i)):['triggered','pending','arming','armed_away','armed_home','armed_night','armed_custom_bypass','armed_vacation'].includes(state)?['disarm']:[];
    const blocked=m=>(cfg.checks[m]||[]).filter(id=>all[id]?.state!=='off');
    const btn=(k,label,disabled=false)=>`<button data-k="${k}" ${disabled?'disabled':''}>${safe(label)}</button>`;
    const alarm=cfg&&Object.values(all).find(s=>s.attributes.centrale===cfg.panel&&s.attributes.dp===26);
    const zone=alarm?.attributes.zona;
    const controls=cfg?.enabled&&this.opts.read_only!==true;
    const html=`<style>
    :host{display:block;color:var(--primary-text-color,#17314a);font:14px system-ui}
    ha-card{display:block;padding:16px;border-radius:18px;background:var(--card-background-color,#fff)}
    .row{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
    .hero{border-radius:14px;padding:16px;color:white;background:#10364c;margin:12px 0;border-left:5px solid #53dbc0}
    .danger{background:#942137;border-color:#ffc1bf}.fault{background:#5b4520;border-color:#fac667}
    b{font-size:16px}strong{font-size:25px;display:block;margin:4px 0}small{opacity:.86}
    button,input{font:inherit;color:inherit;border:1px solid var(--divider-color,#d2dde4);border-radius:12px;background:transparent;padding:10px;min-height:44px;cursor:pointer}
    button:disabled{opacity:.45}button[data-k=send]{background:#086058;color:white}
    .keys{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;max-width:290px;margin:12px auto}
    .keys button{font-size:18px}input{width:100%;box-sizing:border-box;text-align:center;letter-spacing:5px;margin-top:8px}
    p{overflow-wrap:anywhere;line-height:1.45}button:active{background:#90cfc655}footer{margin-top:14px}
    </style><ha-card><div class="row"><b>${safe(this.opts.title||'Security Smart')}</b>${!this.mode?btn('refresh','Aggiorna',this.sending):''}</div>
    ${cfg?`<div class="hero ${state==='triggered'?'danger':['unknown','unavailable'].includes(state)?'fault':''}"><small>${safe(panel?.attributes.friendly_name||cfg.panel)}</small><strong>${safe(states[state]||state)}</strong><small>${cfg.devices.length} periferiche · ${cfg.devices.filter(id=>!all[id]||['unknown','unavailable'].includes(all[id].state)).length} senza dati</small></div>
    ${this.mode?`<b>Conferma · ${names[this.mode]}</b><input type="password" aria-label="PIN Security Smart" inputmode="numeric" required pattern="[0-9]{6,12}" maxlength="12" autocomplete="off" placeholder="PIN"><div class="keys">${[1,2,3,4,5,6,7,8,9].map(n=>btn(n,n)).join('')}${btn('back','⌫')}${btn(0,0)}${btn('cancel','Esci')}</div><div class="row">${btn('cancel','Annulla')}${btn('send','Conferma')}</div>`:
    controls?`<div class="row">${modes.map(m=>btn(m,names[m],!!(this.sending||(this.pending&&m!=='disarm')||blocked(m).length))).join('')}</div>${modes.map(m=>blocked(m).length?`<p>${names[m]} · controlla ${blocked(m).map(id=>safe(all[id]?.attributes.friendly_name||id)).join(', ')}</p>`:'').join('')}`:'<small>Sola lettura</small>'}
    ${!this.mode?`<footer class="row"><small>Memoria RF · ${zone?'zona '+safe(zone):'nessuna zona'}</small>${btn('zones',this.open?'Chiudi zone':'Zone RF')}</footer>
    ${this.open?Object.entries(cfg.zones).map(([z,n])=>`<p>${safe(z)} · ${safe(n)}</p>`).join('')||'<p>Nessuna zona configurata</p>':''}`:''}`:''}
    <p role="status">${safe(this.note)}</p></ha-card>`;
    if(this.last!==html){this.last=html;this.shadowRoot.innerHTML=html}
  }
}
if(!customElements.get('security-smart-card'))customElements.define('security-smart-card',SmartCard);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='security-smart-card'))window.customCards.push({type:'security-smart-card',name:'Security Smart',description:'Centrale G30, profili e zone RF'});
}

const esc = v => String(v ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = {armed_home:'Parziale',armed_away:'Totale',armed_night:'Notturno',disarmed:'Disinserito',triggered:'Allarme in corso',pending:'In attesa',arming:'Inserimento',unavailable:'Non disponibile',unknown:'Sconosciuto',idle:'In attesa',on:'Attivo',off:'Inattivo'};
const missing = s => !s || ['unknown','unavailable'].includes(s.state);
class SecuritySmart extends HTMLElement {
  constructor(){
    super();
    this.attachShadow({mode:'open'});
    this.shadowRoot.innerHTML='<style>:host{display:block;height:100%;overflow:auto}</style><div style="padding:14px;max-width:980px;margin:auto"><security-smart-card></security-smart-card></div><div id="body"></div>';
    this.card=this.shadowRoot.querySelector('security-smart-card');
    this.body=this.shadowRoot.querySelector('#body');
    

    this.filter='Tutte';
    this.body.addEventListener('click',e=>{
      const b=e.target.closest('button');
      if(!b)return;
      if(b.dataset.filter){this.filter=b.dataset.filter;this.paint()}
      else this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));
    });
  }
  set panel(p){this.cfg=p.config;this.paint()}
  set hass(h){this.h=h;this.card.hass=h;this.paint()}
  paint(){
    if(!this.h||!this.cfg?.panel)return;
    const {panel,devices=[]}=this.cfg, states=this.h.states, central=states[panel];
    const sensors=Object.values(states).filter(s=>s.attributes.centrale===panel);
    const dp=n=>sensors.find(s=>s.attributes.dp===n);
    const alarm=dp(26);
    const data=devices.map(id=>{
      const s=states[id],dc=s?.attributes.device_class;
      const group=id.startsWith('camera.')?'Video':['smoke','gas','carbon_monoxide','moisture','tamper','safety'].includes(dc)?'Sicurezza':['door','window','opening','garage_door','motion','occupancy'].includes(dc)?'Accessi':'Altro';
      const text=!s?'Non disponibile':labels[s.state]||this.h.formatEntityState?.(s)||s.state;
      const active=s?.state==='on'&&id.startsWith('binary_sensor.');
      return {id,group,name:s?.attributes.friendly_name||id,text,level:missing(s)?'warn':active?'alert':''};
    });
    const filters=['Tutte',...new Set(data.map(d=>d.group)),'Senza dati','Da verificare'];
    const rows=data.filter(d=>this.filter==='Tutte'||this.filter===d.group||(this.filter==='Senza dati'&&d.level==='warn')||(this.filter==='Da verificare'&&d.level));
    const msg=s=>esc(missing(s)?s?.attributes.diagnosi||'Dato assente':s.state);
    const html=`<style>
    :host{display:block;height:100%;overflow:auto;background:var(--primary-background-color,#f3f6fa);color:var(--primary-text-color,#19324a);font:15px system-ui}
    header{display:flex;align-items:center;gap:12px;padding:12px;background:var(--card-background-color,white)}
    button{cursor:pointer;background:var(--card-background-color,white);color:inherit;border:1px solid var(--divider-color,#d7e0e6);border-radius:24px;padding:10px 15px;font:inherit}
    button[aria-pressed=true]{background:#12645f;color:white}main{max-width:980px;margin:auto;padding:20px}
    section,article{background:var(--card-background-color,white);border-radius:18px;padding:19px;min-width:0;overflow-wrap:anywhere}
    section{background:#12354c;color:white;border-left:7px solid #55d7bd}h1{font-size:30px;margin:6px 0}h2{font-size:19px;margin:24px 0 12px}
    small{opacity:.83;display:block;margin:5px 0}nav{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:10px}
    .warn{border-left:6px solid #ebaa39}.alert{border-left:6px solid #ec5862}section.alert{background:#912938}
    strong{display:block;margin-top:8px}article b{font-size:16px}a{color:var(--primary-color,#147379)}
    </style>
    <header><button aria-label="Menu">☰</button><b>Security Smart</b></header>
    <main><section class="${missing(central)?'warn':central.state==='triggered'?'alert':''}">
    <small>CENTRALE · ${esc(central?.attributes.friendly_name||panel)}</small>
    <h1>${esc(central?labels[central.state]||central.state:'Non disponibile')}</h1>
    ${data.length} periferiche · ${data.filter(d=>d.level==='warn').length} senza dati · ${data.filter(d=>d.level==='alert').length} sensori attivi</section>
    <h2>Periferiche</h2><nav>${filters.map(f=>`<button data-filter="${f}" aria-pressed="${this.filter===f}">${f}</button>`).join('')}</nav>
    <div class="grid">${rows.map(d=>`<article class="${d.level}"><small>${d.group}</small><b>${esc(d.name)}</b><strong>${esc(d.text)}</strong><small>${esc(d.id)}</small></article>`).join('')||'Nessuna periferica nella selezione.'}</div>
    <h2>Memoria G30</h2><p>I messaggi possono riferirsi a eventi precedenti.</p>
    <div class="grid"><article><small>DP 26 · Allarme memorizzato</small>${msg(alarm)}
    <strong>Zona ${esc(alarm?.attributes.zona||'—')} ${esc(alarm?.attributes.nome_zona)}</strong></article>
    <article><small>DP 101 · Notifica memorizzata</small>${msg(dp(101))}</article></div>
    <p><a href="/config/integrations/integration/security_smart">Configura Security Smart</a></p></main>`;
    if(html!==this.last){this.last=html;this.body.innerHTML=html}
  }
}
if(!customElements.get('security-smart-panel'))customElements.define('security-smart-panel',SecuritySmart);
