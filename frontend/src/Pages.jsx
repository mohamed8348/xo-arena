import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ResponsiveContainer as Box, PieChart, Pie, Cell, LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts'
import { stats } from './stats'
import { Card } from '@/components/ui/card'

export const card = 'rounded-2xl border border-indigo-700 bg-indigo-900/50 p-4 backdrop-blur'
export const btn = 'rounded-lg bg-amber-300 px-4 py-2 font-semibold text-indigo-950 disabled:opacity-40'
export function useData(call, path) {
  const [d, set] = useState()
  useEffect(() => { set(); call(path).then(set) }, [path])
  return d
}
const Loading = () => <div className={card + ' animate-pulse'}>Loading…</div>
const Tiles = ({ items }) => <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
  {items.map(([k, v]) => <Card key={k}><p className="text-sm opacity-70">{k}</p><p className="text-2xl font-bold">{v}</p></Card>)}</div>
const Chart = ({ title, children }) => <div className={card}><h3 className="mb-2 font-bold">{title}</h3><Box width="100%" height={200}>{children}</Box></div>
const Table = ({ rows }) => <div className={card + ' overflow-x-auto'}>{rows.length === 0 ? 'No matches yet.' :
  <table className="w-full text-left text-sm"><tbody>{[...rows].reverse().map(r => <tr key={r.kind + r.id}>
    <td>{r.ended ? new Date(r.ended * 1000).toLocaleDateString() : 'Undated'}</td><td>{r.mode}</td><td>{r.opponent}</td><td>{r.result}</td>
    <td>{r.report.accuracy}%</td><td><Link className="underline" to={`/replay/${r.kind}/${r.id}`}>Replay</Link></td></tr>)}</tbody></table>}</div>

export function History({ call }) {
  const d = useData(call, '/history')
  return d ? <Table rows={d} /> : <Loading />
}

export function Analytics({ call, dashboard }) {
  const d = useData(call, '/history'), board = useData(call, '/leaderboard')
  const [days, setDays] = useState(0), [mode, setMode] = useState('all')
  if (!d || !board) return <Loading />
  const rows = d.filter(r => (mode === 'all' || r.mode === mode) && (!days || r.ended > Date.now() / 1000 - days * 86400))
  const s = stats(rows), me = board.find(p => p.me)
  const series = rows.map((r, i) => ({ n: i + 1, accuracy: r.report.accuracy, elo: r.elo }))
  const line = key => <LineChart data={series.filter(p => p[key] != null)}><XAxis dataKey="n" /><YAxis domain={['auto', 'auto']} /><Tooltip /><Line dataKey={key} stroke="#22d3ee" /></LineChart>
  return <div className="space-y-3">
    {!dashboard && <div className="flex gap-2">
      <select aria-label="Period" className="rounded bg-indigo-900 p-2" onChange={e => setDays(+e.target.value)}><option value="0">All time</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select>
      <select aria-label="Mode" className="rounded bg-indigo-900 p-2" onChange={e => setMode(e.target.value)}>{['all', 'ranked', 'friend', 'ai'].map(m => <option key={m}>{m}</option>)}</select></div>}
    <Tiles items={[['Global rank', '#' + me.position], ['Elo', `${me.elo} ${me.rank}`], ['Played', s.total], ['Wins', s.win], ['Losses', s.loss], ['Draws', s.draw], ['Win %', s.pct], ['Accuracy', s.accuracy + '%'], ['Current streak', s.streak], ['Best streak', s.best], ['Common mistake', s.common]]} />
    <Tiles items={[['Ranked (W / L / D)', 'ranked'], ['AI practice (W / L / D)', 'ai']].map(([label, m]) => { const t = stats(d.filter(r => r.mode === m)); return [label, `${t.win} / ${t.loss} / ${t.draw}`] })} />
    <div className="grid gap-3 md:grid-cols-2">
      <Chart title="Results"><PieChart><Pie data={['win', 'loss', 'draw'].map(k => ({ name: k, value: s[k] }))} dataKey="value" innerRadius={50}>{['#22d3ee', '#a78bfa', '#94a3b8'].map(c => <Cell key={c} fill={c} />)}</Pie><Tooltip /></PieChart></Chart>
      <Chart title="Elo progression">{line('elo')}</Chart>
      {!dashboard && <><Chart title="Mistakes"><BarChart data={Object.entries(s.mistakes).map(([name, count]) => ({ name, count }))}><XAxis dataKey="name" tick={false} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#a78bfa" /></BarChart></Chart>
      <Chart title="Accuracy progression">{line('accuracy')}</Chart></>}
    </div>
    <Table rows={rows.slice(-8)} />
  </div>
}

export function Replay({ call }) {
  const { kind, id } = useParams(), r = useData(call, `/replay/${kind}/${id}`), [n, setN] = useState(0)
  if (!r) return <Loading />
  const board = Array(9).fill('')
  r.moves.slice(0, n).forEach((sq, i) => board[sq] = i % 2 ? 'O' : 'X')
  const next = r.moves[n], info = r.report.moves.find(m => m.turn === n + 1)
  const best = info?.best.map(t => { const [a, b] = t.match(/\d/g); return (a - 1) * 3 + +b - 1 }) || []
  return <div className={card + ' space-y-3'}>
    <p>Against {r.opponent}: {r.result}. {n < r.moves.length ? `Position before move ${n + 1}` : 'Final position'}</p>
    <div className="mx-auto grid max-w-xs grid-cols-3 gap-2">{board.map((c, i) => <div key={i} className={`flex aspect-square items-center justify-center rounded-xl bg-indigo-950 text-4xl font-black ${i === next ? 'ring-4 ring-amber-300' : ''} ${best.includes(i) ? 'border-4 border-dashed border-violet-400' : ''}`}>{c}</div>)}</div>
    <p className="text-sm">Solid ring: move played. Dashed border: recommended.</p>
    <p>{info ? `${info.label}. ${info.why}` : n < r.moves.length ? "Opponent's move." : r.report.tips.join(' ')}</p>
    <button className={btn} disabled={n === 0} onClick={() => setN(n - 1)}>Previous</button>{' '}
    <button className={btn} disabled={n >= r.moves.length} onClick={() => setN(n + 1)}>Next</button>
  </div>
}
