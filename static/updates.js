(() => {
  const badge = document.querySelector('#unread')
  const log = document.querySelector('#replies')
  const status = document.querySelector('#sync')
  let cursor = Number(log?.lastElementChild?.dataset.reply || 0)
  let busy = false
  function append(row) {
    const bubble = document.createElement('div')
    bubble.className = row.mine ? 'bubble mine' : 'bubble'
    const who = document.createElement('b')
    who.textContent = row.author
    const text = document.createElement('div')
    text.style.whiteSpace = 'pre-wrap'
    text.textContent = row.body
    bubble.append(who, ' · ' + row.time, text)
    log.append(bubble)
    cursor = row.id
  }
  async function refresh() {
    if (busy || document.hidden) return
    busy = true
    try {
      const thread = log?.dataset.thread
      const query = thread ? '?thread='+thread+'&after='+cursor : ''
      const response = await fetch('/updates/'+query, {cache:'no-store'})
      if (!response.ok || response.redirected) throw Error()
      const {pending,replies} = await response.json()
      if (log) {
        replies.forEach(append)
        if (pending.includes(Number(thread)) && !document.hidden) {
          const ack = await fetch('/inbox/'+thread+'/read/', {
            method:'POST', headers:{'X-CSRFToken':document.querySelector('[name=csrfmiddlewaretoken]').value},
            body:new URLSearchParams({through:cursor})
          })
          if (!ack.ok || ack.redirected) throw Error()
          pending.splice(pending.indexOf(Number(thread)),1)
        }
        status.textContent = 'Checking for replies every 5 seconds'
      }
      badge.textContent = pending.length || ''
      document.querySelectorAll('[data-alert]').forEach(el=>{
        el.textContent = pending.includes(Number(el.dataset.alert)) ? 'New' : ''
      })
      const jump = document.querySelector('#latest')
      if(jump){
        jump.hidden = !pending.length
        jump.href = '/inbox/'+pending.at(-1)+'/'
      }
    } catch {
      if (status) status.textContent = 'Updates paused. Retrying automatically. Refresh if you signed out.'
    } finally { busy = false }
  }
  refresh()
  setInterval(refresh, log ? 5000 : 15000)
  document.addEventListener('visibilitychange', refresh)
})()
