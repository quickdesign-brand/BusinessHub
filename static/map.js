let directoryMap, pins, visibleStudios = []
const toggleMap = document.querySelector('#mapToggle')
const panel = document.querySelector('#mapPanel')
const note = document.querySelector('#mapNote')
toggleMap.onclick = () => {
  panel.hidden = !panel.hidden
  toggleMap.textContent = panel.hidden ? 'Map view' : 'Hide map'
  toggleMap.setAttribute('aria-expanded', String(!panel.hidden))
  if (panel.hidden) return
  if (!directoryMap) {
    directoryMap = L.map('map', {scrollWheelZoom:false}).setView(places.Hyderabad,11)
    const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      maxZoom:19,
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    })
    tiles.on('tileerror',()=>{note.textContent='Some map tiles are unavailable. Studio cards are listed below.'})
    tiles.addTo(directoryMap)
    pins = L.layerGroup().addTo(directoryMap)
  }
  directoryMap.invalidateSize()
  updateMap(visibleStudios)
}
function updateMap(studios) {
  visibleStudios = studios
  if (panel.hidden) return
  pins.clearLayers()
  const points = []
  for (const area of Object.keys(places)) {
    const group = studios.filter(s=>s.area===area)
    if (!group.length) continue
    points.push(places[area])
    const menu = document.createElement('div')
    menu.className = 'pinMenu'
    const title = document.createElement('strong')
    title.textContent = area
    menu.append(title)
    for (const studio of group) {
      const button = document.createElement('button')
      button.textContent = studio.name + (studio.id<10 ? ' · Sample' : '') + ' ↗'
      button.onclick = ()=>profile(studio.id)
      menu.append(button)
    }
    const icon = L.divIcon({className:'studioPin',html:String(group.length),iconSize:[36,36]})
    L.marker(places[area],{icon,title:area+' · '+group.length+' studios'}).bindPopup(menu).addTo(pins)
  }
  if (points.length) directoryMap.fitBounds(points,{padding:[40,40],maxZoom:13})
  else directoryMap.setView(places.Hyderabad,11)
  note.textContent = points.length ? 'Pins mark locality centres. Select a pin to view studios.' : 'No studios match these filters.'
}
