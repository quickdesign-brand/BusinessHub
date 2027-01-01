const places={'Jubilee Hills':[17.4326,78.4071],'Banjara Hills':[17.4156,78.4347],Madhapur:[17.4483,78.3915],Gachibowli:[17.4401,78.3489],Kondapur:[17.464,78.365],Manikonda:[17.406,78.376],Hyderabad:[17.385,78.487]}
const names=Object.keys(places),options=a=>a.map(x=>'<option>'+x+'</option>').join('')
loc.innerHTML=options(names)
const seed=['Terra Studio','Forma Interiors','House of Oak','Niva Spaces','Atelier North','Sage & Stone'].map((name,id)=>({name,id,area:names[id],style:['Contemporary','Minimalist','Modern','Traditional','Luxury','Scandinavian'][id],rooms:['Living room','Bedroom','Kitchen','Living room','Bedroom','Living room'][id],images:[[4,3],[6,10],[1,7],[12,5],[8,11],[2,9]][id].map(x=>'/static/'+x+'.jpg'),rating:[4.9,4.8,4.9,4.6,4.7,4.8][id],reviews:[48,31,63,18,24,41][id],budget:[6,8,5,4,12,7][id]}))
const real=JSON.parse(document.getElementById('studios').textContent)
let saved=JSON.parse(localStorage.saved||'[]'),selected=[],tab=0,index=0,styleFilter='',rating=0,term=''
const all=()=>[...real,...seed],get=id=>all().find(x=>x.id===id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
let gps=null
function distance(d){let [x,y]=gps||places[loc.value]||places[names[0]],[a,b]=places[d.area];const rad=Math.PI/180
 const h=Math.sin((x-a)*rad/2)**2+Math.cos(x*rad)*Math.cos(a*rad)*Math.sin((y-b)*rad/2)**2
 return 12742*Math.asin(Math.min(1,Math.sqrt(h)))}
const tabs=['designers','ideas','saved']
const stylesList=['',...new Set(seed.map(d=>d.style))]
function slide(step){
 index=(index+step+3)%3
 cover.src='/static/'+[3,0,12][index]+'.jpg'
 cover.alt=['Sunlit contemporary living room','Warm living room','Vaulted living room'][index]
 num.textContent=(index+1)+' / 3'
}
function stars(d){
 return d.rating?'<span><b class="star">★</b> '+d.rating+' ('+d.reviews+')</span>':'New studio'
}
function card(d,src,j){
 const liked=saved.includes(d.id)
 return `<article>
 <div class="photo">
 <button class="open" onclick="profile(${d.id},${j})"><img src="${src}" alt="${esc(d.name)} portfolio, photo ${j+1}"></button>
 <span class="badge">${d.id<10?'Sample · ':''}${distance(d)<.1?'Same locality':distance(d).toFixed(1)+' km'}</span>
 <button class="heart" aria-label="Save ${esc(d.name)}" aria-pressed="${liked}" onclick="save(${d.id})">
 <svg width="23" height="22" viewBox="0 0 24 24"><path stroke="currentColor" stroke-width="1.7" fill="${liked?'currentColor':'none'}" d="M12 21L3 12C-3 3 8 0 12 7C16 0 27 3 21 12Z"/></svg></button></div>
 <div class="line info"><button onclick="profile(${d.id},${j})">${esc(d.name)}</button>${stars(d)}</div>
 <p>${esc(d.area)} · ${esc(d.style)}</p>
 <div class="line"><small>From <b>₹${esc(d.budget)} lakh</b></small>
 <label class="check"><input type="checkbox" onchange="pick(${d.id},this)" ${selected.includes(d.id)?'checked':''}> Compare</label></div></article>`
}
function reset(){
 styleFilter=term=q.value=''
 rating=0
 radius.value=50
 render()
}
function render(){
 heading.textContent=['Designers near you','Design inspiration','Saved designers'][tab]
 count.textContent=saved.length||''
 document.querySelectorAll('nav a').forEach((a,i)=>a.toggleAttribute('aria-current',i===tab))
 document.getElementById('styles').innerHTML=stylesList.map((s,i)=>`<button aria-pressed="${s===styleFilter}" onclick="styleFilter=stylesList[${i}];render()">${s||'All styles'}</button>`).join('')
 const data=all().filter(d=>(tab!==2||saved.includes(d.id))&&(tab===2||distance(d)<=+radius.value)&&(!styleFilter||d.style===styleFilter)&&(!rating||d.rating>=rating)&&term.split(/\s+/).every(w=>[d.name,d.handle,d.area,d.style,d.rooms,d.bio].join(' ').toLowerCase().includes(w)))
 data.sort((a,b)=>sortby.selectedIndex===2?a.budget-b.budget:sortby.selectedIndex?(b.rating||0)-(a.rating||0):distance(a)-distance(b))
 radius.hidden=tab===2
 filterBtn.textContent=rating?'★ '+rating+'+':'☷ Filters'
 const active=term||rating||styleFilter
 summary.innerHTML=active?data.length+' studios '+(term?'matching “'+esc(term)+'” ':'')+' <button onclick="reset()">Clear filters</button>':''
 summary.hidden=!active
 updateMap(data)
 cards.innerHTML=data.flatMap(d=>(tab===1?d.images:[d.images[0]]).map((src,j)=>card(d,src,j))).join('')||
 (tab===2&&!saved.length?'<div class="empty"><h3>Your shortlist is empty</h3><p>Tap a heart to keep a studio here.</p><a class="primary" href="#designers">Browse studios</a></div>':'<div class="empty"><h3>No matching studios</h3><p>Try a wider radius or another style.</p><button class="primary" onclick="reset()">Reset filters</button></div>')
 compare.innerHTML=selected.length?'<button class="primary" onclick="comparison()">Compare ('+selected.length+')</button><button onclick="selected=[];render()">Clear</button>':''
}
function save(id){
 saved=saved.includes(id)?saved.filter(i=>i!==id):saved.concat(id)
 localStorage.saved=JSON.stringify(saved)
 render()
}
function pick(id,b){
 if(b.checked&&selected.length>=4){b.checked=false;return show('Four studios selected','<p>Remove one to add another.</p>')}
 selected=b.checked?selected.concat(id):selected.filter(x=>x!==id)
 render()
}
function show(title,body){
 modal.innerHTML='<div class="line"><h2>'+esc(title)+'</h2><button class="close" aria-label="Close" onclick="modal.close()">×</button></div>'+body
 modal.showModal()
 modal.scrollTop=0
}
function comparison(){
 if(selected.length<2)return show('Select another studio','<p>Tick Compare on two to four studios to see them side by side.</p>')
 const rows=[['Studio',d=>esc(d.name)],['Location',d=>esc(d.area)],['Distance',d=>distance(d).toFixed(1)+' km'],['Style',d=>esc(d.style)],['From',d=>'₹'+esc(d.budget)+' lakh'],['Rating',d=>d.id<10?'Sample · '+stars(d):stars(d)],['Work',d=>'<button class="secondary" onclick="profile('+d.id+')">Portfolio ↗</button>']]
 show('Compare studios','<div style="overflow:auto"><table>'+rows.map(([name,value])=>'<tr><th>'+name+'</th>'+selected.map(id=>'<td>'+value(get(id))+'</td>').join('')+'</tr>').join('')+'</table></div>')
}
function filters(){
 show('Filter studios','<form id="refine"><label class="field">Style<select id="sty"><option value="">Any style</option>'+options(stylesList.slice(1))+'</select></label><label class="field">Minimum rating<select id="rat"><option value="0">Any rating</option><option>4.7</option><option>4.8</option><option>4.9</option></select></label><button class="primary">Apply filters</button></form>')
 sty.value=styleFilter
 rat.value=rating
 refine.onsubmit=e=>{e.preventDefault();styleFilter=sty.value;rating=+rat.value;modal.close();render()}
}
function profile(id,j=0){
 const d=get(id)
 show(d.name,`${d.verified?'<p class="secondary">✓ Business name checked by staff</p>':''}
 ${d.handle?'<a href="/support/?kind=Report&studio='+(d.id-10)+'">Report studio or content</a>':''}<p>${d.handle?'@'+esc(d.handle):'Sample studio'} · ${esc(d.area)} · ${esc(d.style)} · ${stars(d)}</p>
 <img alt="Portfolio image" id="focusImage" src="${d.images[j]}">
 <div class="line"><button aria-label="Previous photo" class="secondary" onclick="profile(${id},${(j+d.images.length-1)%d.images.length})">←</button>
 ${j+1} / ${d.images.length}
 <button class="secondary" aria-label="Next photo" onclick="profile(${id},${(j+1)%d.images.length})">→</button></div>
 <p>${esc(d.bio||d.rooms+' interiors')} · From ₹${esc(d.budget)} lakh</p>
 <div class="line"><button class="primary" onclick="enquire(${id})">${d.own?'Edit portfolio':d.id<10?'Draft enquiry':'Contact studio ↗'}</button>
 <button onclick="save(${id});profile(${id},${j})">${saved.includes(id)?'Unsave':'Save studio'}</button>
 ${d.id<10?'':'<a href="/#studio-'+id+'">Profile link ↗</a>'}</div>
 ${(d.feedback||[]).map(r=>'<div class="bubble"><b>'+esc(r.author)+' · ★ '+r.stars+'/5</b><p>'+esc(r.comment)+'</p></div>').join('')}`)
}
function enquire(id){
 if(get(id).own){location.href='/studio/';return}
 if(id>10){location.href='/contact/'+(id-10)+'/';return}
 show('Draft enquiry','<form id="draft"><p>This sample studio cannot receive messages. Your draft stays on this device.</p><label>Project details<textarea required id="msg" placeholder="Rooms, budget and timeline"></textarea></label><button class="primary">Save draft</button></form>')
 msg.value=localStorage['draft'+id]||''
 draft.onsubmit=e=>{e.preventDefault();localStorage['draft'+id]=msg.value;show('Draft saved','<p>Reopen this studio to continue.</p>')}
}
function route(){
 const hash=location.hash.slice(1)
 if(modal.open)modal.close()
 tab=Math.max(0,tabs.indexOf(hash))
 q.value=term=styleFilter=''
 rating=0
 render()
 if(tabs.includes(hash))results.scrollIntoView()
 if(/^studio-\d+$/.test(hash)&&get(+hash.slice(7)))profile(+hash.slice(7))
}
query.onsubmit=e=>{e.preventDefault();term=q.value.trim().toLowerCase();render();results.scrollIntoView()}
q.oninput=()=>{term=q.value.trim().toLowerCase();render()}
radius.onchange=sortby.onchange=render
loc.onchange=()=>{
 gps=null
 geoStatus.textContent=''
 if(loc.value!=='GPS')return render()
 const fallback=()=>{loc.selectedIndex=0;geoStatus.textContent='Location unavailable. Choose a locality.';render()}
 if(!navigator.geolocation)return fallback()
 geoStatus.textContent='Locating you…'
 navigator.geolocation.getCurrentPosition(({coords})=>{
  if(loc.value!=='GPS')return
  gps=[coords.latitude,coords.longitude]
  geoStatus.textContent='Using your location · Distances to locality centres'
  render()
 },()=>{if(loc.value==='GPS')fallback()},{timeout:10000})
}
loc.add(new Option('Use my location','GPS'))
window.addEventListener('hashchange',route)
route()
