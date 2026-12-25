export function stats(rows) {
  const c = { win: 0, loss: 0, draw: 0 }, mistakes = {}
  let run = 0, best = 0, acc = 0, n = 0
  for (const r of rows) {
    c[r.result]++
    run = r.result === 'win' ? run + 1 : 0
    best = Math.max(best, run)
    if (r.report.accuracy != null) { acc += r.report.accuracy; n++ }
    for (const [k, v] of Object.entries(r.report.counts))
      if (!['Optimal Move', 'Good Move'].includes(k)) mistakes[k] = (mistakes[k] || 0) + v
  }
  return { ...c, total: rows.length, pct: rows.length ? Math.round(100 * c.win / rows.length) : 0, streak: run, best,
    accuracy: n ? Math.round(acc / n) : 0, mistakes, common: Object.entries(mistakes).sort((a, b) => b[1] - a[1])[0]?.[0] || 'None' }
}
