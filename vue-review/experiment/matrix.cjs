const { createRequire } = require('node:module')
const { resolve } = require('node:path')
const { spawnSync } = require('node:child_process')
const versions = ['3.5.43', '3.5.44', '3.5.48']
const modes = ['development', 'production', 'production+throw']
const cases = ['ok', 'setup', 'prefetch']
async function run(version, mode, fault, handler) {
  const load = createRequire(resolve(version, 'package.json'))
  const { createSSRApp, h, onServerPrefetch, version: installed } = load('vue')
  const { renderToString } = load('vue/server-renderer')
  const renderer = load('@vue/server-renderer/package.json').version
  if (installed !== version || renderer !== version || process.env.NODE_ENV !== mode.split('+')[0])
    throw Error('Unexpected environment')
  const error = new Error('offline')
  const app = createSSRApp({
    async setup() {
      if (fault === 'setup') throw error
      if (fault === 'prefetch') onServerPrefetch(() => { throw error })
    },
    render() { return h('p', 'OK') }
  })
  if (mode === 'production+throw') app.config.throwUnhandledErrorInProduction = true
  let seen = 0
  if (handler === 'log') {
    app.config.errorHandler = err => {
      if (err === error) seen++
    }
  }
  let result, value
  try {
    value = await renderToString(app)
    result = 'resolve'
  } catch (e) {
    if (e !== error) throw e
    value = e.message
    result = 'reject'
  }
  process.stdout.write([version,mode,fault,handler,result,value,seen].join(','))
}
if (process.argv.length === 6) {
  run(...process.argv.slice(2)).catch(e => { console.error(e);process.exitCode=1 })
} else {
  console.log('vue,mode,case,handler,promise,value,seen,stderr')
  for(const v of versions) for(const m of modes) for(const c of cases)
  for(const h of ['default','log']) {
    const out = spawnSync(process.execPath,[__filename,v,m,c,h],{
      env:{...process.env,NODE_ENV:m.split('+')[0]}, encoding:'utf8', timeout:10000
    })
    if(out.status!==0) throw out.error || Error('Test process failed')
    if(out.stdout.split(',').length!==7) throw Error('Missing case')
    console.log(out.stdout + ',' + (out.stderr ? 'yes' : 'no'))
  }
}
