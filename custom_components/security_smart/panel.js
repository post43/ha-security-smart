const esc = v => String(v ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = {armed_home:'Parziale',armed_away:'Totale',armed_night:'Notturno',disarmed:'Disinserito',triggered:'Allarme in corso',pending:'In attesa',arming:'Inserimento',unavailable:'Non disponibile',unknown:'Sconosciuto',idle:'In attesa',on:'Attivo',off:'Inattivo'};
const missing = s => !s || ['unknown','unavailable'].includes(s.state);
class SecuritySmart extends HTMLElement {
  constructor(){
    super();
    this.attachShadow({mode:'open'});
    this.filter='Tutte';
    this.shadowRoot.addEventListener('click',e=>{
      const b=e.target.closest('button');
      if(!b)return;
      if(b.dataset.filter){this.filter=b.dataset.filter;this.paint()}
      else this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));
    });
  }
  set panel(p){this.cfg=p.config;this.paint()}
  set hass(h){this.h=h;this.paint()}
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
    const filters=['Tutte',...new Set(data.map(d=>d.group)),'Da verificare'];
    const rows=data.filter(d=>this.filter==='Tutte'||this.filter===d.group||(this.filter==='Da verificare'&&d.level));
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
    if(html!==this.last){this.last=html;this.shadowRoot.innerHTML=html}
  }
}
if(!customElements.get('security-smart-panel'))customElements.define('security-smart-panel',SecuritySmart);
