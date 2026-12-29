const { createSSRApp, h } = require('vue')
const { renderToString } = require('vue/server-renderer')

const app = createSSRApp({
  async setup() { throw new Error('offline') },
  render() { return h('p', 'OK') }
})

renderToString(app).then(
  html => console.log('resolve', html),
  err => console.log('reject', err.message)
)
