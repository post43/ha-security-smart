/* Security Smart Card 0.16.0 */
{
const names={away:'Totale',home:'Parziale',night:'Notte',disarm:'Disinserisci'};
const states={armed_away:'Totale',armed_home:'Parziale',armed_night:'Notte',armed_vacation:'Vacanza',armed_custom_bypass:'Personalizzato',pending:'In attesa',arming:'Inserimento',disarming:'Disinserimento',disarmed:'Disinserito',triggered:'Allarme in corso',unavailable:'Non disponibile',unknown:'Sconosciuto'};
const safe=x=>String(x??'').replace(/[<>&"']/g,t=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[t]));
const problems={busy:'Operazione in corso',blocked:'Verifica i sensori del profilo',state:'Stato cambiato o profilo non supportato',disabled:'Comandi disattivati',limited:'Troppi tentativi. Attendi 5 minuti.',invalid_pin:'PIN errato',native_code:'Usa il pannello nativo per il codice della centrale',service:'Errore della centrale. Verifica lo stato.'};

function frameReport15(rows,esc){
 if(!rows?.length)return '';
 const names={23:'Rete telefonica',32:'Stato centrale',33:'Informazioni centrale',38:'Risposta radio',39:'Stato periferica'};
 const states={absent:'Assente',empty:'Vuoto',invalid:'Formato inatteso',null:'Nullo'};
 const display=x=>x.state==='present'?(x.value!==undefined?esc(x.value):esc(x.size)+' byte'+(x.dp===33?' UTF-8':'')):states[x.state]||'Non disponibile';
 const describe=(r,i)=>{
  if(r.dp!==38||r.scope!=='detail')return String(i);
  const fields=['operazione','gruppo','numero RF','tipo','attributo','collegamento','stato','batteria','lunghezza nome'];
  return i+' ('+(fields[i]||'nome')+')'
 };
 return `<section class="box"><h3>Analisi della risposta LAN</h3>
 ${rows.map(r=>{
   const note=({baseline:'riferimento',presence:'disponibilità cambiata',same:'invariato',unknown:'non confrontabile',changed:'variato'})[r.result]||'';
   const scope=r.scope==='list'?' · intero elenco ricevuto':r.scope==='detail'?' · dettaglio RF':'';
   const delta=r.length_delta?' · lunghezza '+(r.length_delta>0?'+':'')+esc(r.length_delta)+' byte':'';
   const offsets=r.count?`<br>Posizioni diverse (${esc(r.count)}) · ${esc(r.offsets.map(i=>describe(r,i)).join(', '))}${r.count>r.offsets.length?' …':''}`:'';
   return `<p><b>DP ${esc(r.dp)} · ${names[r.dp]||'Altro'}</b>${scope}<br>${r.previous?display(r.previous)+' → ':''}<strong>${display(r)}</strong> · ${note}${delta}${offsets}</p>`
 }).join('')}
 <small>Posizioni da zero, fino a 24 per campo. Il confronto riguarda i byte comuni. Il DP 38 è decodificato da Base64. Un cambio di lunghezza può spostare i dati.</small></section>`
}
function probeHTML14(data,escape){
 if(!data?.values)return '';
 const keys={status:'Stato',link:'Collegamento',battery:'Batteria',attribute:'Attributo'};
 const labels={status:['Normale','Allarme','Guasto','Altro'],link:['Attivo','Disattivato'],battery:['Normale','Avviso']};
 const value=(k,v)=>v===255?'Non riportato':escape(labels[k]?.[v]??v);
 const time=t=>escape(new Date(t).toLocaleString('it-IT'));
 const when=(data.before_time?time(data.before_time)+' → ':'')+time(data.time);
 return `<div class="box"><strong>DP 38 · RF #${escape(data.serial)}</strong><p>${when}</p>
 ${Object.entries(keys).map(([k,title])=>{
   const diff=data.changes?.find(d=>d.field===k);
   const comparison=diff?({same:'invariato',changed:'variato',unknown:'non confrontabile'})[diff.result]:'riferimento';
   return `<div>${title} · ${diff?value(k,diff.before)+' → ':''}<strong>${value(k,data.values[k])}</strong> · ${comparison}</div>`
 }).join('')}
 ${frameReport15(data.frames,escape)}
 <p>Lo stato radio non indica necessariamente se la porta è aperta o chiusa.</p></div>`
}
class SmartCard extends HTMLElement {
  static getStubConfig(){return {title:'Security Smart'}}
  getCardSize(){return 5}
  constructor(){
    super();this.attachShadow({mode:'open'});this.opts={};
    this.shadowRoot.addEventListener('click',e=>this.clickKey(e.target.closest('button')?.dataset.k));
    this.shadowRoot.addEventListener('keydown',e=>{if(e.key==='Escape')this.cancel()});
  }
  setConfig(config){this.opts=config;if(config.read_only)this.cancel();this.render()}
  set hass(h){
    const changed=this.h?.user?.id!==h.user?.id||this.h?.connection!==h.connection;
    this.h=h;
    if(changed){this.info=null;this.cancel();this.load()}
    this.render();
  }
  connectedCallback(){clearInterval(this.rfTimer);this.rfTimer=setInterval(()=>{
    if((this.open||this.info?.lan_watch?.active)&&!this.mode&&!this.sending&&!this.pending&&!document.hidden&&this.h?.user?.is_admin)this.load(true)
  },10000);if(this.h)this.load()}
  disconnectedCallback(){clearInterval(this.rfTimer);this.ticket={};this.info=null;clearTimeout(this.timer);clearTimeout(this.wait);this.mode=null;this.pending=null;this.shadowRoot.innerHTML='';this.last=null}
  async load(quiet=false){
    if(!this.h?.user?.is_admin){this.note='Riservato agli amministratori';this.render();return}
    const ticket=this.ticket={};
    try{
      const data=await this.h.callWS({type:'security_smart/info'});
      if(ticket!==this.ticket)return;
      if(quiet&&(this.mode||this.sending||this.pending))return;
      this.info=data;if(!quiet)this.note='';
    }catch{if(ticket!==this.ticket||quiet)return;this.info=null;this.note='Configura Security Smart 0.16.0 in Home Assistant'}
    this.render();
  }
  cancel(){clearTimeout(this.timer);this.mode=null;this.note='';this.render()}
  clickKey(k){
    if(!k||this.sending)return;
    if(k==='refresh'){this.cancel();this.load();return}
    if(k==='cancel'){this.cancel();return}
    if(k==='zones'){this.open=!this.open;if(this.open)this.load();this.render();return}
    this.profileChoice = k.startsWith('profile:')?this.info?.profiles?.[Number(k.slice(8))]:this.mode?this.profileChoice:null;
    if(k.startsWith('profile:')&&this.profileChoice)k=this.profileChoice.mode;
    if(Object.hasOwn(names,k)){
      if(this.opts.read_only||!this.info?.enabled)return;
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
    if(this.opts.read_only||!this.info?.enabled||!this.mode||(this.pending&&this.mode!=='disarm')||!/^\d{6,12}$/.test(input.value)){input.reportValidity();return}
    clearTimeout(this.wait);this.pending=null;
    const mode=this.mode, panel=this.info.panel, expected=this.expected;
    const request={type:'security_smart/command',mode,panel,expected,pin:input.value};
    if(this.profileChoice){request.profile=this.profileChoice.name;request.revision=this.info.revision}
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
  static probeHTML(data){return probeHTML14(data,safe)}
  lanSummary(w){
    const e=w.events?.find(x=>x.source==='rx'||x.rows.some(r=>r.result==='changed'||r.result==='new'));
    return `<div class="box"><strong>Monitor LAN · ${w.error?'Errore':w.active?'In ascolto':'Terminato'}</strong>
      <p>${safe(w.samples)} messaggi · ${e?safe(new Date(e.time).toLocaleTimeString('it-IT'))+' · '+(e.source==='rx'?'Ricezione':'Lettura')+' · DP '+safe(e.rows.map(r=>r.dp).join(', ')):'Nessuna variazione rilevata'}</p></div>`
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
    const compact=this.opts.compact===true;
    const fire=cfg?.devices.filter(id=>['smoke','carbon_monoxide','gas','heat'].includes(all[id]?.attributes.device_class)&&all[id]?.state==='on')||[];
    const extras=(cfg?.profiles||[]).map((p,i)=>{
      if(!modes.includes(p.mode))return '';
      const closed=p.checks.every(id=>all[id]?.state==='off');
      return btn('profile:'+i,p.name+' · '+names[p.mode]+(p.enabled?' · '+p.time:'')+(closed?'':' · verifica sensori'),!!(this.sending||this.pending||!closed));
    }).join('');
    const armed=state.startsWith('armed_');
    const tone=state==='triggered'?'danger':armed?'armed':state==='disarmed'?'idle':'fault';
    const title=armed?'Inserito · '+(states[state]||'Altra modalità'):states[state]||'Stato sconosciuto';
    const symbol=armed?'M8 12l3 3 6-7':state==='disarmed'?'M9 12h6':'M12 7v5m0 4v.2';
    const html=`<style>
    :host{display:block;color:var(--primary-text-color,#17314a);font:14px system-ui}
    ha-card{display:block;padding:16px;border-radius:18px;background:var(--card-background-color,#fff)}
    .row{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
    .hero{border-radius:14px;padding:16px;color:white;background:#10364c;margin:12px 0;border-left:5px solid #53dbc0}
    .danger{background:#942137;border-color:#ffc1bf}.fault{background:#5b4520;border-color:#fac667}
    b{font-size:16px}strong{font-size:25px;display:block;margin:4px 0}small{opacity:.86}
    button,input{font:inherit;color:inherit;border:1px solid var(--divider-color,#d2dde4);border-radius:12px;background:transparent;padding:10px;min-height:44px;cursor:pointer}
    button[data-k^="profile:"]{border:1px solid #4fe4cd70;background:#4fe4cd12}button:disabled{opacity:.45}button[data-k=send]{background:#086058;color:white}
    .keys{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;max-width:290px;margin:12px auto}
    .keys button{font-size:18px}input{width:100%;box-sizing:border-box;text-align:center;letter-spacing:5px;margin-top:8px}
    p{overflow-wrap:anywhere;line-height:1.45}button:active{background:#90cfc655}footer{margin-top:14px}
    *{box-sizing:border-box}
    ha-card{background:radial-gradient(ellipse at 12% 9%,#193345,transparent 58%),linear-gradient(145deg,#111e30,#0b1421);color:#f2f7ff;border:1px solid #33475b;border-radius:22px}
    .hero{background:#ffffff08;border-left-color:#4fe4cd}.hero.danger,.fire{background:#87223b;border-color:#ffadb9}.hero.fault{background:#593f22}
    button{border-color:#ffffff30;flex:1 1 auto}button[data-k=refresh],button[data-k=zones]{flex:none;font-size:12px}
    button[data-k=away],button[data-k=send]{background:#4fe4cd;color:#072739;font-weight:650}
    .fire{padding:10px;border-radius:12px}input{border-color:#74c6ff}input::placeholder{color:#a1b6ca}
    .compact{padding:11px}.compact .hero{margin:8px 0;padding:9px}.compact strong{font-size:20px}.compact footer{margin-top:7px}
    [role=status]:empty{display:none}strong{font-variant-numeric:tabular-nums}
    .signal{display:flex;align-items:center;gap:16px;margin:12px 0 18px;padding:20px;border-radius:16px;--accent:#ffc57c;background:linear-gradient(115deg,color-mix(in srgb,var(--accent) 12%,transparent),#ffffff04);border:1px solid color-mix(in srgb,var(--accent) 30%,transparent)}
    .signal.armed{--accent:#58ecd1}.signal.idle{--accent:#a9cbff}.signal.danger{--accent:#ffadb9;background:#72192c}
    .signal svg{width:clamp(38px,6vw,68px);color:var(--accent);flex:none}.signal strong{font-size:clamp(22px,3vw,34px);line-height:1.15;color:var(--accent)}
    .signal div{min-width:0;overflow-wrap:anywhere}.signal small{font-size:13px}
    .keys button{min-height:50px;font-weight:600}button[data-k=disarm]{background:#e2ecfc;color:#10243a;font-weight:700;min-height:48px}
    @media(max-width:500px){.signal{padding:14px 10px;gap:10px}}
    </style><ha-card class="${compact?'compact':''}"><div class="row"><b>${safe(this.opts.title||'Security Smart')}</b>${!this.mode?btn('refresh','Aggiorna',this.sending):''}</div>
    ${cfg?`<div class="signal ${tone}" role="${tone==='danger'?'alert':'status'}">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 3 5v6q0 7 9 11 9-4 9-11V5Z"/><path d="${symbol}"/></svg>
    <div><small>${safe(panel?.attributes.friendly_name||cfg.panel)}</small><strong>${safe(title)}</strong>
    <small>${safe((tone==='fault'?'Verifica lo stato della centrale':tone==='danger'?'Allarme segnalato dalla centrale':controls?'Comandi protetti da PIN':'Sola lettura'))}</small></div></div>
    ${fire.length?'<p class="fire" role="alert">Rilevazione attiva · '+fire.map(id=>safe(all[id].attributes.friendly_name||id)).join(', ')+'</p>':''}
    ${this.mode?`<b>Conferma · ${safe(this.profileChoice?.name||names[this.mode])}</b><input type="password" aria-label="PIN Security Smart" inputmode="numeric" required pattern="[0-9]{6,12}" maxlength="12" autocomplete="off" placeholder="PIN"><div class="keys">${[1,2,3,4,5,6,7,8,9].map(n=>btn(n,n)).join('')}${btn('back','⌫')}${btn(0,0)}${btn('cancel','Esci')}</div><div class="row">${btn('cancel','Annulla')}${btn('send','Conferma')}</div>`:
    controls?`<div class="row">${modes.map(m=>btn(m,names[m],!!(this.sending||(this.pending&&m!=='disarm')||blocked(m).length))).join('')}</div>${modes.map(m=>blocked(m).length?`<p>${names[m]} · controlla ${blocked(m).map(id=>safe(all[id]?.attributes.friendly_name||id)).join(', ')}</p>`:'').join('')}`:'<small>Sola lettura</small>'}
    ${controls&&!this.mode&&extras&&this.opts.show_profiles!==false?`<div class="row" style="margin-top:10px">${extras}</div>`:''}
    ${!this.mode&&this.opts.show_zones!==false?`<footer class="row"><small>Memoria RF · ${zone?'zona '+safe(zone):'nessuna zona'}</small>${btn('zones',this.open?'Chiudi zone':'Zone RF')}</footer>
    ${this.open?Object.entries(cfg.zones).map(([z,n])=>`<p>${safe(z)} · ${safe(n)}</p>`).join('')||'<p>Nessuna zona configurata</p>':''}`:''}`:''}
    ${cfg?.last_rf&&!this.mode&&this.opts.show_zones!==false?`<p><b>Ultimo evento RF registrato · Zona ${safe(cfg.last_rf.zone)}</b> ${safe(cfg.last_rf.name)}<br><small>${safe(new Date(cfg.last_rf.time).toLocaleString('it-IT'))}${cfg.last_rf.mode?' · '+safe(states[cfg.last_rf.mode]||cfg.last_rf.mode):''}${cfg.last_rf.since_arm!=null?' · '+safe(cfg.last_rf.since_arm)+' s dopo il cambio di modalità':''}</small></p>`:''}
    ${cfg&&this.open&&!this.mode&&this.opts.show_zones!==false&&cfg.inventory?.length?`<h3>Inventario radio · ${cfg.inventory.length}</h3>${cfg.inventory.map(x=>{
      const local=x.local||{}, contact=local.contact, state=contact&&all[contact]?.state;
      const name=x.group===3?'Tag RFID':x.group===1?({remote:'Telecomando',rfid:'Tag RFID'}[local.identity]||'Telecomando / RFID da verificare'):({0:'Volumetrico',1:'Magnetico',10:'Possibile campanello'}[x.kind]||'Rilevatore');
      const fields={status:['Normale','Allarme','Guasto','Altro'],battery:['Normale','Avviso'],link:['Attivo','Disattivato']};
      const events=(x.changes||[]).map(e=>`<br>${new Date(e.time).toLocaleString('it-IT')} · ${({status:'Stato',battery:'Batteria',link:'Collegamento'})[e.key]} · ${fields[e.key][e.before]} → ${fields[e.key][e.after]}`).join('');
      return `<p><b>${name} #${x.serial}</b> <small>Cat. ${x.group} · Tipo ${x.kind}</small> · ${safe([local.label||x.name,local.area].filter(Boolean).join(' · '))}${x.group===0&&x.kind===1?`<br><strong>${contact&&['on','off'].includes(state)?'Contatto · '+(state==='on'?'Aperto':'Chiuso'):'Posizione sconosciuta'}</strong>${contact?' · '+safe(all[contact]?.attributes.friendly_name||contact):''}`:''}<br><small>Ultima lettura RF · ${x.time?new Date(x.time).toLocaleString('it-IT'):'—'} · ${fields.status[x.status]||'Stato non riportato'}${events}</small></p>`
    }).join('')}`:''}
    ${this.opts.diagnostics!==false&&cfg?.lan_probe&&!this.mode?`<details><summary>Diagnostica LAN · ultima lettura RF #${safe(cfg.lan_probe.serial)}</summary>${probeHTML14(cfg.lan_probe,safe)}</details>`:''}
    ${this.opts.diagnostics!==false&&cfg?.lan_watch?.started && !this.mode ? this.lanSummary(cfg.lan_watch) : ''}
    <p role="status">${safe(this.note)}</p></ha-card>`;
    if(this.last!==html){this.last=html;this.shadowRoot.innerHTML=html}
  }
}
if(!customElements.get('security-smart-console'))customElements.define('security-smart-console',class extends SmartCard {});
if(!customElements.get('security-smart-card'))customElements.define('security-smart-card',SmartCard);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='security-smart-card'))window.customCards.push({type:'security-smart-card',name:'Security Smart',description:'Centrale G30, profili e zone RF'});
}

{
const esc=v=>String(v??'').replace(/[<>&"']/g,t=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[t]));
const labels={armed_away:'Totale',armed_home:'Parziale',armed_night:'Notte',disarmed:'Disinserito',arming:'Inserimento',pending:'In attesa',triggered:'Allarme in corso',unavailable:'Non disponibile',unknown:'Sconosciuto',idle:'In attesa',on:'Attivo',off:'Inattivo'};
const fireClasses=['smoke','carbon_monoxide','gas','heat'];
const missing=s=>!s||['unknown','unavailable'].includes(s.state);
const css=`
#sensors select{display:block;width:100%}#sensors label{min-width:0}#sensors small{overflow-wrap:anywhere}#sForm:not(:empty){border:1px solid var(--line);padding:16px;margin:12px 0;border-radius:12px}#sStatus{color:var(--mint)}
:host{display:block;height:100%;overflow:auto;background:#0a1320;color:#f2f7ff;font:14px/1.45 var(--primary-font-family,system-ui);--muted:#a1b6ca;--mint:#4fe4cd;--sky:#74c6ff;--line:#ffffff1a;--amber:#ffb77c}
*{box-sizing:border-box}main{max-width:1220px;margin:auto;padding:clamp(12px,3vw,34px)}
header,.line,nav{display:flex;align-items:center;gap:8px;flex-wrap:wrap}header,.line{justify-content:space-between}
header{margin-bottom:20px}header b{font-size:18px}button,a,input,select{border:1px solid var(--line);border-radius:12px;padding:10px 14px;color:inherit;background:#132438;font:inherit;min-height:44px;cursor:pointer;text-decoration:none}
button:hover,a:hover{border-color:var(--sky)}button:focus-visible,input:focus-visible{outline:2px solid var(--sky)}
button[aria-pressed=true],button.save{background:var(--mint);color:#092139;font-weight:650}button:disabled{opacity:.55}
security-smart-console{min-width:0}#memory{grid-column:1/-1}#overview{min-width:0;display:grid;align-content:start;gap:10px}#overview article{padding:14px 18px}#overview p{margin:4px 0;overflow-wrap:anywhere}#overview b{margin:0}nav[aria-label="Strumenti tecnici"] button[data-act]{flex:0 1 auto;font-size:13px;background:transparent;color:var(--muted)}#memory[hidden]{display:none}.hero,.grid,.metrics{display:grid;gap:13px}.hero{grid-template-columns:1.1fr 1fr}.grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr))}
.metrics{grid-template-columns:repeat(3,1fr);margin:16px 0}.metrics button{text-align:left;padding:14px;background:#102033}
.metrics strong{display:block;font-size:25px;font-variant-numeric:tabular-nums}article,.box{background:linear-gradient(130deg,#14263a,#101c2c);border-radius:18px;border:1px solid var(--line);padding:17px;overflow-wrap:anywhere;min-width:0}
article b{display:block;margin:4px 0;font-size:16px}.warm,.warn strong{color:var(--amber)}.alert strong,.red{color:#ff97a8}.alert{border-color:#cd6077}.warn{border-color:#906443}
strong{color:var(--mint)}small,.muted,time{color:var(--muted);font-size:13px}small{display:block}h1{font-size:23px;margin:6px 0}h2{font-size:18px;margin:18px 0 12px}
nav{margin:14px 0}nav button{flex:1 0 auto}p{margin:7px 0 14px}.line{padding:10px 0;border-bottom:1px solid var(--line)}
.line span{flex:1 1 140px}.line:last-child{border:0}.fields{display:grid;gap:9px;grid-template-columns:85px 1fr auto;margin-bottom:8px}
input{width:100%;min-width:0;background:#091828}#notice{color:var(--amber)}#notice:empty{display:none}
.pick,summary{display:flex;align-items:center;gap:8px;cursor:pointer;padding:9px 0}.pick input,.days input{width:18px;min-height:18px;accent-color:var(--mint)}select{max-width:100%}.days{display:flex;gap:4px;flex-wrap:wrap;margin:10px 0}.days label{position:relative;cursor:pointer}.days input{position:absolute;opacity:0}.days span{display:block;padding:7px;border-radius:8px;background:#0a1320}.days input:checked+span{background:var(--mint);color:#082434}.days input:focus-visible+span{outline:2px solid white}.profile input[type=time]{width:auto;color-scheme:dark}#live{max-width:720px;margin:auto}#plan .grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr))}summary{color:var(--sky)}
@media(max-width:740px){.hero{grid-template-columns:1fr}.metrics{gap:5px}.metrics button{padding:8px;font-size:12px}nav button{padding:8px 11px}header b{font-size:15px}.fields{grid-template-columns:66px 1fr auto}}
`;
class SecuritySmart extends HTMLElement{
 lanForm(){
  const box=this.el('lan');
  box.hidden=this.tab!=='LAN G30';
  if(box.hidden||this.lanReady)return;
  this.lanReady=true;
  this.watchActive=true;
  box.innerHTML=`<article><h2>Confronto LAN e Tuya</h2>
  <p>Lettura manuale a centrale disinserita. Chiave gestita da Home Assistant. Nessuna modifica alla G30.</p>
  <div class="line"><label>IPv4 della centrale <input id="lanHost" autocomplete="off" maxlength="15" placeholder="Indirizzo privato"></label>
  <label>Protocollo <select id="lanVersion"><option value="auto">Automatico</option><option>3.3</option><option>3.4</option><option>3.5</option></select></label>
  <button class="save" data-act="lan-read">Leggi stato LAN</button></div>
  <div class="line"><label>IPv4 del router <input id="lanRouter" autocomplete="off" maxlength="15" placeholder="Indirizzo privato"></label>
  <button data-act="lan-test">Diagnostica da Core</button></div><div id="netReport"></div>
  <p role="status" id="lanNote"></p></article><article><h2>Confronto sensore · DP 38</h2><p>Analisi dei DP 32, 33, 38 e 39 con la rete telefonica (DP 23) come riferimento separato. Nessun contenuto privato del DP 33 viene mostrato.</p>
  <p>Tuya 3.5 · Centrale disinserita. Ferma il monitor prima della prova. Indica sopra l’IPv4 della centrale e seleziona un rilevatore già censito.</p>
  <div class="line"><label>Rilevatore <select id="probeSensor"></select></label>
  <button data-act="probe-refresh">Aggiorna elenco locale</button></div>
  <p>Registra il riferimento, muovi la porta e confronta entro 10 minuti. Per RF #0 viene richiesto l’elenco dei rilevatori.</p>
  <div class="line"><button class="save" data-act="probe-before">1 · Leggi riferimento</button>
  <button data-act="probe-after">2 · Confronta</button></div>
  <p id="probeNote" role="status"></p><div id="probeResult"></div></article>
  <article><h2>Monitor radio LAN</h2>
  <p>Ascolto per 10 minuti con lettura ogni 30 secondi. Seleziona un protocollo esplicito sopra. Le altre letture manuali restano sospese durante la sessione.</p>
  <div class="line"><button class="save" data-act="watch-start">Avvia ascolto</button><button data-act="watch-stop">Ferma</button></div>
  <p id="watchState" role="status"></p><div id="watchEvents"></div></article><div id="lanResult"></div>`;
  if(this.h?.user?.is_admin)this.probeList();
 }
 async probeList(){
  const note=this.el('probeNote'),select=this.el('probeSensor');
  try{
   const data=await this.h.callWS({type:'security_smart/info'});
   const rows=data.inventory.filter(x=>x.group===0).map(x=>[String(x.serial),
     'RF #'+x.serial+' · '+(x.local?.label||x.name||({0:'Volumetrico',1:'Magnetico',10:'Campanello'}[x.kind]||'Rilevatore'))]);
   select.innerHTML=this.options([['','Seleziona'],...rows],select.value||'');
   note.textContent=rows.length?'':'Inventario vuoto. Apri Radio G30 per leggere i rilevatori.';
  }catch{note.textContent='Elenco non disponibile.'}
 }
 async probeLan(step){
  if(this.probing)return;
  const note=this.el('probeNote'),box=this.el('probeResult'),id=this.el('probeSensor').value;
  const address=this.el('lanHost').value.trim(),serial=Number(id);
  if(!id||!address){note.textContent='Seleziona un rilevatore e inserisci l’indirizzo della centrale.';return}
  if(this.h.states[this.cfg.panel]?.state!=='disarmed'){note.textContent='Centrale non disinserita.';return}
  if(!confirm('Inviare una richiesta di lettura DP 38 via LAN 3.5 per RF #'+serial+' a '+address+'?'))return;
  this.probing=true;note.textContent='Attendo una risposta compatibile…';box.innerHTML='';
  try{
   const data=await this.h.callWS({type:'security_smart/lan_probe',panel:this.cfg.panel,address,serial,step});
   if(data.outcome!=='received'){
    note.textContent=({timeout:'Nessuna risposta DP 38 valida entro il tempo previsto.',unmatched:'Ricevuto un pacchetto diverso o non decodificabile.',rejected:'Richiesta rifiutata.'})[data.outcome]||'Connessione o stato non disponibile.';return
   }
   note.textContent=step==='before'?'Riferimento acquisito. Attendi almeno 3 secondi prima di confrontare.':'Confronto completato.';
   box.innerHTML=customElements.get('security-smart-console')?.probeHTML?.(data)??'Aggiorna anche la card e ricarica la pagina.';
   this.card.load?.();
  }catch(e){note.textContent=({busy:'Monitor attivo o lettura recente. Ferma il monitor e attendi qualche secondo.',baseline:'Ripeti il riferimento per questo sensore e indirizzo.',state:'Centrale non disinserita.',address:'IPv4 privato non valido.'})[e.code]||'Verifica DP 38 non riuscita.'}
  finally{this.probing=false}
 }
 async watchLan(action){
  if((this.watching&&action==="get")||!this.h?.user?.is_admin||this.tab!=='LAN G30')return;
  const note=this.el('watchState'),req={type:'security_smart/lan_watch',action,panel:this.cfg.panel};
  if(action==='start'){
   req.address=this.el('lanHost').value.trim();req.version=this.el('lanVersion').value;
   if(!req.address||req.version==='auto'){note.textContent='Inserisci IPv4 e scegli il protocollo, ad esempio 3.5.';return}
  }
  const ticket=this.watching={};
  try{
   const w=await this.h.callWS(req);
   if(ticket!==this.watching)return;
   this.watchActive=w.active;
   if(!w.started){note.textContent='Nessuna sessione';return}
   note.textContent=(w.error?'Connessione interrotta':w.active?'In ascolto':'Terminato')+' · '+w.samples+' messaggi · avvio '+new Date(w.started).toLocaleTimeString('it-IT');
   const events=w.events.map(e=>{
    const time=new Date(e.time).toLocaleTimeString('it-IT');
    const changes=e.rows.map(r=>{
     const cache=r.equal==null?'senza confronto':r.equal?'cache uguale':'cache diversa';
     const label=({first:'base',new:'nuovo',same:'ripetuto',changed:'variato'})[r.result];
     return `<div>DP ${esc(r.dp)} · ${esc(r.name||'Altro')}${r.format?' · '+esc(r.format):''} · <strong>${esc(r.value??'—')}</strong> · ${esc(label)} · ${cache}</div>`
    }).join('');
    return `<div class="box"><strong>${esc(time)} · ${e.source==='rx'?'Ricezione senza richiesta di stato':'Lettura richiesta'}</strong>${changes}</div>`
   }).join('');
   if(events!==this.watchHTML){this.el('watchEvents').innerHTML=events;this.watchHTML=events}
  }catch(e){note.textContent=e.code==='busy'?'Operazione in corso, riprova fra poco.':'Monitor non disponibile. Verifica centrale disinserita, indirizzo e connessione.'}
  finally{if(ticket===this.watching)this.watching=false}
 }
 async readLan(button){
  if(this.lanBusy)return;
  const note=this.el('lanNote'),result=this.el('lanResult');
  const address=this.el('lanHost').value.trim(),version=this.el('lanVersion').value;
  if(this.h.states[this.cfg.panel]?.state!=='disarmed'){note.textContent='Centrale non disinserita';return}
  const test=button.dataset.act==='lan-test',router=this.el('lanRouter').value.trim();
  if(test&&(!router||!address)){note.textContent='Inserisci entrambi gli indirizzi';return}
  if(test?!confirm('Verificare da Core il ping di '+router+' e '+address+' e TCP 6668 sulla centrale?'):!confirm('Leggere lo stato della G30 a '+address+'? La modalità automatica prova fino a tre versioni del protocollo.'))return;
  if(test)this.el('netReport').innerHTML='';
  this.lanBusy=true;button.disabled=true;note.textContent='Lettura in corso…';result.innerHTML='';
  try{
   const data=await this.h.callWS({type:'security_smart/lan',panel:this.cfg.panel,address,version,...(test?{router}:{})});
   if(test){
    note.textContent='Diagnostica terminata · '+new Date().toLocaleTimeString('it-IT');
    this.el('netReport').innerHTML=this.networkRows(data);return
   }
   if(data.errors){
    const labels={network:'Connessione fallita',timeout:'Timeout',offline:'Non raggiungibile',key_version:'Verificare chiave o versione',protocol:'Risposta Tuya non interpretabile',invalid:'Nessun DP valido'};
    note.textContent=Object.entries(data.errors).map(([v,e])=>v+' · '+labels[e]).join(' | ');return
   }
   note.textContent=address+' · Protocollo '+data.version+' · '+data.count+' DP ricevuti · '+new Date(data.time).toLocaleString('it-IT');
   this.el('lanVersion').value=data.version;
   result.innerHTML=this.lanRows(data.rows);
  }catch(e){
   note.textContent=({state:'Serve la centrale disinserita',offline:'G30 non disponibile tramite Tuya',address:'Inserisci un indirizzo IPv4 privato',busy:'Attendi qualche secondo',key_missing:'Chiave locale non disponibile nel dispositivo Tuya',no_data:'Nessuna risposta DP valida. Verifica indirizzo, rete, chiave e protocollo.'})[e.code]||'Lettura non riuscita';
  }finally{this.lanBusy=false;button.disabled=false}
 }
 networkRows(data){
  const labels={ok:'Risposta',silent:'Nessuna risposta',unavailable:'Ping non disponibile',open:'Connesso',timeout:'Timeout',refused:'Connessione rifiutata',network:'Errore di rete'};
  return `<div class="box"><h2>Home Assistant Core</h2>${data.checks.map(r=>`<p>${esc(r.target)} · ICMP ${labels[r.icmp]} · Sorgente ${esc(r.source||'sconosciuta')}</p>`).join('')}<b>G30 TCP 6668 · ${labels[data.tcp]}</b><p>Un ping senza risposta può dipendere da un filtro. Il test TCP non invia comandi Tuya.</p></div>`
 }
 lanRows(rows){
  const labels={first:'Prima lettura',same:'Invariato',changed:'Variato',new:'Comparso',missing:'Scomparso',absent:'Assente'};
  return `<div class="box"><p>Confronto con la lettura LAN precedente sullo stesso indirizzo e protocollo. La cache Tuya può essere in ritardo o usare codifiche diverse.</p>
  ${rows.map(r=>`<div class="line"><b>DP ${esc(r.dp)} · ${esc(r.name||'Altro')}</b><span>${esc(r.value??'—')} · ${labels[r.result]}</span><small>Cache Tuya · ${r.equal==null?'non confrontabile':r.equal?'uguale':'diversa'}</small></div>`).join('')}</div>`
 }
 canReadRadio(){
  return !!this.inventory?.supported&&this.h.states[this.cfg.panel]?.state==='disarmed'
 }
 syncRadioButtons(){
  const blocked=!this.canReadRadio();
  for(const button of this.el('radio').querySelectorAll?.('[data-rf-read]')||[]){
   if(button.disabled!==blocked)button.disabled=blocked
  }
 }
 async radio(op='view',serial=0){
  if(this.reading||!this.h?.user?.is_admin)return;
  if(op!=='view'&&!this.canReadRadio())return;
  const box=this.el('radio');
  this.reading=true;
  const previous=this.inventory;
  box.innerHTML='<p role="status">Lettura DP 38 in corso…</p>';
  try{
   this.inventory=await this.h.callWS({type:'security_smart/radio',panel:this.cfg.panel,op,serial,group:this.rfGroup||0});
   this.radioText=({view:'Memoria locale · nessuna richiesta alla centrale',received:'Nuova risposta compatibile ricevuta',partial:'Elenco parziale · controlla i singoli numeri',rejected:'Richiesta non accettata da Tuya',unchanged:'Nessuna variazione della risposta in 12 secondi. Il dato precedente rimane in memoria.',unknown:'Dato non riconosciuto o risposta incompleta'})[this.inventory.outcome];
  }catch(e){
   this.inventory=previous;
   this.radioText=({state:'Serve la centrale online e disinserita',busy:'Attendi qualche secondo',unsupported:'DP 38 non interrogabile con questo collegamento',offline:'Tuya non disponibile'})[e.code]||'Lettura non riuscita';
  }finally{this.reading=false;this.drawRadio()}
 }
 archiveHTML(m){
  if(this.rfGroup||!m)return '';
  const pending=m.pending,archive=m.archive||[];
  return `<article><h2>Sincronizzazione locale</h2>
  <p>Leggi il conteggio e poi l’elenco entro 2 minuti. Solo una risposta completa permette di archiviare le schede assenti. La centrale non viene modificata.</p>
  ${pending?`<p>Assenti dall’elenco · RF ${esc(pending.ids.join(', '))}</p><button data-act="archive-local">Archivia ${pending.ids.length} schede</button>`:''}
  <details><summary>Archivio locale · ${archive.length}</summary>${archive.map(({id,time,item:x})=>
    `<p>RF #${esc(x.serial)} · ${esc(x.local?.label||x.name||'Rilevatore')} · ${esc(new Date(time).toLocaleString('it-IT'))}
    ${m.items.some(i=>i.serial===x.serial)?'Numero già in uso':`<button data-act="restore-local" data-id="${esc(id)}">Ripristina scheda</button>`}</p>`).join('')}</details></article>`
 }
 async archiveLocal(b){
  if(this.reading||this.rfGroup)return;
  const restore=b.dataset.act==='restore-local',pending=this.inventory?.pending;
  const token=restore?b.dataset.id:pending?.token;
  if(!token||!confirm((restore?'Ripristinare la scheda locale?':'Archiviare le schede RF '+pending.ids.join(', ')+'?')+' La centrale resta invariata.'))return;
  this.reading=true;
  try{
   await this.h.callWS({type:'security_smart/archive',panel:this.cfg.panel,action:restore?'restore':'archive',token});
  }catch{this.radioText='Operazione non eseguita. Verifica gli ID e ripeti conteggio ed elenco.';this.drawRadio();return}
  finally{this.reading=false}
  this.card?.load?.();this.lanReady=false;return this.radio()
 }
 drawRadio(){
  const m=this.inventory;
  const box=this.el('radio');
  const disabled=!this.canReadRadio()?'disabled':'';
  const display=(v,map)=>v===255?'Non riportato':(map[v]||'Codice '+v);
  const remote=!!this.rfGroup, tag=this.rfGroup===3;
  const contacts=(this.data.devices||this.cfg.devices).filter(id=>id.startsWith('binary_sensor.')&&['door','window','opening','garage_door'].includes(this.h.states[id]?.attributes.device_class)).map(id=>[id,this.h.states[id].attributes.friendly_name||id]);
  const kind=x=>tag?'Tag RFID':remote?({remote:'Telecomando',rfid:'Tag RFID'}[x.local?.identity]||'Telecomando / RFID da verificare'):display(x.kind,{0:'Movimento PIR',1:'Contatto porta/finestra',2:'Fumo',3:'Gas',4:'Monossido',10:'Possibile campanello'});
  const title={count:'Conteggio',list:'Elenco',detail:'Dettaglio'};
  box.innerHTML=`<div class="box"><div class="line"><b>G30 · Inventario radio</b><button data-act="rf-view">Aggiorna cache</button></div>
  <div class="line"><button data-act="rf-group" data-group="0" aria-pressed="${!remote}">Rilevatori e campanello</button><button data-act="rf-group" data-group="1" aria-pressed="${this.rfGroup===1}">Telecomandi</button><button data-act="rf-group" data-group="3" aria-pressed="${tag}">RFID</button></div>
  <p class="muted">Solo interrogazioni di lettura alla centrale disinserita. Leggi prima il conteggio, poi l’elenco. Una scheda può essere preconfigurata. Numero periferica e zona di allarme possono differire.</p>
  <h2>${m?.count??'—'} schede dichiarate · ${m?.items.length??0} schede nella lista locale</h2><p>Ultime letture salvate, anche da sessioni precedenti. Verifica gli ID prima di assegnare i nomi. Il profilo parziale resta da verificare.</p>
  <div class="line"><button data-rf-read data-act="rf-count" ${disabled}>Leggi conteggio</button><button class="save" data-rf-read data-act="rf-list" ${disabled}>Leggi elenco</button></div>
  <div class="line"><input type="number" id="rfNum" aria-label="Numero periferica" min="1" max="255" step="1" placeholder="Numero periferica" style="width:185px"><button data-rf-read data-act="rf-detail" ${disabled}>Leggi dettaglio</button></div>
  <p class="warm" role="status">${esc(this.radioText)} ${m&&!m.supported?'Verifica disponibilità del DP 38 e del gestore Tuya.':''}</p></div>
  ${this.archiveHTML(m)}
  <div class="grid">${(m?.items||[]).map(x=>`<article><small>Periferica ${x.serial} · ${esc(x.source)} · ${new Date(x.time).toLocaleString('it-IT')}</small>
  <h2>${esc(x.local?.label||x.name||kind(x))}</h2>
  <small>Categoria ${this.rfGroup||0} · Tipo ${x.kind} · Attributo ${x.attribute} · Stato ${x.status} · Batteria ${x.battery} · Collegamento ${x.link} (255 = assente)</small>
  <p>Tipo · ${kind(x)}<br>Attributo zona · ${display(x.attribute,[])}<br>Stato · ${display(x.status,['Normale','Allarme','Guasto','Altro'])}<br>Batteria · ${display(x.battery,['Normale','Avviso'])}<br>Collegamento · ${display(x.link,['Attivo','Disattivato'])}</p>
  <p>${esc(x.local?.area)} ${esc(x.local?.contact)}</p>
  <details><summary>Modifica dati locali</summary>
  ${this.rfGroup===1?`<label>Identificazione locale<select class="rfIdentity">${this.options([['','Da verificare'],['remote','Telecomando'],['rfid','Tag RFID']],x.local?.identity||'')}</select></label>`:''}
  <label>Nome <input maxlength="60" class="rfName" value="${esc(x.local?.label)}"></label>
  <label>Ambiente <input maxlength="60" class="rfArea" value="${esc(x.local?.area)}"></label>
  ${!remote&&x.kind===1?`<label>Contatto della stessa porta <select class="rfContact" style="max-width:100%">${this.options([['','Nessuno'],...contacts],x.local?.contact||'')}</select></label>`:''}
  <button class="save" data-act="rf-save" data-serial="${x.serial}">Salva in Home Assistant</button></details>
  ${remote?'':`<button data-act="rf-draft" data-serial="${x.serial}">Prepara importazione locale</button><button data-act="identify" data-serial="${x.serial}">Identifica sensore</button>`}</article>`).join('')}</div>
  <h2>Diagnostica DP 38</h2><div class="box">${(m?.events||[]).map(e=>`<div class="line"><time>${new Date(e.time).toLocaleTimeString('it-IT')}</time><span>${title[e.op]} · ${esc(e.source)}</span><strong>${e.ids.length?'ID '+e.ids.join(', '):e.count}</strong></div>`).join('')||'Nessuna risposta valida osservata.'}</div>`;
 }

 async observe(op='view',extra={}){
  if(!this.cfg||!this.h?.user?.is_admin||this.writing||op==='view'&&this.polling)return;
  if(['start','clear'].includes(op)&&this.observed?.rows.length&&!confirm('Cancellare le osservazioni temporanee? Le zone salvate restano invariate.'))return;
  const token=this.polling={};
  if(op!=='view')this.writing=true;
  const status=this.el('learnStatus');
  try{
   const result=await this.h.callWS({type:'security_smart/monitor',op,panel:this.cfg.panel,session:this.observed?.session||'',...extra});
   if(this.polling!==token)return;
   this.observed=result;
   if(op==='associate'){
    this.clearDraft();
    this.request=null;await this.load();this.card.load?.();
  if(this.error||this.tab!=='Sensori')return;
    this.learnMessage='Associazione salvata. Puoi modificarla in Zone e Profili.';
   }else if(op!=='view')this.learnMessage='';
   status.textContent=this.learnMessage||'';
   this.drawLearn();
  }catch(e){
   if(this.polling!==token)return;
   this.learnMessage=({stale:'Sessione cambiata o evento scaduto. Ricarica le osservazioni.',unsafe:'Avvio consentito solo a centrale disinserita, senza altre sessioni.',exists:'Zona già presente. Usa Zone e Profili per modificarla.',invalid:'Controlla il nome e le periferiche. Ambiente e nome insieme possono occupare 60 caratteri.'})[e.code]||'Monitor non disponibile. Controlla la connessione e la versione.';
   status.textContent=this.learnMessage;
  }finally{if(this.polling===token)this.polling=null;if(op!=='view')this.writing=false}
 }
 clearDraft(){
  this.el('draft').innerHTML='';this.draft=null;this.dirty=false;
 }
 drawLearn(){
  const m=this.observed;if(!m)return;
  const running=m.status==='running',allowed=this.h.states[this.cfg.panel]?.state==='disarmed';
  const display=id=>esc(this.h.states[id]?.attributes.friendly_name||id);
  const title={idle:'Pronto',running:'In ascolto',stopped:'Fermato',expired:'Tempo terminato',interrupted:'Interrotto · centrale non disinserita'}[m.status];
  const clock=running?' · '+Math.floor(m.seconds/60)+':'+String(m.seconds%60).padStart(2,'0'):'';
  const labels={alarm_msg:'DP 26 · Allarme',notification_msg:'DP 101 · Notifica',sub_state:'Stato periferica',sub_class:'Classe',sub_type:'Tipo',zone_attribute:'Attributo zona'};
  const timed=this.data.plan?.profiles?.some(p=>p.enabled);
  const buttons=`<div class="line"><b>${title}${clock}</b><button class="save" data-act="${running?'stopLearn':'startLearn'}" ${!running&&!allowed?'disabled':''}>${running?'Ferma ascolto':'Avvia · 10 min'}</button>${!running&&m.rows.length?'<button data-act="clearLearn">Cancella osservazioni</button>':''}</div>`;
  const evidence=m.rows.filter(r=>r.zone&&!r.pending);
  const codes=[...new Set(evidence.map(r=>r.zone))];
  const guide=this.guide==null?'':`<article><b>Verifica sensore RF #${this.guide}</b>
  <p>1. Avvia un ascolto nuovo a centrale disinserita. 2. Prova un solo contatto o PIR due volte, a distanza di almeno 25 secondi. 3. Confronta le zone ripetute con la centrale.</p>
  <p>Zone osservate nella sessione · ${codes.map(z=>esc(z)+' × '+evidence.filter(r=>r.zone===z).length).join(', ')||'Nessuna'}</p>
  <small>Più messaggi possono provenire dalla stessa prova. Conferma la zona solo dopo la verifica fisica. Il numero RF può essere diverso.</small></article>`;
  this.el('learnControls').innerHTML=guide+buttons;
  const cards=Object.entries(m.values).map(([k,v])=>`<article><small>${labels[k]} · ${esc(k)}</small><b>${v==null?'Dato assente':esc(v)}</b></article>`).join('');
  const events=m.rows.map(r=>{
   const contact=r.key.startsWith('binary_sensor.');
   const matches=(r.matches||[]).map(display).join(', ');
   const detail=r.pending?'Confronto in corso…':r.ambiguous?'Coincidenza ambigua':r.partial?'Intervallo incompleto':matches?'Coincidenza temporale':'Nessuna apertura vicina';
   const z=r.zone;
   return `<article><small>${new Date(r.time).toLocaleTimeString('it-IT')} · ${contact?display(r.key):esc(r.key)}</small><b>${contact?(r.value==='on'?'Apertura':'Chiusura'):esc(r.value)}</b>${!contact&&r.before!=null?`<small>Prima · ${esc(r.before)}</small>`:''}
   ${z?`<div class="line"><strong>Zona ${esc(z)}</strong>${m.known[z]?esc(m.known[z]):`<button data-act="draft" data-seq="${r.seq}" ${r.pending?'disabled':''}>Associa</button>`}</div><p class="warm">${detail}${matches?' · '+matches:''}</p>`:!contact&&matches?`<small>Apertura vicina · ${matches} · da verificare</small>`:''}</article>`
  }).join('');
  const html=`<p class="muted">Ascolto passivo Tuya. Una segnalazione ripetuta non prova l’apertura di una porta. Il primo campione è il riferimento. Un valore già presente non identifica una nuova apertura. L’ascolto si interrompe se la centrale lascia lo stato disinserito.</p>
  ${timed?'<p class="warm">Sono configurati inserimenti automatici. L’ascolto non li sospende.</p>':''}
  <div class="box"><h2>Monitor DP · ${m.dps?.length||0} proprietà</h2>
  <p>${running?(m.listening?'Segnale Tuya collegato':'Solo campionamento')+(m.cache?' · cache disponibile':' · cache assente'):'Ascolto fermo'}</p>
  <div class="line"><b>${m.reports||0} aggiornamenti Tuya</b><b>${m.changes||0} variazioni DP</b><b>${m.repeats||0} segnalazioni senza variazione</b></div>
  <p class="muted" style="overflow-wrap:anywhere">${(m.dps||[]).map(esc).join(' · ')||'Avvia l’ascolto per rilevare le proprietà disponibili.'}</p>
  <small>Lo stesso messaggio può generare più righe. I dati grezzi vengono confrontati in memoria.</small></div>
  <h2>Contatti monitorati · ${m.contacts.length}</h2><p>${m.contacts.map(display).join(' · ')||'Seleziona contatti porta o finestra in Configura.'}</p>
  <h2>Valori della centrale</h2><div class="grid">${cards}</div>
  <h2>Osservazioni · ${m.rows.length}</h2><p class="muted">Cache ogni secondo e aggiornamenti Tuya quando disponibili. Aperture entro ±10 secondi, da verificare manualmente. Ultime 200 osservazioni, cancellate 30 minuti dopo la fine o al riavvio.</p>
  <div class="grid">${events||'Nessuna variazione osservata. Messaggi identici o brevi possono non essere rilevati.'}</div>`;
  if(this.learnHTML!==html){this.learnHTML=html;this.el('learnRows').innerHTML=html}
 }
 openDraft(seq){
  const m=this.observed,r=m?.rows.find(x=>x.seq===seq);
  if(!r?.zone||r.pending||m.known[r.zone])return;
  if(this.dirty&&!confirm('Sostituire la bozza corrente?'))return;
  this.draft={session:m.session,seq};this.dirty=true;
  const choices=domain=>(this.data.devices||this.cfg.devices).filter(id=>id.startsWith(domain+'.')).map(id=>[id,(this.h.states[id]?.attributes.friendly_name||id)+(r.matches.includes(id)?' · coincidenza':'')]);
  const box=this.el('draft');
  box.innerHTML=`<article><h2>Associa zona ${esc(r.zone)}</h2><p>Verifica il numero sul dispositivo prima di salvare. I collegamenti sono locali. Nessun sensore è selezionato automaticamente.</p>
  <div class="grid"><label>Nome<input id="learnName" maxlength="60" placeholder="Nome del sensore"></label><label>Ambiente<input id="learnArea" maxlength="40" placeholder="Facoltativo"></label>
  <label>Sensore<select id="learnSensor">${this.options([['','Nessuno'],...choices('binary_sensor')],'')}</select></label>
  <label>Telecamera<select id="learnCam">${this.options([['','Nessuna'],...choices('camera')],'')}</select></label></div>
  <div class="line"><button data-act="discard">Annulla</button><button class="save" data-act="confirmLearn">Salva associazione</button></div></article>`;
  box.scrollIntoView({block:'nearest'});
 }

 options(items,current){
  return items.map(([id,label])=>`<option value="${esc(id)}" ${id===current?'selected':''}>${esc(label)}</option>`).join('')
 }
 choose(ids,selected,label){
  return `<details><summary>${label} · ${selected.length}</summary>${ids.map(([id,title])=>`<label class="pick"><input type="checkbox" value="${esc(id)}" ${selected.includes(id)?'checked':''}>${esc(title)}</label>`).join('')}</details>`
 }
 profile(p={name:'',mode:'away',days:[],time:'20:00',enabled:false,zones:[]}){
  const flags=this.h.states[this.cfg.panel]?.attributes.supported_features||0;
  const modes=[['away','Totale',2],['home','Parziale',1],['night','Notte',4]].filter(x=>flags&x[2]||x[0]===p.mode);
  this.el('profiles').insertAdjacentHTML('beforeend',`<article class="profile">
  <div class="line"><input class="name" aria-label="Nome profilo" maxlength="40" placeholder="Nome profilo" value="${esc(p.name)}"><select aria-label="Modalità" class="mode">${this.options(modes,p.mode)}</select><button data-act="drop">Elimina</button></div>
  ${this.choose(this.zoneList,p.zones,'Zone da verificare')}
  <div class="days">${['Lu','Ma','Me','Gi','Ve','Sa','Do'].map((day,i)=>`<label><input type="checkbox" value="${i}" ${p.days.includes(i)?'checked':''}><span>${day}</span></label>`).join('')}</div>
  <div class="line"><input type="time" aria-label="Orario di inserimento" value="${esc(p.time)}"><label class="pick"><input type="checkbox" class="enabled" ${p.enabled?'checked':''}>Inserimento automatico</label></div></article>`)
 }
 planEditor(){
  const target=this.el('plan');
  target.hidden=this.tab!=='Profili';
  if(target.hidden||this.planning||!this.data.plan)return;
  this.planning=true;
  const {plan,revision,targets,zone_names}=this.data;
  this.planRevision=revision;
  const choices=domain=>(this.data.devices||this.cfg.devices).filter(id=>id.startsWith(domain+'.')).map(id=>[id,this.h.states[id]?.attributes.friendly_name||id]);
  const cameras=[['','Nessuna telecamera'],...choices('camera')];
  this.zoneList=zone_names.split('\n').filter(l=>l.trim()).map(l=>{const [key,...v]=l.split('=');const n=String(Number(key)).padStart(2,'0');return [n,n+' · '+v.join('=')]});
  const sensors=choices('binary_sensor');
  target.innerHTML=`<h2>Associazioni locali</h2><p class="muted">I sensori selezionati devono risultare inattivi prima di inserire un profilo. La G30 conserva la sua programmazione radio.</p>
  <div class="grid">${this.zoneList.map(([z,name])=>{
    const link=plan.links.find(l=>l.zone===z)||{sensors:[],camera:''};
    return `<article class="link" data-zone="${esc(z)}"><b>${esc(name)}</b>${this.choose(sensors,link.sensors,'Sensori')}<select aria-label="Telecamera zona ${esc(z)}">${this.options(cameras,link.camera)}</select></article>`
  }).join('')||'Configura i numeri per i profili in Diagnostica → Numeri G30.'}</div>
  <div class="line"><h2>Settimana</h2><button data-act="plus">+ Profilo</button></div>
  <p class="muted">Ora locale di Home Assistant. Con inserimento automatico attivo il profilo parte nei giorni scelti senza richiedere il PIN. Nessun disinserimento automatico.</p><div id="profiles" class="grid"></div>
  <h2>Notifiche Companion</h2><div class="box"><select aria-label="Destinatario" id="target">${this.options([['','Notifiche disattivate'],...Array.from(new Set([...targets,plan.target].filter(Boolean))).map(t=>[t,t.slice(11)])],plan.target)}</select>
  <label class="pick"><input type="checkbox" id="images" ${plan.images?'checked':''}>Allega foto della zona dopo 26 secondi se l’allarme persiste</label><small>La foto viene salvata nei media locali di Home Assistant per circa 24 ore. Verifica privacy, destinatario e accesso ai media prima di attivare.</small></div>
  <div class="line"><button data-act="undoPlan">Ripristina</button><button class="save" data-act="savePlan">Salva profili e notifiche</button></div><p role="status"></p>`;
  target.oninput=()=>{this.dirty=true};
  target.onchange=e=>{this.dirty=true;const d=e.target.closest('details');if(d)d.querySelector('summary').textContent=d.querySelector('summary').textContent.split(' · ')[0]+' · '+d.querySelectorAll('input:checked').length};
  for(const p of plan.profiles)this.profile(p)
 }
 async savePlan(){
  const target=this.el('plan'),status=target.querySelector('[role=status]');
  const picks=(el,s)=>Array.from(el.querySelectorAll(s+' input:checked'),i=>i.value);
  const profiles=Array.from(target.querySelectorAll('.profile'),el=>({name:el.querySelector('.name').value.trim(),mode:el.querySelector('.mode').value,zones:picks(el,'details'),days:picks(el,'.days').map(Number),time:el.querySelector('[type=time]').value,enabled:el.querySelector('.enabled').checked}));
  const links=Array.from(target.querySelectorAll('.link'),el=>({zone:el.dataset.zone,sensors:picks(el,'details'),camera:el.querySelector('select').value})).filter(l=>l.sensors.length||l.camera||profiles.some(p=>p.zones.includes(l.zone)));
  const plan={links,profiles,target:this.el('target').value,images:this.el('images').checked};
  if((plan.target||profiles.some(p=>p.enabled))&&!confirm('Confermi gli inserimenti e le notifiche selezionati? Controlla prima giorni, orari e destinatario.'))return;
  const controls=target.querySelectorAll('input,button,select');
  for(const c of controls)c.disabled=true;
  try{
   const r=await this.h.callWS({type:'security_smart/plan',panel:this.cfg.panel,revision:this.planRevision,plan});
   this.request=null;this.data.plan=plan;this.data.revision=this.planRevision=r.revision;
   this.dirty=false;status.textContent='Profili e notifiche salvati';this.card.load?.();
  }catch(e){status.textContent=e.code==='conflict'?'Configurazione aggiornata altrove. Aggiorna e ripristina.':'Controlla nomi, modalità, giorni, orari duplicati, comandi abilitati e destinatario.'}
  finally{for(const c of controls)c.disabled=false}
 }
 async live(id){
  const box=this.el('live');
  this.stream=id;
  box.hidden=!id;box.replaceChildren();
  if(!id)return;
  if(!(this.data.devices||this.cfg.devices).includes(id)||!id.startsWith('camera.'))return;
  box.innerHTML='<div class="line"><b>Diretta</b><button data-act="stop">Chiudi diretta</button></div>';
  try{
   const helpers=await window.loadCardHelpers();
   if(this.stream!==id)return;
   const player=helpers.createCardElement({type:'picture-entity',entity:id,camera_view:'live',show_state:true,show_name:true,tap_action:{action:'none'},hold_action:{action:'none'}});
   player.hass=this.h;box.append(player);box.scrollIntoView({block:'nearest'});
  }catch{box.insertAdjacentHTML('beforeend','<p>Diretta non disponibile. Controlla il supporto streaming.</p>')}
 }

 constructor(){
  super();this.attachShadow({mode:'open'});
  this.shadowRoot.innerHTML=`<style>${css}</style><main><header><div class="line"><button data-act="menu" aria-label="Menu">☰</button><b>Security Smart</b></div><div><button data-act="refresh">Aggiorna</button> <a href="/config/integrations/integration/security_smart">Configura</a></div></header>
  <div class="hero"><security-smart-console></security-smart-console><section id="overview" aria-label="Stato sensori"></section><div class="box" id="memory" hidden></div></div>
  <p id="notice" role="status"></p><div id="live" class="box" hidden></div><div id="body"></div><div id="rules" hidden></div><div id="sensors" hidden></div><div id="lan" hidden></div><div id="radio" hidden></div><div id="learning" hidden><div id="learnControls"></div><p role="status" class="warm" id="learnStatus"></p><div id="draft"></div><div id="learnRows"></div></div><div id="plan" hidden></div><div id="alerts" hidden></div><div id="sectors" hidden></div><div id="editor" hidden></div></main>`;
  this.el=id=>this.shadowRoot.querySelector('#'+id);
  this.card=this.shadowRoot.querySelector('security-smart-console');
  this.card.setConfig?.({title:'Centrale',show_zones:false,diagnostics:false});
  this.tab='Impianto';this.filter='Tutte';this.data={rows:[],groups:[],zone_names:''};
  this.shadowRoot.addEventListener?.('click',e=>{const b=e.target.closest('button');if(b)this.action(b)});
 }
 set panel(p){this.cfg=p.config;this.paint()}
 set hass(h){const first=this.h?.connection!==h.connection;this.h=h;this.card.hass=h;if(this.cfg?.panel)this.syncRadioButtons();if(this.stream&&this.el('live').lastElementChild)this.el('live').lastElementChild.hass=h;this.paint();if(first&&h.user?.is_admin)this.load()}
 connectedCallback(){this.watchTimer=setInterval(()=>{if(this.watchActive&&this.tab==='LAN G30'&&!document.hidden&&!this.watching)this.watchLan('get')},2500);this.learnTimer=setInterval(()=>{if(this.tab==='Apprendimento'&&!document.hidden)this.observe()},2000);this.timer=setInterval(()=>{if(!document.hidden)this.load()},15000);if(this.h)this.load()}
 disconnectedCallback(){clearInterval(this.watchTimer);clearInterval(this.learnTimer);this.polling=null;if(this.stream)this.live(null);clearInterval(this.timer);this.request=null}
 async load(){
  if(!this.h?.user?.is_admin||this.request)return;
  const request=this.request={};
  try{
   const data=await this.h.callWS({type:'security_smart/dashboard'});
   if(this.request!==request)return;
   if(this.data.zone_names!==data.zone_names&&!this.dirty)this.editing=false;if(this.data.revision!==data.revision&&!this.dirty)this.planning=false;if(this.data.revision!==data.revision&&!this.dirty){this.sensorReady=false;this.ruleReady=false}
   if(this.stream&&data.devices&&!data.devices.includes(this.stream))this.live(null);
   if(this.data.devices&&JSON.stringify(data.devices)!==JSON.stringify(this.data.devices))this.card.load?.();
   this.data=data;this.error='';this.paint();
  }catch{this.error='Dati aggiuntivi non disponibili. Verifica la versione del componente.';this.paint()}
  finally{if(this.request===request)this.request=null}
 }
 sensorInfo(id){
  const state=this.h.states[id],attr=state?.attributes||{},record=this.h.entities?.[id];
  const area=record?.area_id||this.h.devices?.[record?.device_id]?.area_id;
  const domain=id.split('.')[0],type=attr.device_class;
  const auto=domain==='camera'||domain==='image'?'video':domain==='siren'?'siren':
   domain!=='binary_sensor'?'other':fireClasses.includes(type)?'fire':
   ['door','garage_door','window','opening'].includes(type)?'access':
   ['motion','occupancy','presence'].includes(type)?'motion':type==='tamper'?'tamper':'other';
  const meta=this.data.catalog?.[id]||{};
  return {id,domain,auto,name:meta.name||attr.friendly_name||id,room:meta.room||this.h.areas?.[area]?.name||'',
   role:meta.role&&meta.role!=='automatic'?meta.role:auto,meta,
   suggested:auto!=='other'||domain==='lock'||['safety','vibration','moisture'].includes(type)}
 }
 videoStatus(ds){
  const outputs=this.data.outputs||{};
  const timed=ds.some(d=>outputs.timed?.includes(d.id)),native=ds.some(d=>outputs.siren?.includes(d.id));
  const signals=ds.filter(d=>d.id.startsWith('binary_sensor.')&&['motion','occupancy','presence'].includes(d.dc));
  const rows=signals.map(d=>{
   const st=this.h.states[d.id],label=/person|human|persona|uman[oa]/i.test(d.id+' '+d.name)?'Possibile rilevamento persona':'Movimento o presenza';
   const last=st?.last_changed?new Date(st.last_changed).toLocaleString('it-IT'):'—';
   return `<p>${label} · ${missing(st)?'senza dati':st.state==='on'?'attivo':'inattivo'}<small>Ultimo cambio di stato · ${esc(last)}</small></p>`
  });
  return `<small>Sirena · ${native?'durata nativa':timed?'timer locale disponibile':'nessuna compatibile selezionata'}</small>`+(rows.join('')||'<small>Nessun sensore di movimento o presenza selezionato</small>')
 }
 outputForm(i,rule){
  const outputs=rule?.outputs||{},available=this.data.outputs||{};
  const field=(key,label)=>{
   const domain=key.replace(/^pre_/,''),choices=available[domain]||[],current=outputs[key];
   const options=[...new Set([...choices,...(current?[current]:[])])];
   return `<label>${label}<select style="display:block;width:100%;margin-bottom:10px" id="o${key}${i}"><option value="">Nessuna</option>${options.map(id=>`<option value="${esc(id)}" ${id===current?'selected':''}>${esc(this.h.states[id]?.attributes.friendly_name||id)}${choices.includes(id)?'':' · non disponibile'}</option>`).join('')}</select></label>`
  };
  return `<details><summary>Azioni · ${Object.keys(outputs).filter(k=>!['seconds','light_seconds'].includes(k)).length}</summary>
   <p>In Prova le azioni sono solo simulate. Le luci di preallarme restano accese. Il timer locale richiede Home Assistant e rete attivi. Gli script eseguono le loro azioni configurate.</p>
   <h3>Preallarme</h3><small>Abilita Preallarme in Ritardi, conferma e pausa.</small>
   ${field('pre_notify','Notifica')}${field('pre_light','Luce')}
   <h3>Allarme locale</h3>${field('notify','Notifica alternativa a Profili')}${field('camera','Foto successiva all’allarme')}
   <small>Scatto nei media locali accessibili agli utenti autorizzati. Con notifica attiva viene inviato anche al telefono. Evita aree sensibili.</small>
   ${field('light','Luce o illuminatore')}
   <label>Spegnimento luce (0–300 s, 0 lascia accesa)<input type="number" min="0" max="300" id="olighttime${i}" value="${outputs.light_seconds||0}"></label>
   ${field('siren','Sirena con durata nativa')}${field('timed','Sirena Imou con timer di Home Assistant')}
   <small>Se Core o la rete si interrompono la sirena con timer locale può restare attiva. Usa una sola sirena.</small>
   ${(available.siren?.length||available.timed?.length||outputs.timed||outputs.siren)?`<label>Durata sirena (1–120 s)<input type="number" min="1" max="120" id="oseconds${i}" value="${outputs.seconds||15}"></label>`:'<small>Nessuna sirena selezionata con durata regolabile.</small>'}
   ${field('script','Script Home Assistant')}
  </details>`
 }
 rulePage(){
  const box=this.el('rules');
  box.hidden=this.tab!=='Regole';
  if(box.hidden||!this.data.devices||this.ruleReady)return;
  this.ruleReady=true;this.ruleRevision=this.data.revision;
  const rules=this.data.hybrid||{};
  this.ruleIds=this.data.devices.filter(id=>rules[id]||['access','motion'].includes(this.sensorInfo(id).auto));
  box.innerHTML=`<article><h2>Regole di intrusione</h2>
   <p>Seleziona le modalità della G30 in cui monitorare ogni sensore. Una nuova apertura o un movimento genera un evento solo al passaggio da inattivo ad attivo.</p>
   <p>Prova scrive solo nel Registro. Allarme locale pubblica anche l’evento security_smart_intrusion per le automazioni di Home Assistant. Le azioni selezionate si eseguono solo in Allarme locale. Gli script possono comandare altri dispositivi.</p>
   <p>0 disattiva il ritardo o il filtro. Uscita decorre dall’inserimento osservato. Per la conferma servono due sensori distinti con lo stesso gruppo, finestra e impostazioni. Il ritardo di ingresso segue la conferma. La pausa riguarda solo questa regola.</p>
   <small>Notifiche · ${esc(this.data.plan?.target||'Configura il destinatario in Profili')} · Un avviso per ogni nuova rilevazione selezionata.</small></article>
   <div class="grid">${this.ruleIds.map((id,i)=>{
    const d=this.sensorInfo(id),rule=rules[id],ok=['access','motion'].includes(d.auto);
    return `<article><b>${esc(d.name)}</b><small>${esc(this.sectorNames([id]))}</small><small>${esc(d.room)} · ${esc(id)}</small>
     ${!ok||missing(this.h.states[id])?'<p class="warm">Sensore senza dati o tipo non compatibile</p>':''}
     <label>Azione <select id="ra${i}">${[['off','Escluso'],['test','Prova'],['alarm','Allarme locale']].map(([k,t])=>`<option value="${k}" ${k===(rule?.action||'off')?'selected':''}>${t}</option>`).join('')}</select></label>
     ${[['armed_away','Totale'],['armed_home','Parziale'],['armed_night','Notte']].map(([k,t])=>`<label class="pick"><input type="checkbox" id="r${i}${k}" ${rule?.modes.includes(k)?'checked':''}>${t}</label>`).join('')}
     <label class="pick"><input type="checkbox" id="rp${i}" ${rule?.push?'checked':''}>Notifica su telefono</label>
     ${this.outputForm(i,rule)}
     <details><summary>Ritardi, conferma e pausa</summary>
     <label class="pick"><input type="checkbox" id="pre${i}" ${rule?.pre?'checked':''}>Preallarme nel registro</label>
     ${[['exit','Uscita',300],['entry','Ingresso',300],['cooldown','Ignora ripetizioni',3600],['window','Finestra di conferma',300]].map(([key,title,max])=>`<label class="line">${title} (s)<input type="number" min="0" max="${max}" step="1" id="${key}${i}" value="${rule?.[key]||0}" style="width:95px"></label>`).join('')}
     <label>Gruppo di conferma<input maxlength="40" id="group${i}" value="${esc(rule?.group||'')}" placeholder="Facoltativo"></label>
     <label>Pausa locale<select id="pause${i}"><option value="">${rule?.until>Date.now()/1000?'Fino a '+new Date(rule.until*1000).toLocaleString('it-IT'):'Nessuna'}</option><option value="0">Riprendi subito</option>${[15,30,60,120,480,1440].map(n=>`<option value="${n}">${n} min</option>`).join('')}</select></label>
     </details>
</article>`
   }).join('')||'<p>Aggiungi un contatto o un sensore di movimento in Sensori.</p>'}</div>
   <div class="line"><button data-act="rule-preview">Simula rilevazioni</button><button data-act="rule-reset">Annulla</button><button class="save" data-act="rule-save">Salva regole</button></div><p role="status" id="ruleStatus"></p>`;
  box.onchange=()=>{this.dirty=true;this.el('ruleStatus').textContent='Modifiche da salvare'}
 }
 async ruleAction(act){
  if(act==='rule-reset'){this.dirty=false;this.ruleReady=false;this.rulePage();return}
  const out=this.el('ruleStatus'),rules={},summary=[];
  for(const [i,id] of this.ruleIds.entries()){
   const action=this.el('ra'+i).value;
   if(action==='off')continue;
   const modes=['armed_away','armed_home','armed_night'].filter(k=>this.el('r'+i+k).checked);
   const push=this.el('rp'+i).checked,name=this.sensorInfo(id).name;
   if(!modes.length){out.textContent=name+' · Seleziona almeno una modalità';return}
   if(push&&(action!=='alarm'||!this.data.plan?.target)){out.textContent=name+' · La notifica richiede Allarme locale e un destinatario in Profili';return}
   rules[id]={action,modes,push};
   const r=rules[id],extra=[];
   for(const [key,label,max] of [['exit','uscita',300],['entry','ingresso',300],['cooldown','filtro',3600],['window','conferma',300]]){
    const value=Number(this.el(key+i).value||0);
    if(!Number.isInteger(value)||value<0||value>max){out.textContent=name+' · '+label+' da 0 a '+max+' secondi';return}
    if(value){r[key]=value;extra.push(label+' '+value+' s')}
   }
   const group=(this.el('group'+i).value||'').trim();
   if(!!group!==!!r.window){out.textContent=name+' · Imposta insieme gruppo e finestra di conferma';return}
   if(group){r.group=group;extra.push('gruppo '+group)}
   if(this.el('pre'+i).checked){r.pre=true;extra.push('preallarme')}
   const outputs={};
   for(const [key,label] of [['pre_notify','avviso preventivo'],['pre_light','luce preventiva'],['notify','notifica'],['light','luce'],['camera','foto'],['timed','sirena Imou con timer locale'],['siren','sirena'],['script','script']]){
    const target=this.el('o'+key+i)?.value;
    if(!target)continue;
    if(key.startsWith('pre_')&&!r.pre){out.textContent=name+' · Abilita il preallarme o rimuovi le azioni preventive';return}
    if(key==='notify'&&push){out.textContent=name+' · Scegli la notifica di Profili oppure quella alternativa';return}
    outputs[key]=target;
    extra.push((action==='test'?'simulazione ':'')+label+' '+target);
    if(key==='siren'&&outputs.timed){out.textContent=name+' · Scegli una sola sirena';return}
    if(key==='light'){
     const secs=Number(this.el('olighttime'+i)?.value||0);
     if(!Number.isInteger(secs)||secs<0||secs>300){out.textContent=name+' · Durata luce da 0 a 300 secondi';return}
     if(secs){outputs.light_seconds=secs;extra.push('luce '+secs+' s')}
    }
    if(key==='siren'||key==='timed'){
     const seconds=Number(this.el('oseconds'+i)?.value??this.data.hybrid?.[id]?.outputs?.seconds);
     if(!Number.isInteger(seconds)||seconds<1||seconds>120){out.textContent=name+' · Durata sirena da 1 a 120 secondi';return}
     outputs.seconds=seconds;extra.push(seconds+' s')
    }
   }
   if(Object.keys(outputs).length)r.outputs=outputs;
   const pause=this.el('pause'+i).value;
   const until=pause?Number(pause)?Math.floor(Date.now()/1000)+Number(pause)*60:0:this.data.hybrid?.[id]?.until;
   if(until>Date.now()/1000){r.until=until;extra.push('pausa fino a '+new Date(until*1000).toLocaleString('it-IT'))}
   summary.push(name+' · '+modes.map(k=>labels[k]).join(', ')+' · '+(action==='test'?'solo registro':'allarme locale')+(push?' e notifica':'')+(extra.length?' · '+extra.join(', '):''))
  }
  for(const [id,r] of Object.entries(rules)){
   if(!r.group)continue;
   const peers=Object.values(rules).filter(x=>x.group===r.group);
   const signature=x=>JSON.stringify({...x,until:0});
   if(peers.length<2||peers.some(x=>signature(x)!==signature(r))){out.textContent='Gruppo '+r.group+' · Servono almeno due sensori con impostazioni uguali, salvo le pause';return}
   if(peers.filter(x=>!x.until).length<2)summary.push('Gruppo '+r.group+' senza due sensori attivi durante la pausa')
  }
  const report=summary.join(' / ')||'Nessuna regola abilitata';
  if(act==='rule-preview'){out.textContent='Simulazione senza invio · '+report;return}
  if(!confirm('Sostituire le regole di intrusione? Le modifiche valgono anche a centrale inserita e annullano le attese delle regole o dei gruppi modificati. '+report))return;
  this.sensorBusy=true;
  try{
   const result=await this.h.callWS({type:'security_smart/hybrid',format:23,panel:this.cfg.panel,revision:this.ruleRevision,rules});
   this.request=null;this.data.hybrid=rules;this.data.revision=this.ruleRevision=result.revision;
   this.dirty=false;this.card.load?.();this.ruleReady=false;this.rulePage();this.el('ruleStatus').textContent='Regole salvate · '+report;await this.load()
  }catch(e){out.textContent=e.code==='conflict'?'Configurazione cambiata. Aggiorna e annulla la bozza.':'Salvataggio non riuscito. Controlla sensori e destinatario.'}
  finally{this.sensorBusy=false}
 }
 sensorPage(){
  const box=this.el('sensors');
  box.hidden=this.tab!=='Sensori';
  if(box.hidden||this.sensorReady||!this.data.devices)return;
  this.sensorReady=true;
  this.roles={automatic:'Automatico',access:'Accesso',motion:'Movimento',video:'Video',fire:'Antincendio',siren:'Sirena',tamper:'Manomissione',technical:'Tecnico',other:'Altro'};
  box.innerHTML=`<article><h2>Sensori e periferiche</h2><p>Gestisci le entità di Security Smart. Le associazioni radio si gestiscono in Diagnostica.</p>
   <div class="grid"><label>Cerca<input id="sQuery" type="search" placeholder="Nome, ambiente o ID"></label>
   <label>Elenco<select id="sScope"><option value="selected">In uso</option><option value="suggested">Suggerite da aggiungere</option><option value="new">Tutte le aggiungibili</option></select></label>
   <label>Ruolo<select id="sRole"><option value="">Tutti</option>${Object.entries(this.roles).slice(1).map(([v,n])=>`<option value="${v}">${n}</option>`).join('')}</select></label></div>
   <div id="sForm"></div><p role="status" id="sStatus"></p><div id="sResults"></div></article>`;
  for(const id of ['sQuery','sScope','sRole'])this.el(id).oninput=()=>this.sensorList();
  this.sensorList()
 }
 sensorList(){
  const selected=new Set(this.data.devices),scope=this.el('sScope').value,role=this.el('sRole').value,q=this.el('sQuery').value.trim().toLowerCase();
  const ids=scope==='selected'?[...selected]:Object.keys(this.h.states).filter(k=>!selected.has(k)&&/^(binary_sensor|sensor|camera|image|siren|lock|event)\./.test(k));
  const rows=ids.map(id=>this.sensorInfo(id)).filter(d=>(scope!=='suggested'||d.suggested)&&(!role||d.role===role)&&[d.name,d.room,d.id].join(' ').toLowerCase().includes(q))
   .sort((a,b)=>a.room.localeCompare(b.room,'it')||a.name.localeCompare(b.name,'it'));
  this.el('sResults').innerHTML=`<p class="muted">${rows.length} risultati · ${selected.size} in uso</p>`+rows.slice(0,100).map(d=>`<div class="line"><span><b>${esc(d.name)}</b><small>${esc(d.room||'Senza ambiente')} · ${this.roles[d.role]} · ${esc(d.id)}</small></span><button data-act="sensor-edit" data-id="${esc(d.id)}">${selected.has(d.id)?'Gestisci':'Aggiungi'}</button></div>`).join('')+(rows.length>100?'<p>Mostrati i primi 100. Restringi la ricerca per vedere gli altri.</p>':'')
 }
 sensorEdit(id){
  if(this.dirty&&!confirm('Abbandonare le modifiche?'))return;
  const d=this.sensorInfo(id),deps=this.data.dependencies?.[id]||[],existing=this.data.devices.includes(id);
  this.sensorDraft={id,revision:this.data.revision,existing};
  const form=this.el('sForm');
  form.innerHTML=`<h2>${esc(d.name)}</h2><small>${esc(id)}</small><div class="grid">
   <label>Nome locale<input maxlength="60" id="sName" value="${esc(d.meta.name)}" placeholder="${esc(d.name)}"></label>
   <label>Ambiente<input id="sRoom" maxlength="60" list="sRooms" placeholder="${esc(d.room||'Es. Reception')}" value="${esc(d.meta.room)}"></label>
   <datalist id="sRooms">${[...new Set(this.data.devices.map(k=>this.sensorInfo(k).room).filter(Boolean))].map(n=>`<option value="${esc(n)}"></option>`).join('')}</datalist>
   <label>Ruolo<select id="sKind">${Object.entries(this.roles).map(([k,n])=>`<option value="${k}" ${k===(d.meta.role||'automatic')?'selected':''}>${n}${k==='automatic'?' · '+this.roles[d.auto]:''}</option>`).join('')}</select></label></div>
   <p>Il ruolo organizza la vista. Le regole di allarme usano il tipo originale del sensore. I rilevatori di fumo, CO, gas o calore selezionati partecipano agli avvisi già configurati.</p>
   ${deps.length?`<p class="warm">Prima di rimuovere, scollega da ${esc(deps.join(' · '))}</p>`:''}
   <div class="line"><button class="save" data-act="sensor-save">${existing?'Salva':'Conferma aggiunta'}</button><button data-act="sensor-test">Simula evento</button><button data-act="sensor-cancel">Annulla</button>
   ${existing?`<button class="red" data-act="sensor-remove" ${deps.length?'disabled':''}>Rimuovi da Security Smart</button>`:''}</div>`;
  this.el('sStatus').textContent='';this.dirty=true;
  form.scrollIntoView({block:'nearest'})
 }
 previewEvent(id){
  const plan=this.data.plan||{},attr=this.h.states[id]?.attributes||{};
  const notes=['Simulazione locale · evento attivo dopo la selezione. Nessun comando inviato.'];
  if(fireClasses.includes(attr.device_class)){
   notes.push('Evento antincendio nel registro.',plan.target?'Notifica configurata.':'Nessun destinatario configurato.')
  }else if(id.startsWith('binary_sensor.')){
   const rule=this.data.hybrid?.[id];
   notes.push('Rilevazione nella plancia. Per il dettaglio delle azioni usa Simula rilevazioni in Regole.');
   if(rule?.until>Date.now()/1000)notes.push('Regola in pausa fino a '+new Date(rule.until*1000).toLocaleString('it-IT'));
   else if(rule?.group)notes.push('Occorre un secondo sensore del gruppo '+rule.group+' entro '+rule.window+' s.');
   else if(rule&&['access','motion'].includes(this.sensorInfo(id).auto))notes.push(rule.modes.map(k=>labels[k]).join(', ')+' · '+(rule.action==='test'?'solo registro':'allarme locale')+(rule.push&&plan.target?' e notifica':''));
   const zones=(plan.links||[]).filter(l=>l.sensors.includes(id)).map(l=>l.zone);
   const profiles=(plan.profiles||[]).filter(p=>p.zones.some(z=>zones.includes(z))).map(p=>p.name);
   if(profiles.length)notes.push('Controlli aggiuntivi dei profili interessati: '+profiles.join(', '));
   const checks=this.card.info?.checks||{};
   for(const [mode,label] of [['away','Totale'],['home','Parziale'],['night','Notte']]){
    if(checks[mode]?.includes(id))notes.push('Controllo di inserimento '+label+' non superato.')
   }
  }else notes.push('Solo monitoraggio. Nessuna azione automatica per questa entità.')
  return notes.join(' ')
 }
 async sensorAction(act,id){
  if(this.sensorBusy)return;
  if(act==='sensor-edit')return this.sensorEdit(id);
  const draft=this.sensorDraft;
  if(!draft)return;
  const status=this.el('sStatus'),remove=act==='sensor-remove';
  if(act==='sensor-test'){
   status.textContent=this.previewEvent(draft.id);return
  }
  if(act!=='sensor-cancel'){
   const values=remove?null:{name:this.el('sName').value.trim(),room:this.el('sRoom').value.trim(),role:this.el('sKind').value};
   if(remove&&!confirm('Rimuovere '+draft.id+' solo da Security Smart? Cesseranno monitoraggio e avvisi per questa entità. Home Assistant e la centrale restano invariati.'))return;
   this.sensorBusy=true;
   try{
    await this.h.callWS({type:'security_smart/catalog',panel:this.cfg.panel,entity:draft.id,revision:draft.revision,values});
   }catch(e){status.textContent=({linked:'Entità collegata. Verifica zone, controlli e contatti RF.',conflict:'Configurazione cambiata. Annulla e riapri la scheda.',missing:'Entità non più disponibile.'})[e.code]||'Salvataggio non riuscito.';return}
   finally{this.sensorBusy=false}
  }
  this.dirty=false;this.sensorDraft=null;this.el('sForm').innerHTML='';
  this.request=null;await this.load();this.card.load?.();
  if(this.error||this.tab!=='Sensori')return;
  this.el('sScope').value='selected';this.el('sQuery').value='';this.el('sRole').value='';
  this.sensorList();this.el('sStatus').textContent=act==='sensor-cancel'?'':remove?'Entità rimossa da Security Smart.':'Entità salvata in Security Smart.'
 }
 async action(b){
  const {act,tab,filter}=b.dataset;
  if(this.sensorBusy||this.sectorBusy||this.alertBusy)return;
  if(act?.startsWith('alert-'))return this.alertAction(act,b);
  if(act?.startsWith('sector-'))return this.sectorAction(act,b);
  if(act?.startsWith('rule-'))return this.ruleAction(act);
  if(act==='refresh'&&this.tab==='Sensori'&&!this.dirty)this.sensorReady=false;
  if(act?.startsWith('sensor-'))return this.sensorAction(act,b.dataset.id);
  if(act==='diagnostics'){
   if(this.diagnostics&&['Radio G30','Numeri G30','LAN G30','Apprendimento'].includes(this.tab)){
    if(this.dirty&&!confirm('Abbandonare le modifiche?'))return;
    if(this.tab==='Apprendimento'){this.clearDraft();this.guide=null}
    this.dirty=false;this.tab='Impianto';this.filter='Tutte'
   }
   this.diagnostics=!this.diagnostics;
   this.card.setConfig?.({title:'Centrale',show_zones:this.diagnostics,diagnostics:this.diagnostics});
   this.paint();return
  }
  if(act==='probe-refresh')return this.probeList();
  if(act==='probe-before'||act==='probe-after')return this.probeLan(act.slice(6));
  if(act==='watch-start'||act==='watch-stop')return this.watchLan(act.slice(6));
  if(act==='lan-read'||act==='lan-test')return this.readLan(b);
  if(act==='identify'){
   this.guide=Number(b.dataset.serial);
   return this.action({dataset:{tab:'Apprendimento'}})
  }
  if(act==='archive-local'||act==='restore-local')return this.archiveLocal(b);
  if(act==='rf-group'){
   if(this.reading)return;
   this.rfGroup=Number(b.dataset.group);this.inventory=null;return this.radio()
  }
  if(act==='rf-save'){
   if(this.reading)return;
   const field=s=>b.closest('article').querySelector(s)?.value||'';
   this.reading=true;
   try{
    await this.h.callWS({type:'security_smart/radio_edit',panel:this.cfg.panel,group:this.rfGroup||0,serial:Number(b.dataset.serial),identity:field('.rfIdentity'),label:field('.rfName'),area:field('.rfArea'),contact:field('.rfContact')});
   }catch{this.el('radio').querySelector('[role=status]').textContent='Salvataggio non riuscito. Verifica il contatto.';return}
   finally{this.reading=false}
   this.card?.load?.();return this.radio()
  }
  if(act==='rf-draft'){
   const rec=this.inventory?.items.find(i=>i.serial===Number(b.dataset.serial));
   if(!rec||!this.data.panel||!confirm('Preparare una bozza locale? Inserisci il numero di zona verificato e scegli Salva zone per confermare.'))return;
   this.tab='Numeri G30';this.editing=false;this.paint();
   this.row('',(rec.local?.label||rec.name||'Rilevatore')+' · RF '+rec.serial);
   this.dirty=true;this.el('list').lastElementChild.querySelector('input').focus();return;
  }
  if(act?.startsWith('rf-')){
   const n=act==='rf-detail'?Number(this.el('rfNum').value):0;
   if(act==='rf-detail'&&(!Number.isInteger(n)||n<1||n>255)){this.el('rfNum').focus();return}
   return this.radio(act.slice(3),n)
  }
  if(act==='startLearn'||act==='clearLearn'||act==='stopLearn'){
   if(this.dirty&&act!=='stopLearn'){this.el('learnStatus').textContent='Salva o annulla prima la bozza.';return}
   return this.observe({startLearn:'start',stopLearn:'stop',clearLearn:'clear'}[act])
  }
  if(act==='draft')return this.openDraft(Number(b.dataset.seq));
  if(act==='discard')return this.clearDraft();
  if(act==='confirmLearn'&&this.draft)return this.observe('associate',{...this.draft,name:this.el('learnName').value,area:this.el('learnArea').value,sensor:this.el('learnSensor').value,camera:this.el('learnCam').value});
  if(act==='menu')return this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));
  if(act==='refresh'){this.card.load?.();return this.load()}
  if(act==='live')return this.live(b.dataset.id);
  if(act==='stop')return this.live(null);
  if(act==='plus'){this.profile();this.dirty=true;return}
  if(act==='drop'){b.closest('.profile').remove();this.dirty=true;return}
  if(act==='undoPlan'){this.dirty=false;this.planning=false;this.paint();return}
  if(act==='savePlan')return this.savePlan();
  if(tab||filter){
   if(tab===this.tab&&['Zone','Numeri G30','Profili','Apprendimento','Notifiche'].includes(tab))return;
   if(this.stream&&tab!=='Video')this.live(null);
   if(this.dirty&&!confirm('Abbandonare le modifiche?'))return;this.dirty=false;this.planning=false;
   if(tab!=='Numeri G30'){this.dirty=false;this.editing=false}
   if(this.tab==='Apprendimento'){this.clearDraft();this.guide=null}
   this.ruleReady=false;this.sensorReady=false;this.sensorDraft=null;
   this.tab=tab||'Impianto';this.filter=filter||'Tutte';this.paint();
   if(this.tab==='Radio G30')this.radio();
   if(this.tab==='Apprendimento')this.observe();
   if(this.tab==='Registro')this.load();return;
  }
  if(act==='add'){this.row('','');this.dirty=true}
  if(act==='remove'){b.closest('.fields').remove();this.dirty=true}
  if(act==='reset'){this.editing=false;this.dirty=false;this.paint()}
  if(act==='save'){
   const lines=[],seen=new Set(),editor=this.el('editor'),status=editor.querySelector('[role=status]');
   for(const row of editor.querySelectorAll('.fields')){
    const [num,name]=Array.from(row.querySelectorAll('input'),i=>i.value.trim());
    if(!num&&!name)continue;
    if(!/^\d{1,3}$/.test(num)||!name||seen.has(Number(num))){status.textContent='Verifica i nomi e i numeri duplicati.';return}
    seen.add(Number(num));lines.push(num.padStart(2,'0')+'='+name);
   }
   if(!lines.length&&this.original&&!confirm('Rimuovere tutti i nomi locali delle zone?'))return;
   const text=lines.join('\n');for(const field of editor.querySelectorAll('input,button'))field.disabled=true;
   try{
    const result=await this.h.callWS({type:'security_smart/zones',panel:this.cfg.panel,previous:this.original,text});
    this.request=null;this.data.zone_names=result.zone_names;this.dirty=false;this.editing=false;this.paint();
    this.el('editor').querySelector('[role=status]').textContent='Zone salvate in Home Assistant';this.card.load?.();
   }catch(e){status.textContent=e.code==='conflict'?'Configurazione cambiata. Aggiorna e ripristina la lista.':'Salvataggio non riuscito. Controlla la configurazione.'}
   finally{for(const field of editor.querySelectorAll('input,button'))field.disabled=false}
  }
 }
 row(num,name){
  this.el('list').insertAdjacentHTML('beforeend',`<div class="fields"><input aria-label="Numero zona" inputmode="numeric" maxlength="3" placeholder="01" value="${esc(num)}"><input aria-label="Nome zona" maxlength="60" placeholder="Nome zona" value="${esc(name)}"><button data-act="remove" aria-label="Rimuovi zona">×</button></div>`);
 }
 alertLabels(){
  return {fire:'Fumo, CO, gas o calore',panel:'Allarme G30',intrusion:'Allarme locale · accesso',motion:'Allarme locale · movimento',mode:'Inserimento e disinserimento',blocked:'Inserimento bloccato dai sensori',offline:'Senza dati da 5 minuti',battery:'Batteria rilevatore bassa',fault:'Anomalia rilevatore'}
 }
 routeRow(r={target:'',event:'panel',start:'00:00',end:'00:00',cooldown:0,sound:'default',image:false}){
  const targets=Array.from(new Set([...(this.data.targets||[]),r.target].filter(Boolean)));
  this.el('routeRows').insertAdjacentHTML('beforeend',`<article class="route">
    <label>Telefono<select class="target">${this.options([['','Scegli un telefono'],...targets.map(t=>[t,t.slice(11)+(this.data.targets.includes(t)?'':' · assente')])],r.target)}</select></label>
    <label>Evento<select class="event">${this.options(Object.entries(this.alertLabels()),r.event)}</select></label>
    <label>Avviso iOS<select class="sound">${this.options([['default','Standard'],['quiet','Passivo'],['critical','Critico · suono predefinito al massimo']],r.sound)}</select></label>
    <div class="line"><label>Dalle<input class="start" type="time" value="${esc(r.start)}"></label><label>Alle<input class="end" type="time" value="${esc(r.end)}"></label></div>
    <label>Intervallo minimo per sorgente (minuti)<input class="cooldown" type="number" min="0" max="1440" value="${r.cooldown}"></label>
    <label class="pick"><input class="image" type="checkbox" ${r.image?'checked':''}> Invia anche la foto della regola locale</label>
    <div class="line"><button data-act="alert-test">Invia prova standard</button><button data-act="alert-remove">Rimuovi avviso</button></div></article>`)
 }
 routeLimits(el){
  const event=el.querySelector('.event').value,fire=event==='fire',sound=el.querySelector('.sound');
  for(const node of el.querySelectorAll('.start,.end,.cooldown')){
   node.disabled=fire;if(fire)node.value=node.type==='time'?'00:00':'0'
  }
  sound.options[1].disabled=fire;sound.options[2].disabled=!['fire','panel','motion','intrusion'].includes(event);
  if(sound.selectedOptions[0]?.disabled)sound.value='default';
  const image=el.querySelector('.image');image.disabled=!['intrusion','motion'].includes(event);
  if(image.disabled)image.checked=false
 }
 alertPage(){
  const box=this.el('alerts');box.hidden=this.tab!=='Notifiche';
  if(box.hidden){this.alertReady=false;return}
  if(!this.data.targets||this.alertReady)return;
  this.alertReady=true;this.alertRevision=this.data.revision;
  box.innerHTML=`<h2>Notifiche Companion</h2><p>Un avviso per coppia telefono ed evento. Gli orari seguono Home Assistant. Orari uguali coprono tutto il giorno, anche per l’antincendio. Zero disattiva il filtro ripetizioni.</p>
   <p>Le regole in Prova non inviano avvisi. Le foto richiedono una telecamera nella regola attiva. Gli avvisi critici richiedono il permesso iOS. I test inviano subito un messaggio standard senza foto, anche prima del salvataggio.</p>
   <p>Controlla anche Profili e Regole. Gli invii già configurati lì restano attivi anche fuori fascia. Per le regole locali hanno precedenza sullo stesso telefono.</p>
   <div id="routeRows" class="grid"></div><div class="line"><button data-act="alert-add">+ Avviso</button><button data-act="alert-reset">Annulla modifiche</button><button class="save" data-act="alert-save">Salva notifiche</button></div><p role="status" id="routeStatus"></p>`;
  for(const r of this.data.routes||[])this.routeRow(r);
  for(const el of box.querySelectorAll('.route'))this.routeLimits(el);
  box.oninput=()=>{this.dirty=true};
  box.onchange=e=>{this.dirty=true;if(e.target.matches('.event'))this.routeLimits(e.target.closest('.route'))}
 }
 async alertAction(act,b){
  const box=this.el('alerts'),status=this.el('routeStatus');
  if(act==='alert-add'){this.routeRow();this.routeLimits(this.el('routeRows').lastElementChild);this.dirty=true;return}
  if(act==='alert-remove'){b.closest('.route').remove();this.dirty=true;return}
  if(act==='alert-reset'){this.dirty=false;this.alertReady=false;this.alertPage();return}
  const panel=this.data.panel;
  if(act==='alert-test'){
   const target=b.closest('.route').querySelector('.target').value;
   if(!target||!confirm('Inviare ora una notifica di prova standard a '+target+'?'))return;
   this.alertBusy=true;
   try{const r=await this.h.callWS({type:'security_smart/test_notification',panel,target});status.textContent=r.ok?'Richiesta accettata da Home Assistant. Verifica il telefono.':'Invio fallito'}
   catch{status.textContent='Prova non riuscita'}finally{this.alertBusy=false}
   return
  }
  if(act!=='alert-save')return;
  const routes=Array.from(box.querySelectorAll('.route'),el=>{
   const val=k=>el.querySelector('.'+k).value;
   return {target:val('target'),event:val('event'),sound:val('sound'),start:val('start'),end:val('end'),cooldown:Number(val('cooldown')),image:el.querySelector('.image').checked}
  });
  if(!confirm('Salvare gli avvisi? Gli eventi selezionati potranno inviare notifiche reali.\n'+routes.map(r=>r.target+' · '+this.alertLabels()[r.event]+' · '+r.sound+(r.image?' · foto':'')).join('\n')))return;
  this.alertBusy=true;box.inert=true;
  try{
   const r=await this.h.callWS({type:'security_smart/alerts',panel,revision:this.alertRevision,routes});
   this.request=null;this.data.routes=routes;this.alertRevision=this.data.revision=r.revision;this.dirty=false;
   status.textContent='Avvisi salvati · '+routes.length;this.paint()
  }catch(e){status.textContent=e.code==='conflict'?'Configurazione cambiata. Aggiorna e annulla le modifiche.':'Controlla telefoni, duplicati e orari.'}
  finally{this.alertBusy=false;box.inert=false}
 }
 supervision(){
  const issues=this.data.issues,profiles=this.data.plan?.profiles||[],days=['Lun','Mar','Mer','Gio','Ven','Sab','Dom'];
  const history=this.data.rows.filter(r=>['schedule','supervision'].includes(r.kind)).slice(0,20);
  return `<h2>Supervisione</h2><article><b>${issues==null?'Prima lettura in attesa':issues.length?'Anomalie · '+issues.length:'Nessuna anomalia rilevata nei controlli'}</b>
   ${(issues||[]).map(x=>`<p class="warm">${esc(x)}</p>`).join('')}<small>Controllo ogni 30 secondi. Avviso dopo 5 minuti senza dati. Batteria dei rilevatori al 20% o meno, segnalazioni di batteria scarica e guasti se disponibili.</small></article>
   <div class="line"><h2>Programmazione settimanale</h2><button data-tab="Profili">Gestisci profili</button></div>
   <div class="grid">${days.map((day,i)=>`<article><b>${day}</b>${profiles.filter(p=>p.enabled&&p.days.includes(i)).sort((a,b)=>a.time.localeCompare(b.time)).map(p=>`<p>${esc(p.time)} · ${esc(p.name)} · ${esc({away:'Totale',night:'Notte',home:'Parziale'}[p.mode])}</p>`).join('')||'—'}</article>`).join('')}</div>
   <p>Orario locale di Home Assistant · soli inserimenti abilitati. Gli orari non confermano l’esecuzione.</p><h2>Ultimi esiti</h2>${this.historyList(history)}`
 }
 historyList(rows){
  return rows.map(r=>`<div class="line"><time>${esc(new Date(r.time).toLocaleString('it-IT'))}</time><span>${esc(r.value)}</span></div>`).join('')||'<p>Nessun evento nel registro.</p>'
 }
 fireView(data){
  const kinds={smoke:'Fumo',carbon_monoxide:'Monossido di carbonio',gas:'Gas',heat:'Calore'};
  const events={on:'Rilevazione',off:'Rientro',lost:'Dati interrotti',restored_on:'Dati ripristinati · allarme attivo',restored_off:'Dati ripristinati · nessun allarme segnalato'};
  const items=data.filter(d=>d.id.startsWith('binary_sensor.')&&(this.data.detectors?.[d.id]||fireClasses.includes(d.dc)));
  const rows=this.data.rows.filter(r=>r.kind==='fire');
  const stamp=r=>esc(new Date(r.time).toLocaleString('it-IT'));
  const cards=items.map(d=>{
   const info=this.data.detectors?.[d.id], state=this.h.states[d.id],value=state?.state;
   const alarm=value==='on',lost=!['on','off'].includes(value);
   let fault=false,partial=false;
   const health=(info?.health||[]).map(({id,kind})=>{
    const s=this.h.states[id],binary=id.startsWith('binary_sensor.');
    const label={battery:binary?'Batteria scarica':'Batteria',problem:'Guasto',tamper:'Manomissione',connectivity:'Connessione',signal_strength:'Segnale'}[kind];
    const absent=missing(s)||(binary&&!['on','off'].includes(s.state));
    const bad=!absent&&binary&&s.state===(kind==='connectivity'?'off':'on');
    fault ||= bad;partial ||= absent;
    const text=absent?'Dato assente':binary?(kind==='connectivity'?(bad?'Assente':'Presente'):(bad?'Sì':'No')):this.h.formatEntityState?.(s)||[s.state,s.attributes.unit_of_measurement].filter(Boolean).join(' ');
    return `<div class="line ${bad||absent?'warn':''}"><span>${label}</span><strong>${esc(text)}</strong></div>`
   }).join('');
   const last=rows.find(r=>r.entity===d.id&&['on','restored_on'].includes(r.value));
   const name=d.room||d.name;
   const level=alarm?'alert':lost||fault||partial?'warn':'';
   return {alarm,lost,fault,partial,name,html:`<article class="${level}"><small>${kinds[info?.kind||d.dc]} · ${esc(name)}</small><b>${esc(d.name)}</b>
    <strong>${alarm?'Allarme attivo':lost?'Stato sconosciuto':'Nessun allarme segnalato'}</strong>
    ${this.diagnostics?`<small>${esc(d.id)}</small>`:''}
    ${health||'<p class="muted">Diagnostica del dispositivo non disponibile</p>'}
    <p>${last?'Ultimo allarme osservato · '+stamp(last):'Nessun allarme nello storico disponibile'}</p></article>`}
  });
  const active=cards.filter(c=>c.alarm),lost=cards.filter(c=>c.lost),faults=cards.filter(c=>c.fault||c.partial);
  const title=active.length?'Allarme attivo':lost.length?'Stato incompleto':faults.length?'Diagnostica da verificare':cards.length?'Nessun allarme segnalato':'Nessuna sorgente configurata';
  const notice=`<article class="${active.length?'alert':lost.length||faults.length?'warn':''}"><small>ANTINCENDIO · INDIPENDENTE DALLA G30</small><h2>${title}</h2>
   <div class="line"><span>Ingressi monitorati</span><strong>${cards.length}</strong></div>
   <div class="line"><span>Allarmi attivi</span><strong>${active.length}</strong></div>
   <div class="line"><span>Stato sconosciuto</span><strong>${lost.length}</strong></div>
   <div class="line"><span>Diagnostica da verificare</span><strong>${faults.length}</strong></div>
   <p>${(this.data.routes||[]).some(r=>r.event==='fire')?'Avvisi configurati in Notifiche':this.data.plan?.target?'Notifiche Companion configurate in Profili':'Notifiche Companion non configurate'}</p>
   <small>Gli avvisi sono previsti al passaggio da inattivo ad attivo. Un allarme già presente alla riconnessione appare qui senza nuovo invio. La plancia dipende dai dati di Home Assistant.</small></article>`;
  const history=rows.slice(0,20).map(r=>`<div class="line"><time>${stamp(r)}</time><span>${esc(this.sensorInfo(r.entity).name)}</span><b>${esc(events[r.value]||r.value)}</b></div>`).join('');
  return notice+`<div class="grid">${cards.sort((a,b)=>Number(b.alarm)-Number(a.alarm)||Number(b.lost)-Number(a.lost)).map(c=>c.html).join('')}</div><h2>Ultimi eventi antincendio</h2><div class="box">${history||'Nessun evento nel registro'}</div>`
 }
 sectorNames(ids=[],code){
  return (this.data.sectors||[]).filter(s=>(code&&s.radio.includes(code))||s.members.some(id=>ids.includes(id))).map(s=>s.name).join(' · ')
 }
 sectorCard(s,describe){
  const events=this.data.rows.filter(r=>r.kind==='rf'&&s.radio.includes(r.zone));
  return `<article><h2>${esc(s.name)}</h2>${s.radio.map(code=>{
   const last=events.find(r=>r.zone===code);
   return `<small>G30 · ${esc(code)} · ${last?'Memoria aggiornata '+esc(new Date(last.time).toLocaleString('it-IT')):'Nessun evento nel registro'} · Stato sconosciuto</small>`
  }).join('')}${s.members.map(id=>{
   const d=describe(id),r=this.data.hybrid?.[id];
   return `<div class="line ${d.level}"><span>${esc(d.name)}<small>${r?esc((r.action==='test'?'Prova':'Allarme locale')+(r.group?' · '+r.group:'')):esc(d.group)}</small></span><b>${esc(d.text)}</b></div>`
  }).join('')}</article>`
 }
 sectorRow(s={name:'',radio:[],members:[]}){
  const choices=this.data.devices.filter(id=>/^(camera|binary_sensor)\./.test(id)).map(id=>[id,this.sensorInfo(id).name+' · '+id]);
  this.el('sectorRows').insertAdjacentHTML('beforeend',`<article class="sector"><label>Nome zona<input maxlength="60" class="sectorName" value="${esc(s.name)}"></label><label>Numeri G30 verificati, separati da virgola (facoltativi)<input class="codes" placeholder="Es. 01, 02" value="${esc(s.radio.join(', '))}"></label>${this.choose(choices,s.members,'Sensori e telecamere')}<button data-act="sector-drop">Rimuovi zona</button></article>`)
 }
 async sectorAction(act,b){
  const box=this.el('sectors');
  if(act==='sector-edit'){
   if(!this.data.devices)return;
   this.sectorRevision=this.data.revision;
   box.hidden=false;
   box.innerHTML='<h2>Modifica zone</h2><p>Usa il numero zona trasmesso dalla G30, non il seriale radio. Se non è confermato lascia il campo vuoto e scegli almeno una periferica.</p><div class="grid" id="sectorRows"></div><div class="line"><button data-act="sector-add">+ Zona</button><button data-act="sector-cancel">Annulla</button><button class="save" data-act="sector-save">Salva zone</button></div><p role="status"></p>';
   box.oninput=()=>{this.dirty=true};
   box.onchange=e=>{const d=e.target.closest('details');if(d)d.querySelector('summary').textContent='Sensori e telecamere · '+d.querySelectorAll('input:checked').length};
   for(const s of this.data.sectors||[])this.sectorRow(s);
   if(!this.data.sectors?.length)this.sectorRow();
   this.paint();return
  }
  if(act==='sector-add'){this.sectorRow();this.dirty=true;return}
  if(act==='sector-drop'){b.closest('.sector').remove();this.dirty=true;return}
  if(act==='sector-save'){
   const sectors=Array.from(box.querySelectorAll('.sector'),el=>{
    const codes=el.querySelector('.codes').value.trim();
    return {name:el.querySelector('.sectorName').value.trim(),radio:codes?codes.split(',').map(x=>/^\d{1,3}$/.test(x.trim())?String(Number(x)).padStart(2,'0'):''):[],members:Array.from(el.querySelectorAll('input:checked'),i=>i.value)}
   });
   this.sectorBusy=true;
   for(const c of box.querySelectorAll('button,input'))c.disabled=true;
   try{
    const r=await this.h.callWS({type:'security_smart/sectors',panel:this.data.panel,revision:this.sectorRevision,sectors});
    this.request=null;this.data.sectors=sectors;this.data.revision=r.revision;this.ruleReady=false;this.sensorReady=false;this.planning=false;
   }catch(e){box.querySelector('[role=status]').textContent=e.code==='conflict'?'Dati cambiati. Annulla e aggiorna.':'Usa nomi distinti e almeno una sorgente per zona. Ogni numero G30 può comparire una volta sola.';return}
   finally{this.sectorBusy=false;for(const c of box.querySelectorAll('button,input'))c.disabled=false}
  }
  this.dirty=false;box.hidden=true;this.paint()
 }
 editor(){
  const target=this.el('editor');target.hidden=this.tab!=='Numeri G30';
  if(target.hidden||this.editing||!this.data.panel)return;
  this.editing=true;this.original=this.data.zone_names;
  target.innerHTML='<div class="box"><h2>Zone radio</h2><p class="muted">Assegna nomi locali ai numeri trasmessi dalla centrale. Le associazioni radio sulla G30 restano invariate.</p><div id="list"></div><div class="line"><button data-act="add">+ Zona</button><button data-act="reset">Ripristina lista</button><button class="save" data-act="save">Salva zone</button></div><p role="status"></p></div>';
  target.oninput=()=>{this.dirty=true};
  for(const line of this.original.split('\n').filter(l=>l.trim())){const [n,...name]=line.split('=');this.row(n.trim(),name.join('=').trim())}
  if(!this.original)this.row('','');
 }
 paint(){
  if(!this.h||!this.cfg?.panel)return;
  const {panel}=this.cfg,devices=this.data.devices||this.cfg.devices||[],states=this.h.states,central=states[panel];
  const dp=n=>Object.values(states).find(s=>s.attributes.centrale===panel&&s.attributes.dp===n);
  const a=dp(26),note=dp(101);
  const msg=s=>esc(missing(s)?s?.attributes.diagnosi||'Dato assente':s.state);
  this.el('memory').hidden=!this.diagnostics;
  this.el('memory').innerHTML=`<small>MEMORIA G30 · ULTIMI MESSAGGI</small><h2>DP 26 · Allarme memorizzato</h2>${msg(a)}<p><strong>Zona ${esc(a?.attributes.zona||'—')} ${esc(a?.attributes.nome_zona)}</strong></p><div class="line"><span>DP 101 · Notifica</span>${msg(note)}</div><small>La memoria può riferirsi a eventi precedenti.</small>`;
  const describe=id=>{
   const local=this.sensorInfo(id);
   const s=states[id],dc=s?.attributes.device_class;
   const group=id.startsWith('camera.')?'Video':fireClasses.includes(dc)?'Antincendio':['door','window','opening','garage_door','motion','occupancy'].includes(dc)?'Accessi':'Altro';
   const level=missing(s)?'warn':s.state==='on'&&id.startsWith('binary_sensor.')?'alert':'';
   const text=!s?'Non disponibile':this.h.formatEntityState?.(s)||labels[s.state]||s.state;
   return {id,name:local.name,room:local.room,role:local.role,group,text,level,dc};
  };
  const data=devices.map(describe),lost=data.filter(d=>d.level==='warn'),active=data.filter(d=>d.level==='alert');
  const contacts=data.filter(d=>d.id.startsWith('binary_sensor.')&&['door','window','opening','garage_door'].includes(d.dc));
  const opened=contacts.filter(d=>states[d.id]?.state==='on');
  const unknown=contacts.filter(d=>!['on','off'].includes(states[d.id]?.state));
  const openCount=contacts.length>unknown.length?String(opened.length):'—';
  const other=active.filter(d=>!opened.includes(d));
  const namesOf=list=>list.map(d=>esc(d.name)).join(' · ');
  const paused=Object.keys(this.data.hybrid||{}).filter(id=>this.data.hybrid[id].until>Date.now()/1000);
  const recent=this.data.rows.find(r=>r.kind==='hybrid'&&r.value==='alarm');
  const overview=`${paused.length?`<article class="warn"><b>Regole in pausa</b>${paused.map(id=>`<p>${esc(this.sensorInfo(id).name)} · fino a ${new Date(this.data.hybrid[id].until*1000).toLocaleString('it-IT')}</p>`).join('')}</article>`:''}${recent?`<article class="alert"><b>Ultimo allarme locale</b><p>${esc(recent.name||recent.entity)}</p><small>${esc(new Date(recent.time).toLocaleString('it-IT'))} · Evento registrato</small></article>`:''}<article class="${opened.length?'alert':unknown.length?'warn':''}">
   <div class="line"><b>Accessi</b><strong>${openCount==='—'?'Da verificare':openCount+(openCount==='1'?' aperto':' aperti')}</strong></div>
   ${opened.length?`<p>${namesOf(opened)}</p>`:''}
   ${unknown.length?`<p class="warm">Stato sconosciuto · ${namesOf(unknown)}</p>`:''}
   <small>${contacts.length?('Contatti con stato noto · '+(contacts.length-unknown.length)+' su '+contacts.length):'Nessun contatto porta o finestra configurato'} · Esclusi gli eventi radio memorizzati</small></article>
   ${other.length?`<article class="alert"><b>Rilevazioni attive</b><p>${namesOf(other)}</p></article>`:''}
   <article class="${lost.length?'warn':''}"><div class="line"><b>Periferiche senza dati</b><strong>${lost.length}</strong></div>
   ${lost.length?`<p>${namesOf(lost.slice(0,5))}${lost.length>5?' e altre '+(lost.length-5):''}</p>`:'<small>Nessuna indisponibilità segnalata</small>'}</article>`;
  if(this.lastOverview!==overview){this.lastOverview=overview;this.el('overview').innerHTML=overview}
  const tabs=['Impianto','Sensori','Ambienti','Regole','Zone','Profili','Registro','Video','Antincendio','Notifiche','Supervisione'];
  const filters=['Tutte','Aperti',...new Set(data.map(d=>d.group)),'Senza dati','Da verificare'];
  const rows=data.filter(d=>this.filter==='Tutte'||(this.filter==='Aperti'&&opened.includes(d))||this.filter===d.group||(this.filter==='Senza dati'&&d.level==='warn')||(this.filter==='Da verificare'&&d.level)).sort((a,b)=>Number(!!b.level)-Number(!!a.level));
  const tag=(k,t,selected)=>`<button data-${k}="${esc(t)}" aria-pressed="${selected===t}">${esc(t)}</button>`;
  const tile=d=>`<article class="${d.level}"><small>${d.group}</small><b>${esc(d.name)}</b><strong>${esc(d.text)}</strong>${this.diagnostics?'<small>'+esc(d.id)+'</small>':''}</article>`;
  const line=d=>`<div class="line ${d.level}"><span>${esc(d.name)}${this.diagnostics?'<small>'+esc(d.id)+'</small>':''}</span><strong>${esc(d.text)}</strong></div>`;
  let content='';
  const sectors=this.el('sectors');
  if(this.tab!=='Zone')sectors.hidden=true;
  if(this.tab==='Zone'&&sectors.hidden)content=`<div class="line"><h2>Zone multisensore</h2><button data-act="sector-edit">${this.data.sectors?.length?'Modifica zone':'+ Crea zona'}</button></div><p>Riunisci contatti, movimento, telecamere e numeri G30. La memoria radio non indica se una porta è chiusa. Le azioni e le conferme si configurano in Regole. I controlli prima dell’inserimento restano in Profili.</p><div class="grid">${(this.data.sectors||[]).map(s=>this.sectorCard(s,describe)).join('')}</div>`;
  if(this.tab==='Impianto')content=`<nav>${filters.map(f=>tag('filter',f,this.filter)).join('')}</nav><div class="grid">${rows.map(tile).join('')||'Nessuna periferica nella selezione.'}</div>`;
  if(this.tab==='Ambienti')content=[...new Set(data.map(d=>d.room))].sort((a,b)=>a.localeCompare(b,'it')).map(room=>`<article><h2>${esc(room||'Senza ambiente')}</h2>${data.filter(d=>d.room===room).map(line).join('')}</article>`).join('')||'<p>Aggiungi le periferiche dalla scheda Sensori.</p>';
  if(this.tab==='Registro')content=`<h2>Eventi recenti</h2>${this.diagnostics?'<p class="muted">Dettagli tecnici inclusi</p>':''}${this.diagnostics?'<p class="muted">Monitor passivo della cache Tuya anche a centrale inserita. Gli orari indicano quando Home Assistant ha rilevato la variazione. Le zone proposte per orario sono ipotesi. La centrale può ripetere lo stesso messaggio senza aggiornare la memoria.</p>':'<p>Gli orari indicano quando Home Assistant ha rilevato gli eventi.</p>'}<div class="box">${this.data.rows.filter(r=>this.diagnostics||r.kind!=='passive').map(r=>{
   const time=new Date(r.time).toLocaleString('it-IT');
   const name=r.kind==='hybrid'?((r.simulation||r.value==='test'?'Prova · ':'')+({pre:'Preallarme · ',expired:'Conferma scaduta · ',alarm:'Allarme locale · '}[r.value]||''))+(r.name||r.entity):r.kind==='passive'?'DP '+r.dp+' · '+r.before+' → '+r.value:r.kind==='notice'?(this.diagnostics?'DP 101 · Notifica aggiornata':'Notifica della centrale'):['schedule','push','output','supervision'].includes(r.kind)?r.value:r.kind==='rf'?'Memoria RF aggiornata':r.kind==='fire'?describe(r.entity).name+' · '+(({on:'Rilevazione',off:'Rientro',lost:'Dati interrotti',restored_on:'Dati ripristinati · allarme attivo',restored_off:'Dati ripristinati · nessun allarme segnalato'}[r.value]||r.value)):'Centrale · '+(labels[r.value]||r.value);
   const zoneDetail=r.ambiguous?'Segnalazioni multiple':r.zone?(r.kind==='rf'?'Zona ':'Possibile zona ')+r.zone+' '+(r.name||''):r.value==='triggered'?'Zona non identificata':'';
   const detail=[this.sectorNames(r.sources||[r.entity],r.kind==='rf'?r.zone:null),r.snapshot?'Scatto salvato · '+(r.camera||''):'',zoneDetail,r.mode?(labels[r.mode]||r.mode):'',this.diagnostics&&r.since_arm!=null?r.since_arm+' s dopo il cambio di modalità':''].filter(Boolean).join(' · ');
   return `<div class="line"><time>${esc(time)}</time><span>${esc(name)}</span><b>${esc(detail)}</b></div>`}).join('')||'Nessun evento registrato da questa versione.'}</div>`;
  if(this.tab==='Notifiche')content='<details><summary>Storico richieste Companion</summary>'+this.historyList(this.data.rows.filter(r=>r.kind==='push').slice(0,20))+'</details>';
  if(this.tab==='Supervisione')content=this.supervision();
  if(this.tab==='Antincendio')content=this.fireView(data);
  if(this.tab==='Video'){
   const video=this.tab==='Video',groups=this.data.groups.filter(g=>g.kind===(video?'video':'fire'));
   const known=new Set(groups.flatMap(g=>g.ids));
   for(const d of data)if(d.group===this.tab&&!known.has(d.id))groups.push({ids:[d.id]});
   content=`<p class="muted">${video?'Apri una diretta alla volta. Se il flusso non è supportato, Home Assistant può mostrare una foto.':'Verifica sul dispositivo eventuali stati mancanti.'}</p><div class="grid">${groups.map(g=>{
    const ds=g.ids.map(describe),lead=ds.find(d=>d.group===this.tab)||ds[0];
    if(!lead)return '';
    const live=ds.some(d=>d.id.startsWith('camera.')&&!missing(states[d.id]));
    const capabilities=video?this.videoStatus(ds):'';
    const movement=ds.some(d=>d.dc==='motion'&&d.level==='warn'||d.id.endsWith('_movimento')&&d.level==='warn');
    const danger=ds.some(d=>fireClasses.includes(d.dc)&&d.level==='alert');
    return `<article class="${danger?'alert':ds.some(d=>d.level==='warn')?'warn':''}"><b>${esc(lead.name)}</b>${capabilities}${live&&movement?'<p class="warm">Video disponibile · movimento senza dati</p>':''}${video?ds.filter(d=>d.id.startsWith('camera.')&&devices.includes(d.id)).map(d=>`<button data-act="live" data-id="${esc(d.id)}" ${d.level==='warn'?'disabled':''}>▶ Diretta · ${esc(d.name)}</button>`).join(''):''}${ds.map(line).join('')}</article>`}).join('')||'Nessun dispositivo associato.'}</div>`;
  }
  this.rulePage();this.sensorPage();
  this.lanForm();
  this.el('radio').hidden=this.tab!=='Radio G30';
  this.el('learning').hidden=this.tab!=='Apprendimento';
  this.planEditor();
  this.el('notice').textContent=this.error||'';
  const html=`<div class="metrics"><button data-filter="Tutte"><strong>${data.length}</strong>Periferiche</button><button data-filter="Aperti"><strong class="warm">${openCount}</strong>Accessi aperti</button><button data-filter="Da verificare"><strong>${active.length+lost.length}</strong>Da verificare</button></div>
  <nav>${tabs.map(t=>tag('tab',t,this.tab)).join('')}</nav>
  <nav aria-label="Strumenti tecnici"><button data-act="diagnostics" aria-expanded="${!!this.diagnostics}">${this.diagnostics?'Nascondi diagnostica':'Diagnostica'}</button>
  ${this.diagnostics?['Radio G30','Numeri G30','LAN G30','Apprendimento'].map(t=>tag('tab',t,this.tab)).join(''):''}</nav>${content}`;
  if(this.last!==html){this.last=html;this.el('body').innerHTML=html}
  this.alertPage();this.editor();
 }
}
if(!customElements.get('security-smart-panel'))customElements.define('security-smart-panel',SecuritySmart);
}
