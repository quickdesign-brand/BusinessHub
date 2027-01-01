const places={'Jubilee Hills':[17.4326,78.4071],'Banjara Hills':[17.4156,78.4347],Madhapur:[17.4483,78.3915],Gachibowli:[17.4401,78.3489],Kondapur:[17.464,78.365],Manikonda:[17.406,78.376],Hyderabad:[17.385,78.487]}
const names=Object.keys(places),options=a=>a.map(x=>'<option>'+x+'</option>').join('')
loc.innerHTML=options(names)
const seed=['Terra Studio','Forma Interiors','House of Oak','Niva Spaces','Atelier North','Sage & Stone'].map((name,id)=>({name,id,area:names[id],style:['Contemporary','Minimalist','Modern','Traditional','Luxury','Scandinavian'][id],rooms:['Living room','Bedroom','Kitchen','Living room','Bedroom','Living room'][id],images:[[3,4],[6,10],[1,7],[12,5],[8,11],[2,9]][id].map(x=>'/static/'+x+'.jpg'),rating:[4.9,4.8,4.9,4.6,4.7,4.8][id],reviews:[48,31,63,18,24,41][id],budget:[6,8,5,4,12,7][id]}))
const real=JSON.parse(document.getElementById('studios').textContent)
let mine=null,saved=JSON.parse(localStorage.saved||'[]'),selected=[],tab=0,index=0,styleFilter='',rating=0,term=''
const all=()=>[...real,...seed],get=id=>all().find(x=>x.id===id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
function distance(d){let [x,y]=places[loc.value],[a,b]=places[d.area];return Math.hypot((x-a)*111,(y-b)*106)}
function slide(n){index=(index+n+3)%3;document.querySelector('.hero').style.backgroundImage='linear-gradient(90deg,#19150eee,transparent 93%),url(/static/'+[0,12,6][index]+'.jpg)';num.textContent='0'+(index+1)+' / 03'}
function mode(n){tab=n;term=q.value=styleFilter='';rating=0;document.querySelectorAll('nav button').forEach((b,i)=>b.classList.toggle('on',i==n));render();heading.scrollIntoView({block:'center'})}
function search(){term=q.value.trim().toLowerCase();render();heading.scrollIntoView({block:'center'})}
function stars(d){return d.rating?'<span>Sample · <b class=star>★</b> '+d.rating+' ('+d.reviews+')</span>':'New studio'}
function render(){
heading.textContent=['Designers near you','Design inspiration','Saved designers'][tab]
let data=all().filter(d=>(tab!==2||saved.includes(d.id))&&distance(d)<=+radius.value&&(!styleFilter||d.style===styleFilter)&&(!rating||d.rating>=rating)&&term.split(/\s+/).every(w=>[d.name,d.handle,d.area,d.style,d.rooms,d.bio].join(' ').toLowerCase().includes(w))).sort((a,b)=>sortby.selectedIndex?(b.rating||0)-(a.rating||0):distance(a)-distance(b))
cards.innerHTML=data.flatMap(d=>(tab===1?d.images:[d.images[0]]).map((src,j)=>`<article><div class=photo><button onclick="profile(${d.id},${j})"><img src="${src}" alt="${esc(d.name)} interior"></button><span class=dist>${distance(d)<.1?'Same locality':distance(d).toFixed(1)+' km'}</span><button aria-label="Save ${esc(d.name)}" aria-pressed="${saved.includes(d.id)}" class="heart ${saved.includes(d.id)?'on':''}" onclick="save(${d.id})"><svg width=23 height=22 viewBox="0 0 24 24"><path stroke="currentColor" stroke-width="1.7" fill="${saved.includes(d.id)?'currentColor':'none'}" d="M12 21L3 12C-3 3 8 0 12 7C16 0 27 3 21 12Z"/></svg></button></div><div class="row info"><button onclick="profile(${d.id})">${esc(d.name)}</button>${stars(d)}</div><p>${d.area} · ${d.style}</p><label class=check><input type=checkbox onchange="pick(${d.id},this)" ${selected.includes(d.id)?'checked':''}> Compare</label></article>`)).join('')||'<div class=empty><p>No matching studios here.</p><button class=pill onclick="radius.value=50;mode(0)">Explore all designers</button></div>'
compare.innerHTML=selected.length?'<button class=pill onclick="comparison()">Compare ('+selected.length+')</button> <button class=action onclick="selected=[];render()">Clear</button>':''
}
function save(id){saved=saved.includes(id)?saved.filter(i=>i!==id):saved.concat(id);localStorage.saved=JSON.stringify(saved);render()}
function pick(id,b){if(b.checked&&selected.length>=4){b.checked=false;return alert('Compare up to four designers.')}selected=b.checked?selected.concat(id):selected.filter(x=>x!==id);render()}
function show(title,body){modal.innerHTML='<div class=row><h2>'+esc(title)+'</h2><button class=close aria-label=Close onclick="modal.close()">×</button></div>'+body;modal.showModal();modal.scrollTop=0}
function comparison(){show('Compare studios',selected.length<2?'<p>Select at least two designers to compare.</p>':selected.map(get).map(d=>`<hr><div class=row><b>${esc(d.name)}</b>${stars(d)}<button class=pill onclick="profile(${d.id})">Portfolio ↗</button></div><p>${d.area} · ${distance(d).toFixed(1)} km · ${d.style} · From ₹${d.budget} lakh</p>`).join(''))}
function filters(){show('Filters','<form onsubmit="event.preventDefault();styleFilter=sty.value;rating=+rat.value;modal.close();render()"><label>Style<select id=sty><option value="">All styles</option>'+options(seed.map(d=>d.style))+'</select></label><label>Minimum rating<select id=rat><option value=0>Any rating</option><option>4.7</option><option>4.8</option><option>4.9</option></select></label><button>Apply filters</button></form>');sty.value=styleFilter;rat.value=rating}
function profile(id,j=0){let d=get(id);show(d.name,`<p>${d.handle?'@'+esc(d.handle):'Sample studio'} · ${d.area} · ${d.style} · ${stars(d)}</p><p>${esc(d.bio||d.rooms+' interiors')} · From ₹${d.budget} lakh</p><button class=action onclick="enquire(${id})">Contact studio ↗</button> ${id>10?'<a href="/#studio-'+id+'">Profile link</a>':''}${[d.images[j],...d.images.filter((_,i)=>i!==j)].map(x=>'<img src="'+x+'" alt="Portfolio photograph">').join('')}`)}
function enquire(id){if(id>10){location.href="/contact/"+(id-10)+"/";return}let d=get(id);show('Contact '+d.name,`<form><p>${d.email?'Open your email app to review and send.':'Sample studio. You can keep a draft here. No message will be sent.'}</p><label>Project requirements<textarea required rows=5 id=msg placeholder="Rooms, budget and timeline"></textarea></label><button>${d.email?'Open email app':'Save draft'}</button></form>`);msg.value=localStorage['draft'+id]||'';modal.querySelector('form').onsubmit=e=>{e.preventDefault();localStorage['draft'+id]=msg.value;if(d.email)location.href='mailto:'+encodeURIComponent(d.email).replace('%40','@')+'?subject=Interior%20enquiry&body='+encodeURIComponent(msg.value);else show('Draft saved','<p>Reopen this studio’s contact form to continue.</p>')}}

render()
function openLink(){
 const id=Number(location.hash.split('studio-')[1])
 if(get(id))profile(id)
}
openLink()
window.addEventListener('hashchange',openLink)
