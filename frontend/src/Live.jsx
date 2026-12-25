import { useEffect, useRef, useState } from 'react'

export default function Live({ api, token, view }) {
  const ws = useRef(), [g, setG] = useState(), [wait, setWait] = useState(), [note, setNote] = useState('')
  const [online, setOnline] = useState(0), [up, setUp] = useState(false), [code, setCode] = useState(''), [left, setLeft] = useState(0)
  useEffect(() => {
    let stop = false, retry
    const connect = () => {
      const s = ws.current = new WebSocket(api.replace(/^http/, 'ws') + '/ws')
      s.onopen = () => { setUp(true); setNote(''); setWait(); s.send(JSON.stringify({ token })) }
      s.onmessage = e => {
        const d = JSON.parse(e.data)
        if (d.type === 'online') setOnline(d.count)
        if (d.type === 'state') { setG(d); setWait(); setLeft(d.seconds); setNote(!d.over && d.board === '.........' ? 'Opponent joined. Game on.' : '') }
        if (d.type === 'waiting') { setWait(d); setG(); setNote('') }
        if (d.type === 'idle') setWait()
        if (d.type === 'error') setNote(d.message)
      }
      s.onclose = e => {
        setUp(false)
        if (e.code === 4000) setNote('This account is connected in another tab.')
        else if (e.code === 4401) setNote('Session expired. Log in again.')
        else if (!stop) retry = setTimeout(connect, 2000)
      }
    }
    connect()
    return () => { stop = true; clearTimeout(retry); ws.current.close() }
  }, [token])
  useEffect(() => { const t = setInterval(() => setLeft(n => Math.max(0, n - 1)), 1000); return () => clearInterval(t) }, [])
  const send = (type, extra) => ws.current.readyState === 1 && ws.current.send(JSON.stringify({ type, ...extra }))
  if (!view) return null
  const btn = 'rounded-lg bg-amber-300 px-4 py-2 font-semibold text-indigo-950 disabled:opacity-40'
  const playing = g && !g.over
  return (
    <section className="space-y-3">
      <p className="text-sm">{up ? `${online} online` : 'Reconnecting…'}</p>
      {!playing && !wait && (view === 'ranked'
        ? <button className={btn} disabled={!up} onClick={() => send('find')}>Find match</button>
        : <div className="flex flex-wrap gap-2">
            <button className={btn} disabled={!up} onClick={() => send('create')}>Create room</button>
            <input aria-label="Room code" placeholder="Room code" value={code} onChange={e => setCode(e.target.value)} className="w-32 rounded border border-indigo-400 bg-indigo-950 p-2" />
            <button className={btn} disabled={!up || !code} onClick={() => send('join', { code })}>Join room</button>
          </div>)}
      {wait && <div className="space-y-2">
        <p>{wait.code ? <>Room code <b className="text-2xl">{wait.code}</b>. Waiting for your friend.</> : 'Looking for an opponent.'}</p>
        {wait.code && <button className={btn} onClick={() => navigator.clipboard.writeText(wait.code)}>Copy room code</button>}
        <button className="ml-3 underline" onClick={() => send('cancel')}>Cancel</button>
      </div>}
      <p role="status" className="text-amber-200">{note}</p>
      {g && <>
        <div className="grid grid-cols-2 gap-2">{['X', 'O'].map(m => <div key={m} className="rounded-xl border border-indigo-700 p-3">
          <span className="mr-2 inline-block size-8 rounded-full bg-indigo-700 text-center leading-8">{g.players[m].name[0].toUpperCase()}</span>
          {m}: {g.players[m].name}{g.you === m && ' (you)'}<p className="text-sm">{g.players[m].rank} {g.players[m].elo}</p></div>)}</div>
        <p>{g.ranked ? 'Ranked' : 'Unranked'}</p>
        <p className="text-lg font-bold">{g.over ? g.over === 'draw' ? 'Draw' : g.over === g.you ? 'You won' : 'You lost' : `${g.turn === g.you ? 'Your turn' : "Opponent's turn"}, ${left}s`}</p>
        <div className="mx-auto grid max-w-sm grid-cols-3 gap-2">
          {[...g.board].map((c, i) => <button key={i} aria-label={`Square ${i + 1} ${c}`} disabled={!up || !playing || g.turn !== g.you || c !== '.'} onClick={() => send('move', { square: i })}
            className={`aspect-square rounded-xl bg-indigo-900 text-6xl font-black ${c === 'X' ? 'text-amber-300' : 'text-cyan-300'}`}>{c !== '.' && c}</button>)}
        </div>
        {playing ? <button className="underline" onClick={() => send('resign')}>Resign</button>
          : <button className={btn} onClick={() => send('rematch')}>Rematch (unranked)</button>}
        {g.report && <div className="space-y-1"><p className="font-bold">Accuracy {g.report.accuracy ?? 0}%</p>
          {g.report.moves.map(m => <p key={m.turn}>Turn {m.turn}, {m.label}: {m.why} Best: {m.best.join(' or ')}.</p>)}
          {g.report.tips.map(t => <p key={t} className="text-amber-200">{t}</p>)}</div>}
      </>}
    </section>)
}
