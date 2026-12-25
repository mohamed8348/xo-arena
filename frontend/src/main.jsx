import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import Live from './Live.jsx'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { HashRouter, Routes, Route, NavLink, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { motion, MotionConfig } from 'framer-motion'
import { LayoutDashboard, Swords, Users, Bot, Trophy, ChartColumn, History as Clock, User, Settings } from 'lucide-react'
import { Analytics, History, Replay, card, useData } from './Pages.jsx'

const NAV = [['dashboard', 'Dashboard', LayoutDashboard], ['online', 'Ranked online', Swords], ['friends', 'Play with friends', Users], ['practice', 'AI practice', Bot], ['leaderboard', 'Leaderboard', Trophy], ['analytics', 'Analytics', ChartColumn], ['history', 'Match history', Clock], ['profile', 'Profile', User], ['settings', 'Settings', Settings]]

function Profile({ call, me }) {
  const d = useData(call, '/leaderboard'), r = d?.find(p => p.me)
  return <div className={card}><div className="flex size-16 items-center justify-center rounded-full bg-indigo-700 text-3xl">{me?.username[0].toUpperCase()}</div>
    <h2 className="text-2xl font-bold">{me?.username}</h2><p className="break-all text-sm">Player ID {me?.id}</p>{r && <p>{r.rank} badge, {r.elo} Elo, global position {r.position}</p>}</div>
}

function Prefs({ call }) {
  const [light, setLight] = useState(document.documentElement.classList.contains('light')), [done, setDone] = useState('')
  const toggle = () => { document.documentElement.classList.toggle('light', !light); localStorage.setItem('theme', light ? 'dark' : 'light'); setLight(!light) }
  return <div className={card + ' space-y-3'}>
    <button className={btn} onClick={toggle}>Use {light ? 'dark' : 'light'} mode</button>
    <form className="space-y-2" onSubmit={async e => { e.preventDefault(); const f = e.target; if (await call('/password', Object.fromEntries(new FormData(f)))) { f.reset(); setDone('Password changed.') } }}>
      <input name="old" type="password" required placeholder="Current password" className={field} />
      <input name="new" type="password" required minLength="8" placeholder="New password" className={field} />
      <button className={btn}>Change password</button> <span role="status">{done}</span>
    </form></div>
}

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const btn = 'rounded-lg bg-amber-300 px-4 py-2 font-semibold text-indigo-950 disabled:opacity-40'
const field = 'w-full rounded-lg border border-indigo-400 bg-indigo-950 p-2'

function App() {
  const [board, setBoard] = useState([]), [query, setQuery] = useState('')
  const { pathname } = useLocation(), go = useNavigate(), tab = pathname.slice(1)
  const [token, setToken] = useState(localStorage.getItem('token'))
  const [me, setMe] = useState(), [game, setGame] = useState(), [error, setError] = useState('')
  const [busy, setBusy] = useState(false), [show, setShow] = useState(false), signup = pathname === '/register'
  const [level, setLevel] = useState('hard'), [mark, setMark] = useState('X')

  const logout = () => { localStorage.removeItem('token'); setToken(null); setMe(); setGame() }
  async function call(path, body) {
    setBusy(true); setError('')
    try {
      const r = await fetch(API + path, { method: body ? 'POST' : 'GET', body: body && JSON.stringify(body),
        headers: { 'Content-Type': 'application/json', ...(token && { Authorization: 'Bearer ' + token }) } })
      const data = await r.json()
      if (r.ok) return data
      if (r.status === 401 && token) logout()
      setError(typeof data.detail === 'string' ? data.detail : data.detail.map(d => `${d.loc.at(-1)}: ${d.msg}`).join('; '))
    } catch { setError('Cannot reach the server. Check that the backend is running.') }
    finally { setBusy(false) }
  }
  useEffect(() => setError(''), [pathname])
  useEffect(() => { if (token) call('/me').then(d => d && setMe(d)) }, [token, game?.result])

  useEffect(() => { if (token && tab === 'leaderboard') call('/leaderboard').then(d => d && setBoard(d)) }, [token, tab])

  async function auth(e) {
    e.preventDefault()
    const d = await call(signup ? '/register' : '/login', Object.fromEntries(new FormData(e.target)))
    if (d) { localStorage.setItem('token', d.token); setToken(d.token); go('/dashboard') }
  }

  if (!token) return (
    <motion.div key={pathname} initial={{ opacity: 0, scale: .95, y: 20 }} animate={{ opacity: 1, scale: 1, y: 0 }} className="mx-auto max-w-sm px-4 pt-16">
    <Card className="p-6 shadow-2xl"><form onSubmit={auth} className="space-y-3">
      <Swords size={48} className="text-amber-300" />
      <h1 className="text-5xl font-black">XO Arena</h1>
      <p>Play, compete and improve.</p>
      {(signup ? ['username', 'email'] : ['identifier']).map(n =>
        <Input key={n} name={n} required aria-label={n} placeholder={n === 'identifier' ? 'Username or email' : n} />)}
      {(signup ? ['password', 'confirm'] : ['password']).map(n =>
        <Input key={n} name={n} required type={show ? 'text' : 'password'} aria-label={n} placeholder={n === 'confirm' ? 'Confirm password' : 'Password'} />)}
      <label className="flex gap-2"><input type="checkbox" onChange={e => setShow(e.target.checked)} />Show password</label>
      <p role="alert" className="text-rose-300">{error}</p>
      <Button className="w-full" disabled={busy}>{signup ? 'Create account' : 'Log in'}</Button>
      <Button type="button" variant="link" onClick={() => { go(signup ? '/login' : '/register'); setError('') }}>
        {signup ? 'I have an account' : 'Create an account'}</Button>
    </form></Card></motion.div>)

  const rep = game?.report
  if (['', 'login', 'register'].includes(tab)) return <Navigate to="/dashboard" replace />
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-4 p-4 md:flex-row">
      <aside className={card + ' flex flex-wrap gap-1 md:w-56 md:flex-col md:self-start'}>
        <h1 className="w-full text-2xl font-black text-amber-300">XO Arena</h1>
        {NAV.map(([path, label, Icon]) => <NavLink key={path} to={'/' + path} className={({ isActive }) => `flex gap-2 rounded-lg p-2 ${isActive ? 'bg-indigo-700' : ''}`}><Icon size={20} />{label}</NavLink>)}
        <button onClick={logout} className="p-2 text-left underline">Log out</button>
      </aside>
      <div className="min-w-0 flex-1 space-y-4">
      <Live api={API} token={token} view={tab === 'online' ? 'ranked' : tab === 'friends' ? 'friend' : null} />
      <motion.main key={tab} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
      {error && <p role="alert" className="fixed right-4 bottom-4 z-10 rounded-lg bg-rose-700 p-3 text-white">{error}</p>}
      <Routes>
        <Route path="/dashboard" element={<Analytics call={call} dashboard />} />
        <Route path="/analytics" element={<Analytics call={call} />} />
        <Route path="/history" element={<History call={call} />} />
        <Route path="/replay/:kind/:id" element={<Replay call={call} />} />
        <Route path="/profile" element={<Profile call={call} me={me} />} />
        <Route path="/settings" element={<Prefs call={call} />} />
      </Routes>
      {tab === 'leaderboard' && <section className="overflow-x-auto">
        <input aria-label="Search players" placeholder="Search players" className={field} value={query} onChange={e => setQuery(e.target.value)} />
        <table className="mt-2 w-full text-left text-sm"><thead><tr>{['#', 'Player', 'Rank', 'Elo', 'Played', 'W', 'L', 'D', 'Win %'].map(h => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>{board.filter(r => r.name.includes(query.toLowerCase())).map(r => <tr key={r.name} className={r.me ? 'bg-indigo-700' : ''}>
            {[r.position, r.name, r.rank, r.elo, r.played, r.wins, r.losses, r.draws, r.pct].map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody></table>
      </section>}
      {tab === 'practice' && <>
      <div className="flex flex-wrap gap-2">
        <select aria-label="Difficulty" className="rounded bg-indigo-900 p-2" value={level} onChange={e => setLevel(e.target.value)}>
          {['easy', 'medium', 'hard'].map(x => <option key={x}>{x}</option>)}</select>
        <select aria-label="Your symbol" className="rounded bg-indigo-900 p-2" value={mark} onChange={e => setMark(e.target.value)}>
          <option>X</option><option>O</option></select>
        <button className={btn} disabled={busy} onClick={() => call('/games', { level, mark }).then(d => d && setGame(d))}>New match</button>
      </div>
      {game && <section>
        <p className="mb-2 text-lg" aria-live="polite">{game.result ? { win: 'You won', loss: 'You lost', draw: 'Draw' }[game.result] : busy ? 'Opponent is moving' : `Your turn (${game.mark})`}</p>
        <div className="mx-auto grid max-w-sm grid-cols-3 gap-2">
          {[...game.board].map((c, i) => <button key={i} aria-label={`Square ${i + 1} ${c === '.' ? 'empty' : c}`}
            disabled={busy || !!game.result || c !== '.'} onClick={() => call(`/games/${game.id}/move`, { square: i }).then(d => d && setGame(d))}
            className={`aspect-square rounded-xl bg-indigo-900 text-6xl font-black ${c === 'X' ? 'text-amber-300' : 'text-cyan-300'}`}>{c !== '.' && <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} className="inline-block">{c}</motion.span>}</button>)}
        </div>
      </section>}
      {rep && <section className="space-y-2">
        <h2 className="text-xl font-bold">Match report: {rep.accuracy ?? 0}% accuracy</h2>
        <p className="text-sm opacity-70">Accuracy is the share of your moves that kept the best result still possible (win, draw or loss).</p>
        <p>{rep.total} moves. {Object.entries(rep.counts).map(([k, v]) => `${k}: ${v}`).join(', ')}</p>
        {rep.moves.map(m => <p key={m.turn}><b>Turn {m.turn}, {m.label}.</b> You played {m.played}. {m.why} Best: {m.best.join(' or ')}.</p>)}
        {rep.tips.map(t => <p key={t} className="text-amber-200">{t}</p>)}
      </section>}
      </>}
      </motion.main>
      </div>
    </div>)
}
if (localStorage.getItem('theme') === 'light') document.documentElement.classList.add('light')
createRoot(document.getElementById('root')).render(<HashRouter><MotionConfig reducedMotion="user"><App /></MotionConfig></HashRouter>)
