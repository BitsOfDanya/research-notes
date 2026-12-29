const { strict: assert } = require('node:assert')
const { createRequire } = require('node:module')
const { resolve } = require('node:path')
const load = createRequire(resolve('3.5.48', 'package.json'))
const { createSSRApp, h } = load('vue')
const { renderToString } = load('vue/server-renderer')
const { test } = require('node:test')

function makeApp(fail, propagate) {
  const app = createSSRApp({
    async setup() {
      if (fail) throw new Error('offline')
    },
    render() { return h('p', 'In stock') }
  })
  if (propagate) app.config.throwUnhandledErrorInProduction = true
  return app
}

async function page(fail, propagate) {
  try {
    return await renderToString(makeApp(fail, propagate))
  } catch (error) {
    if (error.message !== 'offline') throw error
    return '<p>Price unavailable</p>'
  }
}

test('render the product when data is available', async () => {
  assert.equal(await page(false, true), '<p>In stock</p>')
})

test('render a visible fallback after a failed request', async () => {
  assert.equal(await page(true, true), '<p>Price unavailable</p>')
})

test('control with Vue defaults', async () => {
  const expected = process.env.NODE_ENV === 'production' ? '<!---->' : '<p>Price unavailable</p>'
  assert.equal(await page(true, false), expected)
})
