const {createRequire} = require('node:module')
const {resolve} = require('node:path')
const load = createRequire(resolve('3.5.48','package.json'))
const {createSSRApp, h} = load('vue')
const {renderToString} = load('vue/server-renderer')
const assert = require('node:assert/strict')

async function product(fail, local, log) {
  const offline = new Error('offline')
  const events = []
  async function price() {
    if (fail) throw offline
    return 0
  }
  const app = createSSRApp({
    async setup() {
      try {
        const value = await price()
        return () => h('p', String(value))
      } catch (error) {
        if (!local || error !== offline) throw error
        events.push(error)
        return () => h('p', 'Price unavailable')
      }
    }
  })
  app.config.throwUnhandledErrorInProduction = true
  if (log) app.config.errorHandler = error => { events.push(error) }
  let html
  try {
    html = await renderToString(app)
  } catch (error) {
    if (error !== offline) throw error
    events.push(error)
    html = '<p>Price unavailable</p>'
  }
  return {html, count: events.length}
}

async function run() {
  for (const local of [false,true])
    for (const log of [false,true])
      for (const fail of [false,true]) {
        const {html,count} = await product(fail, local, log)
        const expected = fail ? '<p>Price unavailable</p>' : '<p>0</p>'
        const ok = html === expected && count === Number(fail)
        console.log([process.env.NODE_ENV,local,log,fail,html,count,ok].join(','))
        assert.equal(count, Number(fail))
        assert.equal(ok, !(!local && log && fail))
      }
}
run().catch(e => { console.error(e); process.exitCode = 1 })
